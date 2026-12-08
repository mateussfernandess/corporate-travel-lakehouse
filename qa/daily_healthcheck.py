"""Rotina diária de abertura e fechamento da operação, com relatório em Markdown.

Código de saída: 0 sem falhas, 1 com falha bloqueante, 2 se o banco não existir.
"""
from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from qa.runner import CheckResult, has_failures, run_checks
from warehouse.engine import connect


def previous_run(con, mode: str) -> dict[str, int]:
    """Violações da execução mais recente do modo informado, para comparação."""
    exists = con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'qa_check_history'"
    ).fetchone()[0]
    if not exists:
        return {}
    rows = con.execute("""
        SELECT check_name, violations FROM silver_travel.qa_check_history
        WHERE run_id = (SELECT run_id FROM silver_travel.qa_check_history
                        WHERE mode = ? ORDER BY run_at DESC LIMIT 1)""", [mode]).fetchall()
    return dict(rows)


def render(results: list[CheckResult], mode: str, as_of: datetime,
           baseline: dict[str, int]) -> str:
    title = "Fechamento" if mode == "close" else "Abertura"
    verdict = "ATENÇÃO: há falha bloqueante" if has_failures(results) else "Sem falhas bloqueantes"
    lines = [
        f"# Healthcheck diário: {title}", "",
        f"- Referência: {as_of:%Y-%m-%d %H:%M} UTC",
        f"- Resultado: **{verdict}**",
        "- Dados: 100% sintéticos", "",
        "| Status | Check | Camada | Violações | Variação desde a abertura | Detalhe |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for r in results:
        delta = (f"{r.violations - baseline[r.check_name]:+d}"
                 if r.check_name in baseline else "n/d")
        lines.append(f"| {r.status} | {r.check_name} | {r.layer} | {r.violations} "
                     f"| {delta} | {r.detail} |")
    failed = [r for r in results if r.status == "FAIL"]
    if failed:
        lines += ["", "## Ações"]
        lines += [f"- `{r.check_name}`: {r.description}. Ver docs/operations-runbook.md."
                  for r in failed]
    return "\n".join(lines) + "\n"


def parse_instant(value: str) -> datetime:
    moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["open", "close"], default="open")
    parser.add_argument("--db", default="data/lakehouse.duckdb")
    parser.add_argument("--as-of", help="instante de referência ISO 8601 (padrão: agora)")
    parser.add_argument("--reports", default="reports")
    args = parser.parse_args(argv)
    if not Path(args.db).exists():
        print(f"banco não encontrado: {args.db} (rode `python tasks.py demo` antes)",
              file=sys.stderr)
        return 2
    as_of = parse_instant(args.as_of) if args.as_of else datetime.now(UTC)
    con = connect(args.db)
    try:
        baseline = previous_run(con, "open") if args.mode == "close" else {}
        results = run_checks(con, as_of, mode=args.mode)
    finally:
        con.close()
    report = render(results, args.mode, as_of, baseline)
    out = Path(args.reports)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"healthcheck-{as_of:%Y%m%d}-{args.mode}.md"
    path.write_text(report, encoding="utf-8")
    print(report)
    print(f"Relatório: {path}")
    return 1 if has_failures(results) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
