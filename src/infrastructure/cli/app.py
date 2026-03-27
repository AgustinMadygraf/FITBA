import sqlite3
import sys

from src.infrastructure.cli.monthly_dashboard_window import MonthlyDashboardWindow
from src.infrastructure.settings.config import MAX_UNITS_PER_SAMPLE
from src.infrastructure.sqlite.interval_production_repository import SqliteIntervalProductionRepository
from src.infrastructure.settings.config import load_default_config
from src.interface_adapters.presenters.monthly_dashboard_presenter import MonthlyDashboardPresenter
from src.interface_adapters.presenters.monthly_report_presenter import MonthlyReportPresenter
from src.interface_adapters.controllers.report_controller import ReportController
from src.interface_adapters.presenters.table_presenter import TablePresenter


def parse_bool_override(argv: list[str], option_name: str) -> bool | None:
    for arg in argv[1:]:
        prefix = f"--{option_name}="
        if not arg.startswith(prefix):
            continue

        value = arg.split("=", 1)[1].strip().lower()
        if value in {"true", "1", "yes"}:
            return True
        if value in {"false", "0", "no"}:
            return False
        raise ValueError(f"`--{option_name}` debe ser true o false.")

    return None


def main() -> None:
    try:
        limit_analysis_override = parse_bool_override(sys.argv, "limit-analysis")
        dashboard_override = parse_bool_override(sys.argv, "dashboard")
        config = load_default_config(
            limit_analysis_override=limit_analysis_override,
            dashboard_override=dashboard_override,
        )
        repository = SqliteIntervalProductionRepository(config.db_path, config.limit_analysis)
        controller = ReportController(repository)
        presenter = TablePresenter()
        monthly_report_presenter = MonthlyReportPresenter(MAX_UNITS_PER_SAMPLE)
        monthly_dashboard_presenter = MonthlyDashboardPresenter()
        monthly_dashboard_window = MonthlyDashboardWindow()

        result = controller.run(
            sql_path=config.sql_path,
            rebuild=config.rebuild,
            granularity=config.granularity,
            base=config.base,
            target=config.target,
            auto_target=config.auto_target,
            tolerance_pct=config.tolerance_pct,
            monthly_report=config.monthly_report,
            csv_out=config.csv_out,
        )

        if result.imported > 0:
            print(f"Filas importadas desde SQL dump: {result.imported}")
        else:
            print("No se importaron filas nuevas (ya existian en SQLite).")

        if config.base:
            print("\nResumen por periodo:")
            presenter.present(
                [row.to_row() for row in result.summary],
                [
                    "year",
                    "period_idx",
                    "period",
                    "rows",
                    "observed_points",
                    "calendar_days",
                    "effective_days",
                    "coverage_pct",
                    "total_hr_counter1",
                    "total_hr_counter2",
                    "total_pieces",
                    "avg_production_rate",
                ],
            )

        if result.comparison is not None:
            print(
                f"\nComparacion {result.comparison.base_label} vs {result.comparison.target_label} "
                f"({result.comparison.selection_mode}):"
            )
            presenter.present(
                [row.to_row() for row in result.comparison.rows],
                ["metric", "base", "target", "diff_abs", "diff_pct"],
            )

        if config.csv_out:
            print(f"\nCSV generado: {config.csv_out}")

        if result.monthly is not None:
            print("\nVista mensual: vw_monthly_coverage")
            monthly_report_presenter.present([row.to_row() for row in result.monthly])
            if config.dashboard:
                dashboard_data = monthly_dashboard_presenter.present(result.monthly)
                monthly_dashboard_window.show(dashboard_data)
    except (FileNotFoundError, ValueError, RuntimeError, sqlite3.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
