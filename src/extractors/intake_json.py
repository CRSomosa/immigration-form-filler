"""Read structured intake JSON files (canonical keys → values)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from .base import ExtractedField


def load_intake_json(path: str | Path) -> Dict[str, ExtractedField]:
    path = Path(path)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    out: Dict[str, ExtractedField] = {}
    for k, v in data.items():
        if v in (None, ""):
            continue
        out[k] = ExtractedField(
            name=k, value=str(v), source=f"intake_json:{path.name}",
            confidence=1.0, note="from structured intake JSON",
        )
    return out
