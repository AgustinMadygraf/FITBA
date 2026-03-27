from pathlib import Path

from src.use_cases.ports.interval_production_gateway import IntervalProductionGateway


class ImportIntervalProductionUseCase:
    def __init__(self, gateway: IntervalProductionGateway) -> None:
        self.gateway = gateway

    def execute(self, sql_path: Path, rebuild: bool) -> int:
        return self.gateway.import_sql_dump(sql_path=sql_path, rebuild=rebuild)
