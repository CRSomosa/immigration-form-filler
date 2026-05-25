"""Tests for the field extractors."""
from __future__ import annotations

from pathlib import Path

from src.extractors import ExtractedField, load_intake_json
from src.extractors.llm_field_extractor import extract_from_text


class _StubLLM:
    """LLM stub that returns a fixed JSON response."""
    def __init__(self, response: str):
        self.response = response
        self.last_prompt = None

    def chat(self, messages, temperature=0.0):
        self.last_prompt = messages
        return self.response


def test_intake_json_loads(tmp_path: Path):
    p = tmp_path / "intake.json"
    p.write_text('{"client.given_name": "Maria", "client.a_number": "123456789"}')
    out = load_intake_json(p)
    assert out["client.given_name"].value == "Maria"
    assert out["client.given_name"].confidence == 1.0
    assert out["client.given_name"].source.startswith("intake_json")


def test_intake_json_skips_empty_values(tmp_path: Path):
    p = tmp_path / "intake.json"
    p.write_text('{"a": "", "b": null, "c": "kept"}')
    out = load_intake_json(p)
    assert "a" not in out
    assert "b" not in out
    assert out["c"].value == "kept"


def test_intake_json_missing_file_returns_empty(tmp_path: Path):
    out = load_intake_json(tmp_path / "nope.json")
    assert out == {}


def test_llm_extracts_fields():
    llm = _StubLLM(
        '{"beneficiary.given_name": {"value": "Carlos", "confidence": 0.95, "note": "from passport"}, '
        '"beneficiary.passport_number": {"value": "AS123456", "confidence": 0.99, "note": "MRZ"}}'
    )
    fields = [
        {"name": "beneficiary.given_name", "label": "Given name", "type": "text", "help": ""},
        {"name": "beneficiary.passport_number", "label": "Passport", "type": "text", "help": ""},
    ]
    out = extract_from_text("passport text", "passport.txt", fields, llm)
    assert out["beneficiary.given_name"].value == "Carlos"
    assert out["beneficiary.given_name"].source == "llm:passport.txt"
    assert out["beneficiary.passport_number"].value == "AS123456"


def test_llm_skips_null_values():
    llm = _StubLLM(
        '{"x": {"value": null, "confidence": 0.8}, "y": {"value": "kept", "confidence": 0.9}}'
    )
    fields = [{"name": "x", "label": "X", "type": "text"},
              {"name": "y", "label": "Y", "type": "text"}]
    out = extract_from_text("text", "src", fields, llm)
    assert "x" not in out
    assert "y" in out


def test_llm_handles_invalid_json_gracefully():
    llm = _StubLLM("Sorry, I cannot extract that.")
    fields = [{"name": "x", "label": "X", "type": "text"}]
    out = extract_from_text("text", "src", fields, llm)
    assert out == {}
