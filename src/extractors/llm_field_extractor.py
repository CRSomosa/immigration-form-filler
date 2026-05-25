"""LLM-based extraction of canonical fields from free-form documents.

Given a doc (text) and a list of field names to look for, we ask the LLM
to return a JSON dict of {canonical_name: {value, confidence, note}}.
The LLM is instructed to return null when the field is not in the text.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

from .base import ExtractedField


_EXTRACT_PROMPT = (
    "You are extracting structured fields from a single source document for "
    "a USCIS form. From the DOCUMENT below, extract any of the requested "
    "FIELDS. For each field:\n"
    "- value: the extracted value as a string (ISO date for dates: yyyy-mm-dd)\n"
    "- confidence: 0.0-1.0 - how sure you are it's correct and the right field\n"
    "- note: a one-line justification (or 'not found')\n\n"
    "Reply ONLY with a JSON object whose keys are field names and whose "
    "values are {{\"value\": ..., \"confidence\": ..., \"note\": ...}}. "
    "OMIT fields not present in the document (don't write null entries).\n\n"
    "FIELDS REQUESTED:\n{fields}\n\n"
    "DOCUMENT ({source}):\n{text}"
)


def _format_fields(fields: List[dict]) -> str:
    """fields = [{name, label, type, help}]"""
    return "\n".join(
        f"- {f['name']} ({f['type']}): {f['label']}"
        + (f"  -- {f['help']}" if f.get('help') else "")
        for f in fields
    )


def _parse_json(raw: str) -> dict:
    m = re.search(r"\{[\s\S]*\}", raw)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return {}


def extract_from_text(
    text: str,
    source_name: str,
    field_specs: List[dict],
    llm,
    max_chars: int = 6000,
) -> Dict[str, ExtractedField]:
    """Run the LLM extraction over a single text source.

    `field_specs` is a list of {name, label, type, help} dicts describing
    the canonical fields we want pulled from the document.
    """
    if not text.strip() or not field_specs:
        return {}

    snippet = text[:max_chars]
    prompt = _EXTRACT_PROMPT.format(
        fields=_format_fields(field_specs),
        text=snippet,
        source=source_name,
    )
    try:
        raw = llm.chat(
            [{"role": "user", "content": prompt}],
            temperature=0.0,
        )
    except Exception as exc:
        return {}

    data = _parse_json(raw)
    out: Dict[str, ExtractedField] = {}
    for name, payload in data.items():
        if not isinstance(payload, dict):
            continue
        value = payload.get("value")
        if value in (None, "", "null"):
            continue
        try:
            confidence = float(payload.get("confidence", 0.5))
        except (TypeError, ValueError):
            confidence = 0.5
        out[name] = ExtractedField(
            name=name,
            value=str(value),
            source=f"llm:{source_name}",
            confidence=max(0.0, min(1.0, confidence)),
            note=str(payload.get("note", "")),
        )
    return out


def extract_from_files(
    paths: List[Path],
    field_specs: List[dict],
    llm,
) -> Dict[str, ExtractedField]:
    """Loop over multiple source docs. Later docs OVERWRITE earlier ones
    only if their confidence is strictly higher.
    """
    accumulated: Dict[str, ExtractedField] = {}
    for p in paths:
        text = Path(p).read_text(encoding="utf-8", errors="ignore")
        partial = extract_from_text(text, Path(p).name, field_specs, llm)
        for k, v in partial.items():
            existing = accumulated.get(k)
            if existing is None or v.confidence > existing.confidence:
                accumulated[k] = v
    return accumulated
