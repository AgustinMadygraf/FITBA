from __future__ import annotations

from dataclasses import dataclass

from src.entities.monthly_coverage_row import MonthlyCoverageRow
from src.infrastructure.settings.config import WORK_DAYS_PER_WEEK


@dataclass(frozen=True)
class MonthlyDashboardData:
    months: list[str]
    horas_en_marcha: list[float]
    horas_planificadas_medidas: list[float]
    horas_calendario_medidas: list[float]
    performance: list[float | None]
    dispo_ajustada: list[float | None]
    porcentaje_medido: list[float | None]
    total_horas_en_marcha: float
    total_horas_planificadas_medidas: float
    total_horas_calendario_medidas: float
    total_performance: float | None
    total_dispo_ajustada: float | None
    total_porcentaje_medido: float | None
    dispo_label: str


class MonthlyDashboardPresenter:
    @staticmethod
    def _parse_hours(value: str) -> float:
        return float(value[:-2].replace(",", "").strip())

    @staticmethod
    def _parse_pct(value: str) -> float | None:
        if value in {"N/A", "S/D", "NaN %"}:
            return None
        return float(value[:-2].replace(",", "").strip())

    @staticmethod
    def _work_days_label() -> str:
        if float(WORK_DAYS_PER_WEEK).is_integer():
            return str(int(WORK_DAYS_PER_WEEK))
        return f"{WORK_DAYS_PER_WEEK:g}"

    @classmethod
    def dispo_label(cls) -> str:
        return f"dispo_ajustado_{cls._work_days_label()}d"

    def present(self, rows: list[MonthlyCoverageRow]) -> MonthlyDashboardData:
        months = [row.month_year for row in rows]
        horas_en_marcha = [self._parse_hours(row.horas_en_marcha) for row in rows]
        horas_planificadas_medidas = [
            self._parse_hours(row.horas_planificadas_medidas) for row in rows
        ]
        horas_calendario_medidas = [
            self._parse_hours(row.horas_calendario_medidas) for row in rows
        ]
        performance = [self._parse_pct(row.performance) for row in rows]
        dispo_ajustada = [self._parse_pct(row.dispo_ajustado_4d) for row in rows]
        porcentaje_medido = [self._parse_pct(row.porcentaje_medido) for row in rows]

        total_horas_en_marcha = sum(horas_en_marcha)
        total_horas_planificadas_medidas = sum(horas_planificadas_medidas)
        total_horas_calendario_medidas = sum(horas_calendario_medidas)

        total_dispo_ajustada = None
        if total_horas_planificadas_medidas > 0:
            total_dispo_ajustada = (
                total_horas_en_marcha * 100.0
            ) / total_horas_planificadas_medidas

        total_porcentaje_medido = None
        total_horas_totales = sum(
            self._parse_hours(row.horas_totales_calendario) for row in rows
        )
        if total_horas_totales > 0:
            total_porcentaje_medido = (
                total_horas_calendario_medidas * 100.0
            ) / total_horas_totales

        weighted_performance_sum = 0.0
        weighted_performance_hours = 0.0
        for perf, horas in zip(performance, horas_en_marcha):
            if perf is None or horas <= 0:
                continue
            weighted_performance_sum += perf * horas
            weighted_performance_hours += horas

        total_performance = None
        if weighted_performance_hours > 0:
            total_performance = weighted_performance_sum / weighted_performance_hours

        return MonthlyDashboardData(
            months=months,
            horas_en_marcha=horas_en_marcha,
            horas_planificadas_medidas=horas_planificadas_medidas,
            horas_calendario_medidas=horas_calendario_medidas,
            performance=performance,
            dispo_ajustada=dispo_ajustada,
            porcentaje_medido=porcentaje_medido,
            total_horas_en_marcha=total_horas_en_marcha,
            total_horas_planificadas_medidas=total_horas_planificadas_medidas,
            total_horas_calendario_medidas=total_horas_calendario_medidas,
            total_performance=total_performance,
            total_dispo_ajustada=total_dispo_ajustada,
            total_porcentaje_medido=total_porcentaje_medido,
            dispo_label=self.dispo_label(),
        )
