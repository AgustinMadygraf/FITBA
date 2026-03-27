from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class PeriodSummary:
    year: int
    period_idx: int
    period: str
    rows: float
    observed_points: float
    calendar_days: float
    effective_days: float
    coverage_pct: float
    total_hr_counter1: float
    total_hr_counter2: float
    total_pieces: float
    avg_production_rate: float

    def to_row(self) -> dict[str, object]:
        return asdict(self)


__all__ = ["PeriodSummary"]
