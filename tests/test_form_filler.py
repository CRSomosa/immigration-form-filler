"""Tests for the PDF form filler."""
from __future__ import annotations

from pathlib import Path

from src.form_filler import fill_pdf, list_pdf_fields, validate_required


TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "data" / "form_templates"


def test_template_pdfs_exist():
    assert (TEMPLATES_DIR / "g28_template.pdf").exists()
    assert (TEMPLATES_DIR / "i130_template.pdf").exists()


def test_template_has_acroform_fields():
    fields = list_pdf_fields(TEMPLATES_DIR / "g28_template.pdf")
    assert "atty_name" in fields
    assert "client_family_name" in fields


def test_fill_pdf_writes_values(tmp_path: Path):
    out = tmp_path / "filled.pdf"
    fill_pdf(
        TEMPLATES_DIR / "g28_template.pdf",
        out,
        {
            "atty_name": "Test Attorney",
            "atty_bar": "TEST-1234",
            "client_family_name": "Doe",
        },
    )
    assert out.exists()
    filled = list_pdf_fields(out)
    assert filled.get("atty_name") == "Test Attorney"
    assert filled.get("client_family_name") == "Doe"


def test_fill_pdf_ignores_unknown_field_names(tmp_path: Path):
    out = tmp_path / "filled.pdf"
    fill_pdf(
        TEMPLATES_DIR / "g28_template.pdf",
        out,
        {"this_field_does_not_exist": "ignored", "atty_name": "Real"},
    )
    filled = list_pdf_fields(out)
    assert filled.get("atty_name") == "Real"


def test_validate_required():
    missing = validate_required(
        {"atty_name": "x"},
        ["atty_name", "atty_bar", "client_family_name"],
    )
    assert "atty_bar" in missing
    assert "client_family_name" in missing
    assert "atty_name" not in missing
