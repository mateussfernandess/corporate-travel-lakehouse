"""Cliente da origem fictícia "TravelCore OBT"."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol


class SourceClient(Protocol):
    def fetch(self, entity: str, since: str | None) -> list[dict]: ...


class MockOBTClient:
    """Lê os arquivos sintéticos como se fossem respostas incrementais de uma API."""

    def __init__(self, raw_dir: Path):
        self.raw_dir = Path(raw_dir)

    def fetch(self, entity: str, since: str | None) -> list[dict]:
        path = self.raw_dir / f"{entity}.ndjson"
        with path.open(encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
        if since is None:
            return rows
        return [row for row in rows if row.get("ingested_at", "") > since]
