from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from scripts.demo import run_scenario
from warehouse.engine import connect

BOOKINGS = 800


@pytest.fixture(scope="session")
def scenarios(tmp_path_factory) -> dict:
    """Constrói os dois cenários uma única vez por execução de testes."""
    base: Path = tmp_path_factory.mktemp("lakehouse")
    built = {}
    for name in ("healthy", "stale"):
        manifest, loaded, reloaded, results, as_of = run_scenario(
            base, name, f"{name}.duckdb", bookings=BOOKINGS)
        built[name] = {
            "manifest": manifest, "loaded": loaded, "reloaded": reloaded,
            "results": {r.check_name: r for r in results}, "as_of": as_of,
            "db": base / f"{name}.duckdb", "raw": base / "raw" / name,
        }
    return built


@pytest.fixture
def healthy(scenarios, tmp_path):
    """Cópia descartável da base saudável, para testes que estragam dados."""
    info = scenarios["healthy"]
    copy = tmp_path / "copy.duckdb"
    shutil.copy(info["db"], copy)
    con = connect(copy)
    yield con, info
    con.close()
