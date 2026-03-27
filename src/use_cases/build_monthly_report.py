from src.entities.monthly_coverage_row import MonthlyCoverageRow
from src.use_cases.ports.interval_production_gateway import IntervalProductionGateway


class BuildMonthlyReportUseCase:
    def __init__(self, gateway: IntervalProductionGateway) -> None:
        self.gateway = gateway

    def execute(self) -> list[MonthlyCoverageRow]:
        return self.gateway.monthly_coverage_rows()
