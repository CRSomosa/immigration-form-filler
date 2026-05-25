"""Tests for the form schema registry."""
from __future__ import annotations

import pytest

from src.forms import FieldType, get, list_codes
from src.forms.base import FormField, FormSchema


def test_registry_lists_g28_and_i130():
    codes = list_codes()
    assert "G-28" in codes
    assert "I-130" in codes


def test_g28_has_required_attorney_fields():
    s = get("G-28")
    names = {f.name for f in s.required_fields()}
    for must in [
        "attorney.full_name", "attorney.bar_number",
        "attorney.firm_name", "attorney.phone", "attorney.email",
        "client.family_name", "client.given_name",
        "case.form_being_filed",
    ]:
        assert must in names, f"{must} should be required on G-28"


def test_i130_has_both_petitioner_and_beneficiary_sections():
    s = get("I-130")
    assert "Petitioner" in s.sections
    assert "Beneficiary" in s.sections


def test_unknown_code_raises():
    with pytest.raises(KeyError):
        get("XX-999")


def test_all_fields_have_pdf_field_mapping():
    """Every field that the schema declares should map to a pdf_field."""
    for code in list_codes():
        s = get(code)
        unmapped = [f.name for f in s.fields if not f.pdf_field]
        assert unmapped == [], f"{code} has unmapped fields: {unmapped}"


def test_field_section_grouping_returns_only_that_section():
    s = get("G-28")
    atty = s.fields_by_section("Attorney")
    assert all(f.section == "Attorney" for f in atty)
    assert len(atty) >= 5
