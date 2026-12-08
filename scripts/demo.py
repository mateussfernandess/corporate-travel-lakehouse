"""Demonstração do zero: gerar, ingerir (Bronze), transformar (Silver/Gold) e validar (QA).

Roda dois cenários: operação saudável (com sujeira proposital) e ingestão atrasada.
Sai com código 0 somente se o QA se comportar como esperado nos dois.
"""
from __future__ import annotations

import shutil
import sys
from datetime import datetime
from pathlib import Path

from data_generator.generate import generate, write
from ingestion.client import MockOBTClient
from ingestion.loader import load
from qa.daily_healthcheck import render
from qa.runner import format_table, run_checks
from warehouse.engine import ROOT, connect, transform

# check de aviso -> chave do manifesto com a quantidade injetada
EXPECTED_WARNINGS = {
    "bronze_duplicate_items": "injected_duplicates",
    "silver_rejected_items": "injected_invalid_items",
    "silver_unclassified_reason": "injected_unclassified_reasons",
}


def run_scenario(base: Path, scenario: str, db_name: str, bookings: int = 4000):
    raw = base / "raw" / scenario
    dataset = generate(bookings=bookings, scenario=scenario)
    write(dataset, raw)
    db = base / db_name
    db.unlink(missing_ok=True)
    manifest = dataset["manifest"]
    as_of = datetime.fromisoformat(manifest["as_of"].replace("Z", "+00:00"))
    con = connect(db)
    try:
        loaded = load(con, MockOBTClient(raw))
        reloaded = load(con, MockOBTClient(raw))
        transform(con)
        results = run_checks(con, as_of, mode="open")
    finally:
        con.close()
    return manifest, loaded, reloaded, results, as_of


def verify(scenario: str, manifest: dict, reloaded: dict, results: list) -> list[str]:
    problems = []
    by_name = {r.check_name: r for r in results}
    for check, key in EXPECTED_WARNINGS.items():
        if by_name[check].violations != manifest[key]:
            problems.append(f"{scenario}: {check} achou {by_name[check].violations}, "
                            f"esperado {manifest[key]}")
    failed = {r.check_name for r in results if r.status == "FAIL"}
    expected = {"freshness_booking_items"} if scenario == "stale" else set()
    if failed != expected:
        problems.append(f"{scenario}: falhas {sorted(failed)}, esperado {sorted(expected)}")
    if reloaded["booking_items"] or reloaded["nps_responses"]:
        problems.append(f"{scenario}: a recarga duplicou linhas")
    return problems


def main() -> int:
    base = ROOT / "data"
    shutil.rmtree(base / "raw", ignore_errors=True)
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    problems: list[str] = []
    for scenario, db_name in (("healthy", "lakehouse.duckdb"),
                              ("stale", "lakehouse_stale.duckdb")):
        manifest, loaded, reloaded, results, as_of = run_scenario(base, scenario, db_name)
        print(f"\n=== Cenário: {scenario} ===")
        print(f"Bronze: {loaded['booking_items']} itens, "
              f"{loaded['nps_responses']} respostas de NPS")
        print(f"Recarga (idempotência): {reloaded['booking_items']} itens novos")
        print(f"Falhas injetadas: {manifest['injected_duplicates']} duplicatas, "
              f"{manifest['injected_invalid_items']} inválidos, "
              f"{manifest['injected_unclassified_reasons']} motivos sem categoria")
        print(format_table(results))
        problems += verify(scenario, manifest, reloaded, results)
        (reports / f"demo-{scenario}.md").write_text(
            render(results, "open", as_of, {}), encoding="utf-8")

    if problems:
        print("\nDEMO FALHOU:\n- " + "\n- ".join(problems))
        return 1
    print("\nDEMO OK: falhas propositais detectadas nas quantidades injetadas; "
          "o atraso de ingestão derrubou apenas o check de recência.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
