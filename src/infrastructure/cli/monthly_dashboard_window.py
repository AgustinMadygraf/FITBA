from __future__ import annotations

from src.interface_adapters.presenters.monthly_dashboard_presenter import (
    MonthlyDashboardData,
)


class MonthlyDashboardWindow:
    @staticmethod
    def _line_values(values: list[float | None]) -> list[float]:
        return [float("nan") if value is None else value for value in values]

    @staticmethod
    def _fmt_pct(value: float | None) -> str:
        if value is None:
            return "N/A"
        return f"{value:.2f} %"

    def show(self, data: MonthlyDashboardData) -> None:
        try:
            import matplotlib.pyplot as plt
        except ImportError as exc:
            raise RuntimeError(
                "Matplotlib no esta instalado. Instala `matplotlib` para usar el dashboard."
            ) from exc

        positions = list(range(len(data.months)))
        fig, axes = plt.subplots(2, 2, figsize=(14, 8))
        fig.canvas.manager.set_window_title("FITBA Dashboard")
        fig.suptitle("FITBA Dashboard Mensual", fontsize=16, fontweight="bold")

        ax_hours = axes[0][0]
        ax_hours.bar(positions, data.horas_calendario_medidas, label="Horas calendario medidas")
        ax_hours.bar(
            positions,
            data.horas_planificadas_medidas,
            label="Horas planificadas medidas",
            alpha=0.75,
        )
        ax_hours.bar(
            positions,
            data.horas_en_marcha,
            label="Horas en marcha",
            alpha=0.9,
        )
        ax_hours.set_title("Horas por mes")
        ax_hours.set_xticks(positions, data.months, rotation=45, ha="right")
        ax_hours.set_ylabel("Horas")
        ax_hours.legend()

        ax_rates = axes[0][1]
        ax_rates.plot(
            positions,
            self._line_values(data.performance),
            marker="o",
            linewidth=2,
            label="Performance",
        )
        ax_rates.plot(
            positions,
            self._line_values(data.dispo_ajustada),
            marker="o",
            linewidth=2,
            label=data.dispo_label,
        )
        ax_rates.plot(
            positions,
            self._line_values(data.porcentaje_medido),
            marker="o",
            linewidth=2,
            label="porcentaje_medido",
        )
        ax_rates.set_title("Indicadores porcentuales")
        ax_rates.set_xticks(positions, data.months, rotation=45, ha="right")
        ax_rates.set_ylabel("%")
        ax_rates.set_ylim(bottom=0)
        ax_rates.legend()

        ax_totals = axes[1][0]
        ax_totals.axis("off")
        ax_totals.set_title("Totales")
        ax_totals.text(
            0.0,
            1.0,
            "\n".join(
                [
                    f"Horas en marcha: {data.total_horas_en_marcha:.2f} h",
                    f"Horas planificadas medidas: {data.total_horas_planificadas_medidas:.2f} h",
                    f"Horas calendario medidas: {data.total_horas_calendario_medidas:.2f} h",
                    f"{data.dispo_label}: {self._fmt_pct(data.total_dispo_ajustada)}",
                    f"Performance: {self._fmt_pct(data.total_performance)}",
                    f"Porcentaje medido: {self._fmt_pct(data.total_porcentaje_medido)}",
                ]
            ),
            va="top",
            fontsize=11,
        )

        ax_trend = axes[1][1]
        ax_trend.plot(
            positions,
            data.horas_en_marcha,
            marker="o",
            linewidth=2,
            label="Horas en marcha",
        )
        ax_trend.plot(
            positions,
            data.horas_planificadas_medidas,
            marker="o",
            linewidth=2,
            label="Horas planificadas medidas",
        )
        ax_trend.set_title("Tendencia operativa")
        ax_trend.set_xticks(positions, data.months, rotation=45, ha="right")
        ax_trend.set_ylabel("Horas")
        ax_trend.legend()

        fig.tight_layout()
        plt.show()
