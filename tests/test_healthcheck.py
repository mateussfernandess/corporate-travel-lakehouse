import shutil

from qa.daily_healthcheck import main


def run(info, tmp_path, mode, as_of="2026-01-31T12:00:00Z"):
    db = tmp_path / "hc.duckdb"
    if not db.exists():
        shutil.copy(info["db"], db)
    code = main(["--mode", mode, "--db", str(db), "--as-of", as_of,
                 "--reports", str(tmp_path)])
    report = (tmp_path / f"healthcheck-{as_of[:10].replace('-', '')}-{mode}.md")
    return code, report.read_text(encoding="utf-8")


def test_open_then_close_compares_runs(scenarios, tmp_path):
    assert run(scenarios["healthy"], tmp_path, "open")[0] == 0
    code, report = run(scenarios["healthy"], tmp_path, "close")
    assert code == 0
    assert "Fechamento" in report and "| +0 |" in report


def test_stale_data_returns_error_and_action(scenarios, tmp_path):
    code, report = run(scenarios["stale"], tmp_path, "open")
    assert code == 1
    assert "## Ações" in report and "freshness_booking_items" in report


def test_missing_database(tmp_path):
    assert main(["--db", str(tmp_path / "nao-existe.duckdb")]) == 2
