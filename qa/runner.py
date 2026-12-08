"""Executa os checks de qualidade e grava o histórico em silver_travel.qa_check_history."""
from __future__ import annotations

import tomllib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from warehouse.engine import run_sql

QA_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class CheckResult:
    check_name: str
    layer: str
    severity: str  # 'error' bloqueia; 'warn' apenas informa
    description: str
    violations: int
    detail: str

    @property
    def status(self) -> str:
        if self.violations == 0:
            return "PASS"
        return "FAIL" if self.severity == "error" else "WARN"


def load_config() -> dict:
    with (QA_DIR / "config.toml").open("rb") as handle:
        return tomllib.load(handle)


def read_checks(as_of: datetime, config: dict) -> list[tuple[dict, str]]:
    stamp = as_of.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S+00:00")
    checks = []
    for path in sorted((QA_DIR / "checks").glob("*.sql")):
        text = path.read_text(encoding="utf-8")
        meta = {"check_name": path.stem}
        for line in text.splitlines():
            if line.startswith("-- ") and ":" in line:
                key, value = line[3:].split(":", 1)
                meta[key.strip()] = value.strip()
        sql = text.replace("{{as_of}}", stamp).replace(
            "{{freshness_sla_hours}}", str(int(config["freshness_sla_hours"])))
        checks.append((meta, sql))
    return checks


def run_checks(con, as_of: datetime, mode: str = "adhoc",
               persist: bool = True) -> list[CheckResult]:
    results = []
    for meta, sql in read_checks(as_of, load_config()):
        violations, detail = run_sql(con, sql).fetchone()
        results.append(CheckResult(
            meta["check_name"], meta["layer"], meta["severity"], meta["description"],
            int(violations), detail))
    if persist:
        save(con, results, as_of, mode)
    return results


def save(con, results: list[CheckResult], as_of: datetime, mode: str) -> str:
    con.execute("""
        CREATE TABLE IF NOT EXISTS silver_travel.qa_check_history (
          run_id VARCHAR, run_at TIMESTAMPTZ, as_of TIMESTAMPTZ, mode VARCHAR,
          check_name VARCHAR, layer VARCHAR, severity VARCHAR, violations BIGINT,
          status VARCHAR, detail VARCHAR)""")
    run_id, run_at = uuid.uuid4().hex, datetime.now(UTC)
    con.executemany(
        "INSERT INTO silver_travel.qa_check_history VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [[run_id, run_at, as_of, mode, r.check_name, r.layer, r.severity, r.violations,
          r.status, r.detail] for r in results])
    return run_id


def has_failures(results: list[CheckResult]) -> bool:
    return any(result.status == "FAIL" for result in results)


def format_table(results: list[CheckResult]) -> str:
    lines = [f"{'STATUS':6}  {'CHECK':34}  {'VIOLAÇÕES':>9}"]
    lines += [f"{r.status:6}  {r.check_name:34}  {r.violations:>9}" for r in results]
    return "\n".join(lines)
