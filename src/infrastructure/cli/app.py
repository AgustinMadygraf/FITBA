import sqlite3
import sys

from src.infrastructure.sqlite.interval_production_repository import SqliteIntervalProductionRepository
from src.infrastructure.settings.config import load_default_config
from src.interface_adapters.controllers.report_controller import ReportController
from src.interface_adapters.presenters.table_presenter import TablePresenter


def main() -> None:
    try:
        config = load_default_config()
        repository = SqliteIntervalProductionRepository(config.db_path)
        controller = ReportController(repository)
        presenter = TablePresenter()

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
            presenter.present(
                [row.to_row() for row in result.monthly],
                [
                    "month_year",
                    "horas_en_marcha",
                    "horas_medidas",
                    "dispo_ajustado_4d",
                    "horas_planificadas",
                    "horas_totales",
                    "porcentaje_cubierto",
                ],
            )
            print(
                "\nFormula dispo_ajustado_4d: (horas_en_marcha / (horas_medidas * (1/3) * (4/7))) * 100."
            )
    except (FileNotFoundError, ValueError, RuntimeError, sqlite3.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
