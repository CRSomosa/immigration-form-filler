"""Common types for field extraction with provenance + confidence."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class ExtractedField:
    """A single canonical-field value plus where/how it was extracted."""
    name: str               # canonical field name e.g. "client.given_name"
    value: str              # always string for uniform handling; UI formats it
    source: str             # "clio" | "intake_json" | "llm:<doc_name>" | "default"
    confidence: float       # 0.0 - 1.0
    note: str = ""          # optional explanation for the paralegal

    def is_low_confidence(self, threshold: float = 0.75) -> bool:
        return self.confidence < threshold
