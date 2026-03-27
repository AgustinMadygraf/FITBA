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
            "horas_medidas",
            "performance",
            "dispo_ajustado_4d",
            "horas_planificadas",
            "horas_totales",
            "porcentaje_cubierto",
        ]

    def formula_lines(self) -> list[str]:
        return [
            (
                "Formula performance: "
                f"(SUM(HR_COUNTER1) / (muestras_operativas * {self.max_units_per_sample:.0f})) * 100."
            ),
            "Formula dispo_ajustado_4d: (horas_en_marcha / (horas_medidas * (1/3) * (4/7))) * 100.",
        ]

    @staticmethod
    def _parse_hours(value: object) -> float:
        if not isinstance(value, str) or not value.endswith(" h"):
            return 0.0
        return float(value[:-2].replace(",", "").strip())

    def _total_row(self, rows: list[dict[str, object]]) -> dict[str, object]:
        return {
            "month_year": "TOTAL",
            "horas_en_marcha": f"{sum(self._parse_hours(row['horas_en_marcha']) for row in rows):,.2f} h",
            "horas_medidas": f"{sum(self._parse_hours(row['horas_medidas']) for row in rows):,.2f} h",
            "performance": "N/A",
            "dispo_ajustado_4d": "N/A",
            "horas_planificadas": f"{sum(self._parse_hours(row['horas_planificadas']) for row in rows):,.2f} h",
            "horas_totales": f"{sum(self._parse_hours(row['horas_totales']) for row in rows):,.2f} h",
            "porcentaje_cubierto": "N/A",
        }

    def present(self, rows: list[dict[str, object]]) -> None:
        rows_with_total = list(rows)
        if rows_with_total:
            rows_with_total.append(self._total_row(rows_with_total))
        self.table_presenter.present(rows_with_total, self.columns())
        for line in self.formula_lines():
            print(f"\n{line}")
