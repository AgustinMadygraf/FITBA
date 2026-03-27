from pathlib import Path

from src.entities.period_summary import PeriodSummary
from src.use_cases.ports.interval_production_gateway import IntervalProductionGateway


class ExportSummaryCsvUseCase:
    def __init__(self, gateway: IntervalProductionGateway) -> None:
        self.gateway = gateway

    def execute(self, summary: list[PeriodSummary], out_path: Path) -> None:
        self.gateway.write_csv(summary=summary, out_path=out_path)
