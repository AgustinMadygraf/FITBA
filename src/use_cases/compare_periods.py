from src.entities.comparison_row import ComparisonRow
from src.entities.period_summary import PeriodSummary
from src.use_cases.ports.interval_production_gateway import IntervalProductionGateway


class ComparePeriodsUseCase:
    def __init__(self, gateway: IntervalProductionGateway) -> None:
        self.gateway = gateway

    def execute(
        self,
        summary: list[PeriodSummary],
        base_year: int,
        base_idx: int,
        target_year: int,
        target_idx: int,
        granularity: str,
    ) -> list[ComparisonRow]:
        return self.gateway.compare_periods(
            summary=summary,
            base_year=base_year,
            base_idx=base_idx,
            target_year=target_year,
            target_idx=target_idx,
            granularity=granularity,
        )
