"""Atalhos do projeto, iguais no Windows, Linux e macOS.

Uso: python tasks.py <setup|demo|healthcheck|test|lint|api|bigquery>
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_PYTHON = ROOT / ".venv" / (
    "Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def run(*args: str) -> int:
    python = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable
    return subprocess.call([python, *args], cwd=ROOT)


def setup() -> int:
    if not VENV_PYTHON.exists():
        subprocess.check_call([sys.executable, "-m", "venv", str(ROOT / ".venv")])
    return run("-m", "pip", "install", "-q", "-r", "requirements-dev.txt")


TASKS = {
    "setup": setup,
    "demo": lambda: run("-m", "scripts.demo"),
    "healthcheck": lambda: run("-m", "qa.daily_healthcheck", *sys.argv[2:]),
    "test": lambda: run("-m", "pytest", "-q"),
    "lint": lambda: run("-m", "ruff", "check", "."),
    "api": lambda: run("-m", "uvicorn", "api.main:app", "--port", "8000"),
    "bigquery": lambda: run("-m", "scripts.bigquery_sandbox", *sys.argv[2:]),
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in TASKS:
        print(__doc__)
        sys.exit(2)
    sys.exit(TASKS[sys.argv[1]]())
