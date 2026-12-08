"""API analítica local sobre a camada Gold (somente leitura)."""
from __future__ import annotations

import os
import secrets
from datetime import date
from typing import Annotated

import duckdb
from fastapi import Depends, FastAPI, Header, HTTPException, Query

from warehouse.engine import ROOT, connect

app = FastAPI(
    title="VoyageFlow Analytics API (dados sintéticos)",
    version="0.1.0",
    description="Projeto de portfólio. Todos os dados são artificiais.",
)


def db_path() -> str:
    return os.environ.get("LAKEHOUSE_DB", str(ROOT / "data" / "lakehouse.duckdb"))


def require_api_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    """A chave vem do ambiente. Sem chave configurada, as rotas ficam fechadas."""
    expected = os.environ.get("API_KEY")
    if not expected:
        raise HTTPException(503, "API_KEY não configurada")
    if not x_api_key or not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "chave inválida")


def query(sql: str, params: list) -> list[dict]:
    try:
        con = connect(db_path(), read_only=True)
    except duckdb.IOException as error:
        raise HTTPException(503, "base indisponível: rode `python tasks.py demo`") from error
    try:
        cursor = con.execute(sql, params)
        names = [column[0] for column in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
    finally:
        con.close()


# Os nomes de coluna abaixo são fixos no código; valores do usuário vão só como parâmetros.
def filtered(table: str, month_column: str, company_id: str | None, start: date | None,
             end: date | None, limit: int) -> list[dict]:
    clauses, params = [], []
    for clause, value in (("company_id = ?", company_id), (f"{month_column} >= ?", start),
                          (f"{month_column} <= ?", end)):
        if value is not None:
            clauses.append(clause)
            params.append(value)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return query(
        f"SELECT * FROM gold_analytics.{table} {where} ORDER BY ALL LIMIT ?", [*params, limit])


CompanyId = Annotated[str | None, Query(pattern=r"^CMP-\d{3}$")]
Limit = Annotated[int, Query(ge=1, le=1000)]
protected = [Depends(require_api_key)]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict:
    query("SELECT 1 FROM gold_analytics.mart_savings_overview LIMIT 1", [])
    return {"status": "ready"}


@app.get("/v1/analytics/savings", dependencies=protected)
def savings(company_id: CompanyId = None, start: date | None = None, end: date | None = None,
            limit: Limit = 100) -> list[dict]:
    return filtered("mart_savings_overview", "travel_month", company_id, start, end, limit)


@app.get("/v1/analytics/policy-compliance", dependencies=protected)
def compliance(company_id: CompanyId = None, start: date | None = None,
               end: date | None = None, limit: Limit = 100) -> list[dict]:
    return filtered("mart_policy_compliance", "travel_month", company_id, start, end, limit)


@app.get("/v1/analytics/nps", dependencies=protected)
def nps(company_id: CompanyId = None, start: date | None = None, end: date | None = None,
        limit: Limit = 100) -> list[dict]:
    return filtered("mart_traveler_nps", "response_month", company_id, start, end, limit)


@app.get("/v1/ops/qa-status", dependencies=protected)
def qa_status() -> list[dict]:
    return query("""
        SELECT check_name, layer, severity, status, violations, run_at
        FROM silver_travel.qa_check_history
        WHERE run_id = (SELECT run_id FROM silver_travel.qa_check_history
                        ORDER BY run_at DESC LIMIT 1)
        ORDER BY check_name""", [])
