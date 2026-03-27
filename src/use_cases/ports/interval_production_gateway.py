from __future__ import annotations

from pathlib import Path
from typing import Protocol

from src.entities.comparison_row import ComparisonRow
from src.entities.monthly_coverage_row import MonthlyCoverageRow
from src.entities.period_summary import PeriodSummary


class IntervalProductionGateway(Protocol):
    def import_sql_dump(self, sql_path: Path, rebuild: bool) -> int:
        ...

    def period_summary(self, granularity: str) -> list[PeriodSummary]:
        ...

    def monthly_coverage_rows(self) -> list[MonthlyCoverageRow]:
        ...

    def compare_periods(
        self,
        summary: list[PeriodSummary],
        base_year: int,
        base_idx: int,
        target_year: int,
        target_idx: int,
        granularity: str,
    ) -> list[ComparisonRow]:
        ...

    def write_csv(self, summary: list[PeriodSummary], out_path: Path) -> None:
        ...
