from src.infrastructure.settings.config import DAY_HOURS, WEEK_DAYS, WORK_DAYS_PER_WEEK, WORK_HOURS_PER_DAY
from src.interface_adapters.presenters.table_presenter import TablePresenter


class MonthlyReportPresenter:
    def __init__(self, max_units_per_sample: float) -> None:
        self.table_presenter = TablePresenter()
        self.max_units_per_sample = max_units_per_sample

    @staticmethod
    def columns() -> list[str]:
        return [
            "month_year",
            "horas_en_marcha",
            "horas_planificadas_medidas",
            "horas_calendario_medidas",
            "horas_planificadas_calendario",
            "horas_totales_calendario",
            "dispo_ajustado_4d",
            "performance",
            "porcentaje_medido",
        ]

    def formula_lines(self) -> list[str]:
        return [
            (
                "Formula performance: "
                f"(SUM(HR_COUNTER1) / (muestras_marcha * {self.max_units_per_sample:.0f})) * 100."
            ),
            "Formula dispo_ajustado_4d: "
            f"(horas_en_marcha / (horas_calendario_medidas * ({WORK_HOURS_PER_DAY:.0f}/{DAY_HOURS:.0f}) * ({WORK_DAYS_PER_WEEK:.0f}/{WEEK_DAYS:.0f}))) * 100.",
        ]

    @staticmethod
    def _parse_hours(value: object) -> float:
        if not isinstance(value, str) or not value.endswith(" h"):
            return 0.0
        return float(value[:-2].replace(",", "").strip())

    @staticmethod
    def _fmt_pct(value: float | None) -> str:
        if value is None:
            return "N/A"
        return f"{value:,.2f} %"

    def _total_row(self, rows: list[dict[str, object]]) -> dict[str, object]:
        horas_en_marcha = sum(self._parse_hours(row["horas_en_marcha"]) for row in rows)
        horas_calendario_medidas = sum(
            self._parse_hours(row["horas_calendario_medidas"]) for row in rows
        )
        horas_planificadas_medidas = sum(
            self._parse_hours(row["horas_planificadas_medidas"]) for row in rows
        )
        horas_planificadas_calendario = sum(
            self._parse_hours(row["horas_planificadas_calendario"]) for row in rows
        )
        horas_totales_calendario = sum(
            self._parse_hours(row["horas_totales_calendario"]) for row in rows
        )

        dispo_ajustado_4d = None
        denominator = (
            horas_calendario_medidas
            * (WORK_HOURS_PER_DAY / DAY_HOURS)
            * (WORK_DAYS_PER_WEEK / WEEK_DAYS)
        )
        if denominator > 0:
            dispo_ajustado_4d = (horas_en_marcha * 100.0) / denominator

        porcentaje_medido = None
        if horas_totales_calendario > 0:
            porcentaje_medido = min(100.0, (horas_calendario_medidas * 100.0) / horas_totales_calendario)

        return {
            "month_year": "TOTAL",
            "horas_en_marcha": f"{horas_en_marcha:,.2f} h",
            "horas_calendario_medidas": f"{horas_calendario_medidas:,.2f} h",
            "horas_planificadas_medidas": f"{horas_planificadas_medidas:,.2f} h",
            "performance": "N/A",
            "dispo_ajustado_4d": self._fmt_pct(dispo_ajustado_4d),
            "horas_planificadas_calendario": f"{horas_planificadas_calendario:,.2f} h",
            "horas_totales_calendario": f"{horas_totales_calendario:,.2f} h",
            "porcentaje_medido": self._fmt_pct(porcentaje_medido),
        }

    def present(self, rows: list[dict[str, object]]) -> None:
        rows_with_total = list(rows)
        if rows_with_total:
            rows_with_total.append(self._total_row(rows_with_total))
        self.table_presenter.present(rows_with_total, self.columns())
        for line in self.formula_lines():
            print(f"\n{line}")
