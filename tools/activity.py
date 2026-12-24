# -*- coding: utf-8 -*-
"""Histórico persistente das alterações feitas pelo Brave Manager."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent.parent)
LOG_DIR = ROOT / "logs"
LOG_FILE = LOG_DIR / "activity.jsonl"


def log(action: str, detail: str = "", ok: bool = True) -> dict:
    entry = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "action": action,
        "detail": detail,
        "ok": bool(ok),
    }
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass
    return entry


def recent(n: int = 30) -> list[dict]:
    if not LOG_FILE.is_file():
        return []
    entries = []
    try:
        for line in LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    except OSError:
        return []
    return list(reversed(entries[-n:]))


def last() -> dict | None:
    items = recent(1)
    return items[0] if items else None


def clear() -> None:
    try:
        LOG_FILE.unlink(missing_ok=True)
    except OSError:
        pass
