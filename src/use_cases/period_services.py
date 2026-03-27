from __future__ import annotations

import math
import re

from src.entities.comparison_row import ComparisonRow
from src.entities.period_summary import PeriodSummary


def periods_per_year(granularity: str) -> int:
    return 4 if granularity == "quarter" else 6


def period_prefix(granularity: str) -> str:
    return "Q" if granularity == "quarter" else "B"


def parse_period_label(label: str, granularity: str) -> tuple[int, int]:
    prefix = period_prefix(granularity)
    max_idx = periods_per_year(granularity)
    match = re.fullmatch(rf"(\d{{4}}){prefix}([1-{max_idx}])", label.strip(), re.IGNORECASE)
    if not match:
        raise ValueError(
            f"Formato invalido para {granularity}: {label}. Usa YYYY{prefix}n (n=1..{max_idx})."
        )
    return int(match.group(1)), int(match.group(2))


def format_period(year: int, idx: int, granularity: str) -> str:
    return f"{year}{period_prefix(granularity)}{idx}"


def pct_diff(base: float, value: float) -> float:
    if base == 0:
        return math.inf if value != 0 else 0.0
    return abs((value - base) / base) * 100.0


def pick_target_period(
    summary: list[PeriodSummary],
    base_year: int,
    base_idx: int,
    mode: str,
    tolerance_pct: float,
    granularity: str,
) -> tuple[int, int]:
    index = {(row.year, row.period_idx): row for row in summary}
    base_key = (base_year, base_idx)
    if base_key not in index:
        available = ", ".join([row.period for row in summary])
        raise ValueError(
            f"No se encontro periodo base {format_period(base_year, base_idx, granularity)}. Disponibles: {available}"
        )

    base = index[base_key]

    def ensure_candidate(candidate_key: tuple[int, int], label: str) -> tuple[int, int]:
        if candidate_key not in index:
            raise ValueError(
                f"No existe {label} para {format_period(base_year, base_idx, granularity)}: "
                f"falta {format_period(candidate_key[0], candidate_key[1], granularity)}."
            )
        candidate = index[candidate_key]
        cal_diff = pct_diff(base.calendar_days, candidate.calendar_days)
        eff_diff = pct_diff(base.effective_days, candidate.effective_days)
        if cal_diff > tolerance_pct or eff_diff > tolerance_pct:
            raise ValueError(
                f"{label} existe pero no cumple tolerancia (cal={cal_diff:.2f}%, ef={eff_diff:.2f}%, tol={tolerance_pct:.2f}%)."
            )
        return candidate_key

    ppy = periods_per_year(granularity)

    if mode == "yoy":
        return ensure_candidate((base_year - 1, base_idx), "YOY")

    if mode == "qoq":
        if base_idx > 1:
            return ensure_candidate((base_year, base_idx - 1), "PREV")
        return ensure_candidate((base_year - 1, ppy), "PREV")

    candidates: list[tuple[float, int, int]] = []
    for row in summary:
        if (row.year, row.period_idx) == base_key:
            continue

        cal_diff = pct_diff(base.calendar_days, row.calendar_days)
        eff_diff = pct_diff(base.effective_days, row.effective_days)
        if cal_diff <= tolerance_pct and eff_diff <= tolerance_pct:
            distance = abs((row.year - base_year) * ppy + (row.period_idx - base_idx))
            score = cal_diff + eff_diff + (distance * 0.001)
            candidates.append((score, row.year, row.period_idx))

    if not candidates:
        raise ValueError(
            f"No hay periodo comparable dentro de tolerancia {tolerance_pct:.2f}% para {format_period(base_year, base_idx, granularity)}."
        )

    candidates.sort(key=lambda candidate: candidate[0])
    _, year, period_idx = candidates[0]
    return year, period_idx


def compare_two_periods(
    summary: list[PeriodSummary],
    base_year: int,
    base_idx: int,
    target_year: int,
    target_idx: int,
    granularity: str,
) -> list[ComparisonRow]:
    index = {(row.year, row.period_idx): row for row in summary}
    base_key = (base_year, base_idx)
    target_key = (target_year, target_idx)

    if base_key not in index or target_key not in index:
        available = ", ".join([row.period for row in summary])
        missing = []
        if base_key not in index:
            missing.append(format_period(base_year, base_idx, granularity))
        if target_key not in index:
            missing.append(format_period(target_year, target_idx, granularity))
        raise ValueError(f"No se encontro periodo: {', '.join(missing)}. Disponibles: {available}")

    base = index[base_key]
    target = index[target_key]
    metrics = [
        "rows",
        "observed_points",
        "calendar_days",
        "effective_days",
        "coverage_pct",
        "total_hr_counter1",
        "total_hr_counter2",
        "total_pieces",
        "avg_production_rate",
    ]

    output: list[ComparisonRow] = []
    for metric in metrics:
        base_val = float(getattr(base, metric))
        target_val = float(getattr(target, metric))
        diff_abs = target_val - base_val
        diff_pct = math.nan if base_val == 0 else (diff_abs / base_val) * 100.0
        output.append(
            ComparisonRow(
                metric=metric,
                base=base_val,
                target=target_val,
                diff_abs=diff_abs,
                diff_pct=diff_pct,
            )
        )
    return output
