from __future__ import annotations

import sqlite3
from pathlib import Path

from src.entities.comparison_row import ComparisonRow
from src.entities.monthly_coverage_row import MonthlyCoverageRow
from src.entities.period_summary import PeriodSummary
from src.infrastructure.sqlite.storage import (
    create_monthly_coverage_view,
    detect_default_sql_file,
    estimate_sampling_seconds,
    import_sql_dump,
    monthly_coverage_rows,
    period_summary,
    write_csv,
)
from src.use_cases.period_services import compare_two_periods


class SqliteIntervalProductionRepository:
    def __init__(self, db_path: Path, limit_analysis: bool) -> None:
        self.db_path = db_path
        self.limit_analysis = limit_analysis

    @staticmethod
    def detect_default_sql_file() -> str:
        return detect_default_sql_file()

    def import_sql_dump(self, sql_path: Path, rebuild: bool) -> int:
        with sqlite3.connect(self.db_path) as conn:
            imported = import_sql_dump(sql_path, conn, rebuild=rebuild)
            sampling_seconds = estimate_sampling_seconds(conn)
            create_monthly_coverage_view(conn, sampling_seconds, self.limit_analysis)
            return imported

    def period_summary(self, granularity: str) -> list[PeriodSummary]:
        with sqlite3.connect(self.db_path) as conn:
            return period_summary(conn, granularity, self.limit_analysis)

    def monthly_coverage_rows(self) -> list[MonthlyCoverageRow]:
        with sqlite3.connect(self.db_path) as conn:
            return monthly_coverage_rows(conn)

    def compare_periods(
        self,
        summary: list[PeriodSummary],
        base_year: int,
        base_idx: int,
        target_year: int,
        target_idx: int,
        granularity: str,
    ) -> list[ComparisonRow]:
        return compare_two_periods(
            summary=summary,
            base_year=base_year,
            base_idx=base_idx,
            target_year=target_year,
            target_idx=target_idx,
            granularity=granularity,
        )

    def write_csv(self, summary: list[PeriodSummary], out_path: Path) -> None:
        write_csv(summary, out_path)
