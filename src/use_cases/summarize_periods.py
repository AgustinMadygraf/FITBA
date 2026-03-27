from src.entities.period_summary import PeriodSummary
from src.use_cases.ports.interval_production_gateway import IntervalProductionGateway


class SummarizePeriodsUseCase:
    def __init__(self, gateway: IntervalProductionGateway) -> None:
        self.gateway = gateway

    def execute(self, granularity: str) -> list[PeriodSummary]:
        return self.gateway.period_summary(granularity=granularity)
