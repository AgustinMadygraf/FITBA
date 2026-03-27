from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ComparisonRow:
    metric: str
    base: float
    target: float
    diff_abs: float
    diff_pct: float

    def to_row(self) -> dict[str, object]:
        return asdict(self)


__all__ = ["ComparisonRow"]
