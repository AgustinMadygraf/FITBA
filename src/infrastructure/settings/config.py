from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.infrastructure.sqlite.interval_production_repository import SqliteIntervalProductionRepository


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

    @property
    def sql_path(self) -> Path:
        return Path(self.sql_file)

    @property
    def db_path(self) -> Path:
        return Path(self.db_file)


def load_default_config() -> AppConfig:
    return AppConfig(
        sql_file=SqliteIntervalProductionRepository.detect_default_sql_file(),
        db_file="data/intervalproduction.db",
        granularity="quarter",
        base="",
        target="",
        auto_target="",
        tolerance_pct=5.0,
        csv_out="",
        rebuild=False,
        monthly_report=True,
    )
