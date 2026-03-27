from __future__ import annotations

import csv
import math
import re
import sqlite3
from collections import Counter
from pathlib import Path

from src.entities.monthly_coverage_row import MonthlyCoverageRow
from src.entities.period_summary import PeriodSummary
from src.infrastructure.settings.config import (
    ANALYSIS_CUTOFF_UNIXTIME,
    MAX_UNITS_PER_SAMPLE,
    WORKDAY_RATIO,
    WORKWEEK_RATIO,
)
from src.use_cases.period_services import format_period


INSERT_RE = re.compile(
    r"^\((\d+),\s*(\d+),\s*(-?\d+),\s*(-?\d+),\s*(NULL|[-+]?\d*\.?\d+)\)[,;]?$",
    re.IGNORECASE,
)


def detect_default_sql_file() -> str:
    data_dir = Path("data")
    candidates = sorted(data_dir.glob("intervalproduction*.sql"))
    if not candidates:
        return str(data_dir / "intervalproduction (6).sql")
    return str(candidates[0])


def period_sql_expr(granularity: str) -> str:
    if granularity == "quarter":
        return "CAST(((CAST(strftime('%m', datetime(unixtime, 'unixepoch')) AS INTEGER) + 2) / 3) AS INTEGER)"
    return "CAST(((CAST(strftime('%m', datetime(unixtime, 'unixepoch')) AS INTEGER) + 1) / 2) AS INTEGER)"


def analysis_filter_clause(limit_analysis: bool) -> str:
    if not limit_analysis:
        return ""
    return f"WHERE unixtime <= {ANALYSIS_CUTOFF_UNIXTIME}"


def create_table(conn: sqlite3.Connection, rebuild: bool) -> None:
    cur = conn.cursor()
    if rebuild:
        cur.execute("DROP TABLE IF EXISTS intervalproduction")
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intervalproduction (
            ID INTEGER PRIMARY KEY,
            unixtime INTEGER NOT NULL,
            HR_COUNTER1 INTEGER NOT NULL,
            HR_COUNTER2 INTEGER NOT NULL,
            production_rate REAL NULL
        )
        """
    )
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_intervalproduction_unixtime ON intervalproduction (unixtime)"
    )
    conn.commit()


def import_sql_dump(sql_path: Path, conn: sqlite3.Connection, rebuild: bool) -> int:
    create_table(conn, rebuild=rebuild)
    cur = conn.cursor()

    if not rebuild:
        existing = cur.execute("SELECT COUNT(*) FROM intervalproduction").fetchone()[0]
        if existing > 0:
            return 0

    if not sql_path.exists():
        raise FileNotFoundError(f"No existe el archivo SQL: {sql_path}")

    buffer: list[tuple[int, int, int, int, float | None]] = []
    total = 0
    in_insert_block = False

    with sql_path.open("r", encoding="utf-8", errors="ignore") as file_obj:
        for raw_line in file_obj:
            line = raw_line.strip()
            if line.startswith("INSERT INTO `intervalproduction`"):
                in_insert_block = True
                continue

            if not in_insert_block:
                continue

            if not line.startswith("("):
                if line.endswith(";"):
                    in_insert_block = False
                continue

            match = INSERT_RE.match(line)
            if not match:
                continue

            prod_rate_str = match.group(5).upper()
            prod_rate = None if prod_rate_str == "NULL" else float(prod_rate_str)
            buffer.append(
                (
                    int(match.group(1)),
                    int(match.group(2)),
                    int(match.group(3)),
                    int(match.group(4)),
                    prod_rate,
                )
            )

            if len(buffer) >= 5000:
                cur.executemany(
                    """
                    INSERT OR REPLACE INTO intervalproduction
                    (ID, unixtime, HR_COUNTER1, HR_COUNTER2, production_rate)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    buffer,
                )
                conn.commit()
                total += len(buffer)
                buffer.clear()

            if line.endswith(";"):
                in_insert_block = False

    if buffer:
        cur.executemany(
            """
            INSERT OR REPLACE INTO intervalproduction
            (ID, unixtime, HR_COUNTER1, HR_COUNTER2, production_rate)
            VALUES (?, ?, ?, ?, ?)
            """,
            buffer,
        )
        conn.commit()
        total += len(buffer)

    return total


def estimate_sampling_seconds(conn: sqlite3.Connection) -> int:
    cur = conn.cursor()
    unixtimes = [
        row[0]
        for row in cur.execute("SELECT unixtime FROM intervalproduction ORDER BY unixtime").fetchall()
    ]
    if len(unixtimes) < 2:
        return 300

    diffs: list[int] = []
    prev = unixtimes[0]
    for curr in unixtimes[1:]:
        diff = int(curr - prev)
        prev = curr
        if 0 < diff <= 86400:
            diffs.append(diff)

    if not diffs:
        return 300

    return int(Counter(diffs).most_common(1)[0][0])


def create_monthly_coverage_view(
    conn: sqlite3.Connection,
    sampling_seconds: int,
    limit_analysis: bool,
) -> None:
    cur = conn.cursor()
    cur.execute("DROP VIEW IF EXISTS vw_monthly_coverage")
    analysis_filter = analysis_filter_clause(limit_analysis)
    cur.execute(
        f"""
        CREATE VIEW vw_monthly_coverage AS
        WITH monthly AS (
            SELECT
                strftime('%Y-%m', datetime(unixtime, 'unixepoch')) AS month_year,
                COUNT(*) AS measured_points,
                SUM(
                    CASE
                        WHEN COALESCE(HR_COUNTER1, 0) > 150
                        THEN COALESCE(HR_COUNTER1, 0)
                        ELSE 0
                    END
                ) AS produced_units_marcha,
                SUM(
                    CASE
                        WHEN COALESCE(HR_COUNTER1, 0) > 150
                        THEN 1
                        ELSE 0
                    END
                ) AS marcha_points
            FROM intervalproduction
            {analysis_filter}
            GROUP BY month_year
        ),
        monthly_hours AS (
            SELECT
                month_year,
                produced_units_marcha,
                marcha_points,
                ROUND((marcha_points * {sampling_seconds}) / 3600.0, 2) AS horas_en_marcha,
                ROUND((measured_points * {sampling_seconds}) / 3600.0, 2) AS horas_medidas,
                ROUND((julianday(month_year || '-01', '+1 month') - julianday(month_year || '-01')) * 24.0, 2) AS horas_totales
            FROM monthly
        )
        SELECT
            month_year,
            horas_en_marcha,
            horas_medidas,
            ROUND(horas_medidas * {WORKDAY_RATIO} * {WORKWEEK_RATIO}, 2) AS horas_planificadas_medidas,
            ROUND(
                CASE
                    WHEN marcha_points > 0
                    AND ((produced_units_marcha * 100.0) / (marcha_points * {MAX_UNITS_PER_SAMPLE})) <= 100.0
                    THEN (produced_units_marcha * 100.0) / (marcha_points * {MAX_UNITS_PER_SAMPLE})
                    ELSE NULL
                END,
                2
            ) AS performance,
            ROUND(horas_totales * {WORKWEEK_RATIO} * {WORKDAY_RATIO}, 2) AS horas_planificadas,
            ROUND(
                CASE
                    WHEN (horas_medidas * {WORKDAY_RATIO} * {WORKWEEK_RATIO}) > 0
                    THEN (horas_en_marcha * 100.0) / (horas_medidas * {WORKDAY_RATIO} * {WORKWEEK_RATIO})
                    ELSE NULL
                END,
                2
            ) AS dispo_ajustado_4d,
            horas_totales,
            ROUND(
                MIN(100.0, CASE
                    WHEN horas_totales > 0
                    THEN (horas_medidas * 100.0) / horas_totales
                    ELSE NULL
                END),
                2
            ) AS porcentaje_cubierto
        FROM monthly_hours
        ORDER BY month_year
        """
    )
    conn.commit()


def monthly_coverage_rows(conn: sqlite3.Connection) -> list[MonthlyCoverageRow]:
    rows = conn.cursor().execute(
        """
        SELECT
            month_year,
            horas_en_marcha,
            horas_medidas,
            horas_planificadas_medidas,
            performance,
            dispo_ajustado_4d,
            horas_planificadas,
            horas_totales,
            porcentaje_cubierto
        FROM vw_monthly_coverage
        ORDER BY month_year
        """
    ).fetchall()

    def fmt_hours(value: object) -> str:
        if value is None:
            return "NaN h"
        return f"{float(value):,.2f} h"

    def fmt_pct(value: object) -> str:
        if value is None:
            return "NaN %"
        return f"{float(value):,.2f} %"

    return [
        MonthlyCoverageRow(
            month_year=row[0],
            horas_en_marcha=fmt_hours(row[1]),
            horas_calendario_medidas=fmt_hours(row[2]),
            horas_planificadas_medidas=fmt_hours(row[3]),
            performance=fmt_pct(row[4]),
            dispo_ajustado_4d=fmt_pct(row[5]),
            horas_planificadas_calendario=fmt_hours(row[6]),
            horas_totales_calendario=fmt_hours(row[7]),
            porcentaje_medido=fmt_pct(row[8]),
        )
        for row in rows
    ]


def period_summary(conn: sqlite3.Connection, granularity: str, limit_analysis: bool) -> list[PeriodSummary]:
    sampling_seconds = estimate_sampling_seconds(conn)
    period_expr = period_sql_expr(granularity)
    analysis_filter = analysis_filter_clause(limit_analysis)
    cur = conn.cursor()
    rows = cur.execute(
        f"""
        SELECT
            CAST(strftime('%Y', datetime(unixtime, 'unixepoch')) AS INTEGER) AS year,
            {period_expr} AS period_idx,
            COUNT(*) AS rows,
            COUNT(DISTINCT unixtime) AS observed_points,
            MIN(unixtime) AS min_unixtime,
            MAX(unixtime) AS max_unixtime,
            SUM(HR_COUNTER1) AS total_hr_counter1,
            SUM(HR_COUNTER2) AS total_hr_counter2,
            SUM(HR_COUNTER1) AS total_pieces,
            AVG(production_rate) AS avg_production_rate
        FROM intervalproduction
        {analysis_filter}
        GROUP BY year, period_idx
        ORDER BY year, period_idx
        """
    ).fetchall()

    if not rows:
        raise RuntimeError("La tabla intervalproduction esta vacia.")

    summary: list[PeriodSummary] = []
    for row in rows:
        year, period_idx, nrows, observed_points, min_u, max_u, c1, c2, total_pieces, avg_rate = row
        observed_count = float(observed_points or 0)
        effective_seconds = observed_count * float(sampling_seconds)
        calendar_seconds = 0.0
        if min_u is not None and max_u is not None:
            calendar_seconds = float((max_u - min_u) + sampling_seconds)

        coverage_pct = math.nan
        if calendar_seconds > 0:
            coverage_pct = (effective_seconds / calendar_seconds) * 100.0

        year_value = int(year)
        period_idx_value = int(period_idx)
        summary.append(
            PeriodSummary(
                year=year_value,
                period_idx=period_idx_value,
                period=format_period(year_value, period_idx_value, granularity),
                rows=float(nrows or 0),
                observed_points=observed_count,
                calendar_days=calendar_seconds / 86400.0,
                effective_days=effective_seconds / 86400.0,
                coverage_pct=coverage_pct,
                total_hr_counter1=float(c1 or 0),
                total_hr_counter2=float(c2 or 0),
                total_pieces=float(total_pieces or 0),
                avg_production_rate=float(avg_rate) if avg_rate is not None else math.nan,
            )
        )
    return summary


def write_csv(summary: list[PeriodSummary], out_path: Path) -> None:
    if not summary:
        return

    columns = [
        "year",
        "period_idx",
        "period",
        "rows",
        "observed_points",
        "calendar_days",
        "effective_days",
        "coverage_pct",
        "total_hr_counter1",
        "total_hr_counter2",
        "total_pieces",
        "avg_production_rate",
    ]
    with out_path.open("w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=columns)
        writer.writeheader()
        for row in summary:
            writer.writerow(row.to_row())
