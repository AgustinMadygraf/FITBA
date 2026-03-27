from src.infrastructure.settings.config import DAY_HOURS, WEEK_DAYS, WORK_DAYS_PER_WEEK, WORK_HOURS_PER_DAY
from src.interface_adapters.presenters.table_presenter import TablePresenter


class MonthlyReportPresenter:
    def __init__(self, max_units_per_sample: float) -> None:
        self.table_presenter = TablePresenter()
        self.max_units_per_sample = max_units_per_sample

    @staticmethod
    def _work_days_label() -> str:
        if float(WORK_DAYS_PER_WEEK).is_integer():
            return str(int(WORK_DAYS_PER_WEEK))
        return f"{WORK_DAYS_PER_WEEK:g}"

    @classmethod
    def dispo_ajustado_label(cls) -> str:
        return f"dispo_ajustado_{cls._work_days_label()}d"

    @classmethod
    def columns(cls) -> list[str]:
        return [
            "month_year",
            "horas_en_marcha",
            "horas_planificadas_medidas",
            "horas_calendario_medidas",
            "horas_planificadas_calendario",
            "horas_totales_calendario",
            cls.dispo_ajustado_label(),
            "performance",
            "porcentaje_medido",
        ]

    def formula_lines(self) -> list[str]:
        return [
            (
                "Formula performance: "
                f"Si (SUM(HR_COUNTER1) / (muestras_marcha * {self.max_units_per_sample:.0f})) * 100 > 100, entonces NaN. En caso contrario, se muestra el valor calculado."
            ),
            f"Formula {self.dispo_ajustado_label()}: "
            f"(horas_en_marcha / (horas_calendario_medidas * ({WORK_HOURS_PER_DAY:g}/{DAY_HOURS:g}) * ({WORK_DAYS_PER_WEEK:g}/{WEEK_DAYS:g}))) * 100.",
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

    @staticmethod
    def _parse_pct(value: object) -> float | None:
        if not isinstance(value, str) or value in {"N/A", "S/D", "NaN %"} or not value.endswith(" %"):
            return None
        return float(value[:-2].replace(",", "").strip())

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

        performance_weighted_sum = 0.0
        performance_weight = 0.0
        for row in rows:
            perf = self._parse_pct(row["performance"])
            marcha_horas = self._parse_hours(row["horas_en_marcha"])
            if perf is None or marcha_horas <= 0:
                continue
            performance_weighted_sum += perf * marcha_horas
            performance_weight += marcha_horas

        performance = None
        if performance_weight > 0:
            performance = performance_weighted_sum / performance_weight

        return {
            "month_year": "TOTAL",
            "horas_en_marcha": f"{horas_en_marcha:,.2f} h",
            "horas_calendario_medidas": f"{horas_calendario_medidas:,.2f} h",
            "horas_planificadas_medidas": f"{horas_planificadas_medidas:,.2f} h",
            "performance": self._fmt_pct(performance),
            self.dispo_ajustado_label(): self._fmt_pct(dispo_ajustado_4d),
            "horas_planificadas_calendario": f"{horas_planificadas_calendario:,.2f} h",
            "horas_totales_calendario": f"{horas_totales_calendario:,.2f} h",
            "porcentaje_medido": self._fmt_pct(porcentaje_medido),
        }

    def _display_row(self, row: dict[str, object]) -> dict[str, object]:
        display_row = dict(row)
        display_row[self.dispo_ajustado_label()] = display_row.pop("dispo_ajustado_4d")
        return display_row

    def present(self, rows: list[dict[str, object]]) -> None:
        rows_with_total = [self._display_row(row) for row in rows]
        if rows_with_total:
            rows_with_total.append(self._total_row(rows_with_total))
        self.table_presenter.present(rows_with_total, self.columns())
        for line in self.formula_lines():
            print(f"\n{line}")
