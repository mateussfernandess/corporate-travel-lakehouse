"""Gera um script BigQuery compatível com o Sandbox (sem DML, sem streaming).

Usa uma amostra pequena do gerador sintético, as mesmas transformações e os mesmos
checks do modo local, e grava ao lado o resultado esperado calculado no DuckDB.

Uso: python tasks.py bigquery [--bookings 150]
Saída: build/bigquery_sandbox.sql e build/bigquery_expected.csv
"""
from __future__ import annotations

import argparse
import csv
import io
import tempfile
from datetime import datetime
from pathlib import Path

from data_generator.generate import generate, write
from ingestion.client import MockOBTClient
from ingestion.loader import EVENT_TABLES, REFERENCE_TABLES, load
from qa.runner import load_config, read_checks
from warehouse.engine import ROOT, SCHEMAS, TRANSFORMS, connect, run_sql, transform

# Mesma consulta nos dois motores para comparar números.
PARITY_METRICS = {
    "bronze_items": "SELECT COUNT(*) FROM bronze_travel.raw_booking_items",
    "silver_items": "SELECT COUNT(*) FROM silver_travel.fact_booking_items",
    "silver_rejected": "SELECT COUNT(*) FROM silver_travel.booking_items_rejected",
    "silver_nps": "SELECT COUNT(*) FROM silver_travel.fact_nps",
    "gold_paid_cents": "SELECT CAST(ROUND(SUM(paid_amount) * 100) AS INT64) "
                       "FROM gold_analytics.mart_savings_overview",
    "gold_realized_cents": "SELECT CAST(ROUND(SUM(realized_savings_amount) * 100) AS INT64) "
                           "FROM gold_analytics.mart_savings_overview",
    "gold_missed_cents": "SELECT CAST(ROUND(SUM(missed_savings_amount) * 100) AS INT64) "
                         "FROM gold_analytics.mart_savings_overview",
    "gold_out_of_policy": "SELECT SUM(out_of_policy_items) "
                          "FROM gold_analytics.mart_policy_compliance",
    "gold_savings_rows": "SELECT COUNT(*) FROM gold_analytics.mart_savings_overview",
    "gold_compliance_rows": "SELECT COUNT(*) FROM gold_analytics.mart_policy_compliance",
    "gold_nps_rows": "SELECT COUNT(*) FROM gold_analytics.mart_traveler_nps",
    "gold_promoters": "SELECT SUM(promoters) FROM gold_analytics.mart_traveler_nps",
}


def literal(value) -> str:
    if value is None:
        return "NULL"
    escaped = str(value).replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n")
    return f"'{escaped}'"


def bronze_table(table: str, columns: list[str], rows: list[dict]) -> str:
    """CTAS a partir de um array literal: carga permitida no Sandbox sem INSERT."""
    spec = ", ".join(f"{column} STRING" for column in columns)
    body = ",\n".join(
        "(" + ",".join(literal(row.get(column)) for column in columns) + ")" for row in rows)
    return (f"CREATE OR REPLACE TABLE bronze_travel.{table} AS\n"
            f"SELECT * FROM UNNEST(ARRAY<STRUCT<{spec}>>[\n{body}\n]);")


def qa_union(as_of: datetime) -> str:
    parts = []
    for meta, sql in read_checks(as_of, load_config()):
        query = "\n".join(
            line for line in sql.splitlines() if not line.startswith("--")).strip().rstrip(";")
        parts.append(
            f"SELECT {literal(meta['check_name'])} AS check_name, "
            f"{literal(meta['severity'])} AS severity, violations, detail\n"
            f"FROM (\n{query}\n)")
    return "\nUNION ALL\n".join(parts)


def parity_union() -> str:
    return "\nUNION ALL ".join(
        f"SELECT {literal(name)} AS metric, ({sql}) AS value"
        for name, sql in PARITY_METRICS.items())


def build_script(dataset: dict) -> str:
    as_of = datetime.fromisoformat(dataset["manifest"]["as_of"].replace("Z", "+00:00"))
    blocks = [f"CREATE SCHEMA IF NOT EXISTS {schema};" for schema in SCHEMAS]
    for entity, (table, columns) in {**EVENT_TABLES, **REFERENCE_TABLES}.items():
        blocks.append(bronze_table(table, columns, dataset[entity]))
    blocks += [(ROOT / "warehouse" / path).read_text(encoding="utf-8").strip()
               for path in TRANSFORMS]
    # Histórico sem DML: recria a tabela unindo o que existe com a rodada atual.
    blocks.append(
        "CREATE TABLE IF NOT EXISTS silver_travel.qa_check_history (\n"
        "  run_at TIMESTAMP, check_name STRING, severity STRING, violations INT64, "
        "detail STRING\n);")
    blocks.append(
        "CREATE OR REPLACE TABLE silver_travel.qa_check_history AS\n"
        "SELECT run_at, check_name, severity, violations, detail "
        "FROM silver_travel.qa_check_history\nUNION ALL\n"
        "SELECT CURRENT_TIMESTAMP(), check_name, severity, violations, detail\nFROM (\n"
        f"{qa_union(as_of)}\n);")
    # Resultado final: checks da rodada e métricas de paridade, em uma única grade.
    blocks.append(
        "SELECT check_name AS metric, violations AS value\n"
        "FROM silver_travel.qa_check_history\nWHERE TRUE\n"
        "QUALIFY run_at = MAX(run_at) OVER ()\nUNION ALL\n"
        f"SELECT metric, value FROM (\n{parity_union()}\n)\nORDER BY metric;")
    return "\n\n".join(blocks) + "\n"


def expected_values(dataset: dict) -> dict[str, int]:
    as_of = datetime.fromisoformat(dataset["manifest"]["as_of"].replace("Z", "+00:00"))
    with tempfile.TemporaryDirectory() as tmp:
        write(dataset, Path(tmp))
        con = connect(":memory:")
        try:
            load(con, MockOBTClient(Path(tmp)))
            transform(con)
            values = {meta["check_name"]: int(run_sql(con, sql).fetchone()[0])
                      for meta, sql in read_checks(as_of, load_config())}
            for name, sql in PARITY_METRICS.items():
                values[name] = int(run_sql(con, sql).fetchone()[0])
        finally:
            con.close()
    return dict(sorted(values.items()))


def to_csv(values: dict[str, int]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["metric", "value"])
    writer.writerows(values.items())
    return buffer.getvalue()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bookings", type=int, default=150)
    args = parser.parse_args(argv)
    dataset = generate(bookings=args.bookings)
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    script = build_script(dataset)
    (out / "bigquery_sandbox.sql").write_text(script, encoding="utf-8", newline="\n")
    (out / "bigquery_expected.csv").write_text(
        to_csv(expected_values(dataset)), encoding="utf-8", newline="\n")
    print(f"build/bigquery_sandbox.sql ({len(script.encode()) / 1024:.0f} KiB) "
          "e build/bigquery_expected.csv")


if __name__ == "__main__":
    main()
