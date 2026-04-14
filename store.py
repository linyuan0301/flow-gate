"""Local JSON persistence for flow-gate."""

import json
import os
from datetime import datetime, date
from pathlib import Path
from typing import Any


DATA_DIR = Path.home() / ".flow-gate"
DATA_FILE = DATA_DIR / "data.json"


def _ensure_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load() -> dict[str, Any]:
    _ensure_dir()
    if not DATA_FILE.exists():
        return {"records": []}
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"records": []}


def save(data: dict[str, Any]) -> None:
    _ensure_dir()
    DATA_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def append_record(record: dict[str, Any]) -> None:
    data = load()
    data.setdefault("records", []).append(record)
    save(data)


def today_records() -> list[dict[str, Any]]:
    today = date.today().isoformat()
    data = load()
    return [
        r for r in data.get("records", [])
        if r.get("timestamp", "").startswith(today)
    ]


def clear_today() -> None:
    today = date.today().isoformat()
    data = load()
    data["records"] = [
        r for r in data.get("records", [])
        if not r.get("timestamp", "").startswith(today)
    ]
    save(data)


def all_time_peak() -> float:
    data = load()
    scores = [r.get("flow_score", 0) for r in data.get("records", [])]
    return max(scores) if scores else 0.0


def current_social_balance() -> float:
    """Return the most recent social_balance value, or 0 if no records."""
    data = load()
    records = data.get("records", [])
    if not records:
        return 0.0
    return records[-1].get("social_balance", 0.0)
