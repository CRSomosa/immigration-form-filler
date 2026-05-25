"""Form registry - maps form codes to their schemas."""
from __future__ import annotations

from typing import Dict, List

from .base import FormSchema
from .g28 import G28
from .i130 import I130


_REGISTRY: Dict[str, FormSchema] = {
    "G-28": G28,
    "I-130": I130,
}


def get(code: str) -> FormSchema:
    if code not in _REGISTRY:
        raise KeyError(f"Unknown form code: {code}. Available: {list(_REGISTRY)}")
    return _REGISTRY[code]


def list_codes() -> List[str]:
    return sorted(_REGISTRY.keys())


def list_schemas() -> List[FormSchema]:
    return [_REGISTRY[code] for code in list_codes()]
