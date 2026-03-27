from __future__ import annotations

import math


def format_value(value: object) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and math.isnan(value):
        return "NaN"
    if isinstance(value, (int, float)):
        return f"{value:,.2f}"
    return str(value)


def print_table(rows: list[dict[str, object]], columns: list[str]) -> None:
    widths: dict[str, int] = {}
    for col in columns:
        max_data = max((len(format_value(row[col])) for row in rows), default=0)
        widths[col] = max(len(col), max_data)

    header = " | ".join(col.ljust(widths[col]) for col in columns)
    separator = "-+-".join("-" * widths[col] for col in columns)
    print(header)
    print(separator)

    for row in rows:
        line = " | ".join(format_value(row[col]).rjust(widths[col]) for col in columns)
        print(line)
