from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class MonthlyCoverageRow:
    month_year: str
    horas_en_marcha: str
    horas_medidas: str
    performance: str
    dispo_ajustado_4d: str
    horas_planificadas: str
    horas_totales: str
    porcentaje_cubierto: str

    def to_row(self) -> dict[str, object]:
        return asdict(self)


__all__ = ["MonthlyCoverageRow"]
