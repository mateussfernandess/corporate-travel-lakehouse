"""Carga incremental e idempotente na Bronze (append-only, tudo como texto)."""
from __future__ import annotations

import duckdb

from ingestion.client import SourceClient
from warehouse.engine import create_schemas

EVENT_TABLES = {
    "booking_items": (
        "raw_booking_items",
        ["booking_item_id", "booking_id", "company_id", "traveler_id", "service_type", "status",
         "requested_at", "travel_date", "paid_amount", "lowest_fare_amount",
         "reference_fare_amount", "is_out_of_policy", "policy_violation_reason",
         "source_updated_at", "ingested_at"],
    ),
    "nps_responses": (
        "raw_nps_responses",
        ["response_id", "booking_id", "score", "channel", "comment", "responded_at",
         "ingested_at"],
    ),
}
REFERENCE_TABLES = {
    "companies": ("raw_companies", ["company_id", "company_name", "domain"]),
    "travelers": ("raw_travelers",
                  ["traveler_id", "company_id", "full_name", "email", "cost_center"]),
}


def _create(con: duckdb.DuckDBPyConnection, table: str, columns: list[str]) -> None:
    spec = ", ".join(f"{column} VARCHAR" for column in columns)
    con.execute(f"CREATE TABLE IF NOT EXISTS bronze_travel.{table} ({spec})")


def _insert(con, table: str, columns: list[str], rows: list[dict]) -> None:
    if not rows:
        return
    # Inserção em bloco: uma lista por coluna, expandida com UNNEST.
    select = ", ".join("UNNEST(?::VARCHAR[])" for _ in columns)
    values = [[row.get(column) for row in rows] for column in columns]
    con.execute(f"INSERT INTO bronze_travel.{table} SELECT {select}", values)


def load(con: duckdb.DuckDBPyConnection, client: SourceClient) -> dict[str, int]:
    """Carrega o que é novo e devolve as linhas gravadas por entidade.

    A marca d'água é o maior ``ingested_at`` já gravado. Zero linhas não é erro
    aqui de propósito: quem detecta a falha silenciosa é o check de recência.
    """
    create_schemas(con)
    loaded: dict[str, int] = {}
    con.execute("BEGIN")
    try:
        for entity, (table, columns) in EVENT_TABLES.items():
            _create(con, table, columns)
            watermark = con.execute(
                f"SELECT MAX(ingested_at) FROM bronze_travel.{table}").fetchone()[0]
            rows = client.fetch(entity, watermark)
            _insert(con, table, columns, rows)
            loaded[entity] = len(rows)
        for entity, (table, columns) in REFERENCE_TABLES.items():
            # Cadastros são carga completa: substituídos a cada execução.
            _create(con, table, columns)
            con.execute(f"DELETE FROM bronze_travel.{table}")
            rows = client.fetch(entity, None)
            _insert(con, table, columns, rows)
            loaded[entity] = len(rows)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return loaded
