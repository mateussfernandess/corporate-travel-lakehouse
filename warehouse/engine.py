"""Motor local: o SQL é escrito em dialeto BigQuery e traduzido para DuckDB.

Assim existe uma única fonte de verdade para as transformações.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import sqlglot

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ["bronze_travel", "silver_travel", "gold_analytics"]
TRANSFORMS = [
    "silver/01_dim_companies.sql",
    "silver/02_dim_travelers.sql",
    "silver/03_stg_booking_items.sql",
    "silver/04_fact_booking_items.sql",
    "silver/05_booking_items_rejected.sql",
    "silver/06_fact_nps.sql",
    "gold/01_mart_savings_overview.sql",
    "gold/02_mart_policy_compliance.sql",
    "gold/03_mart_traveler_nps.sql",
    "gold/04_semantic_catalog.sql",
]


def connect(db_path: str | Path, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    if not read_only:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path), read_only=read_only)
    con.execute("SET TimeZone = 'UTC'")
    return con


def to_duckdb(sql: str) -> list[str]:
    return [s for s in sqlglot.transpile(sql, read="bigquery", write="duckdb") if s.strip()]


def run_sql(con: duckdb.DuckDBPyConnection, sql: str) -> duckdb.DuckDBPyConnection:
    """Executa um ou mais comandos BigQuery e devolve o cursor do último."""
    cursor = con
    for statement in to_duckdb(sql):
        cursor = con.execute(statement)
    return cursor


def create_schemas(con: duckdb.DuckDBPyConnection) -> None:
    for schema in SCHEMAS:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")


def transform(con: duckdb.DuckDBPyConnection) -> None:
    """Reconstrói Silver e Gold a partir da Bronze (idempotente)."""
    create_schemas(con)
    for relative in TRANSFORMS:
        run_sql(con, (ROOT / "warehouse" / relative).read_text(encoding="utf-8"))
