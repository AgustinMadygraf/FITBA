from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

MAX_SPEED_BAGS_PER_MINUTE = 100.0
SAMPLE_MINUTES = 5.0
MAX_UNITS_PER_SAMPLE = MAX_SPEED_BAGS_PER_MINUTE * SAMPLE_MINUTES
WORK_HOURS_PER_DAY = 8.0
DAY_HOURS = 24.0
WORKDAY_RATIO = WORK_HOURS_PER_DAY / DAY_HOURS
WORK_DAYS_PER_WEEK = 4.0
WEEK_DAYS = 7.0
WORKWEEK_RATIO = WORK_DAYS_PER_WEEK / WEEK_DAYS
LIMIT_ANALYSIS_TO_2025_09_22 = True
ANALYSIS_CUTOFF_UNIXTIME = 1756480500


@dataclass(frozen=True)
class AppConfig:
    sql_file: str
    db_file: str
    granularity: str
    base: str
    target: str
    auto_target: str
    tolerance_pct: float
    csv_out: str
    rebuild: bool
    monthly_report: bool
    limit_analysis: bool
    dashboard: bool

    @property
    def sql_path(self) -> Path:
        return Path(self.sql_file)

    @property
    def db_path(self) -> Path:
        return Path(self.db_file)


def detect_default_sql_file() -> str:
    data_dir = Path("data")
    candidates = sorted(data_dir.glob("intervalproduction*.sql"))
    if not candidates:
        return str(data_dir / "intervalproduction (6).sql")
    return str(candidates[0])


def load_default_config(
    limit_analysis_override: bool | None = None,
    dashboard_override: bool | None = None,
) -> AppConfig:
    return AppConfig(
        sql_file=detect_default_sql_file(),
        db_file="data/intervalproduction.db",
        granularity="quarter",
        base="",
        target="",
        auto_target="",
        tolerance_pct=5.0,
        csv_out="",
        rebuild=False,
        monthly_report=True,
        limit_analysis=(
            LIMIT_ANALYSIS_TO_2025_09_22
            if limit_analysis_override is None
            else limit_analysis_override
        ),
        dashboard=False if dashboard_override is None else dashboard_override,
    )
