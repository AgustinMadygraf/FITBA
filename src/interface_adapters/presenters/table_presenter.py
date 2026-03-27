from src.interface_adapters.presenters.formatting import print_table


class TablePresenter:
    def present(self, rows: list[dict[str, object]], columns: list[str]) -> None:
        print_table(rows, columns)
