from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.entities.comparison_row import ComparisonRow
from src.entities.monthly_coverage_row import MonthlyCoverageRow
from src.entities.period_summary import PeriodSummary
from src.use_cases.build_monthly_report import BuildMonthlyReportUseCase
from src.use_cases.compare_periods import ComparePeriodsUseCase
from src.use_cases.export_summary_csv import ExportSummaryCsvUseCase
from src.use_cases.import_interval_production import ImportIntervalProductionUseCase
from src.use_cases.period_services import format_period, parse_period_label, pick_target_period
from src.use_cases.ports.interval_production_gateway import IntervalProductionGateway
from src.use_cases.summarize_periods import SummarizePeriodsUseCase


@dataclass(frozen=True)
class ComparisonContext:
    selection_mode: str
    base_label: str
    target_label: str
    rows: list[ComparisonRow]


@dataclass(frozen=True)
class ReportResult:
    imported: int
    summary: list[PeriodSummary]
    comparison: ComparisonContext | None
    monthly: list[MonthlyCoverageRow] | None


class ReportController:
    def __init__(self, gateway: IntervalProductionGateway) -> None:
        self.gateway = gateway
        self.import_use_case = ImportIntervalProductionUseCase(gateway)
        self.summary_use_case = SummarizePeriodsUseCase(gateway)
        self.compare_use_case = ComparePeriodsUseCase(gateway)
        self.export_csv_use_case = ExportSummaryCsvUseCase(gateway)
        self.monthly_use_case = BuildMonthlyReportUseCase(gateway)

    def run(
        self,
        sql_path: Path,
        rebuild: bool,
        granularity: str,
        base: str,
        target: str,
        auto_target: str,
        tolerance_pct: float,
        monthly_report: bool,
        csv_out: str,
    ) -> ReportResult:
        imported = self.import_use_case.execute(sql_path=sql_path, rebuild=rebuild)
        summary = self.summary_use_case.execute(granularity=granularity)

        comparison: ComparisonContext | None = None
        if base:
            base_year, base_idx = parse_period_label(base, granularity)
            if target:
                target_year, target_idx = parse_period_label(target, granularity)
                selection_mode = "manual"
            elif auto_target:
                target_year, target_idx = pick_target_period(
                    summary=summary,
                    base_year=base_year,
                    base_idx=base_idx,
                    mode=auto_target,
                    tolerance_pct=tolerance_pct,
                    granularity=granularity,
                )
                selection_mode = f"auto:{auto_target}"
            else:
                raise ValueError("Si indicas --base, debes indicar --target o --auto-target.")

            comparison = ComparisonContext(
                selection_mode=selection_mode,
                base_label=format_period(base_year, base_idx, granularity),
                target_label=format_period(target_year, target_idx, granularity),
                rows=self.compare_use_case.execute(
                    summary=summary,
                    base_year=base_year,
                    base_idx=base_idx,
                    target_year=target_year,
                    target_idx=target_idx,
                    granularity=granularity,
                ),
            )
        elif target or auto_target:
            raise ValueError("No puedes usar --target/--auto-target sin --base.")

        if csv_out:
            self.export_csv_use_case.execute(summary=summary, out_path=Path(csv_out))

        monthly = self.monthly_use_case.execute() if monthly_report else None
        return ReportResult(
            imported=imported,
            summary=summary,
            comparison=comparison,
            monthly=monthly,
        )
