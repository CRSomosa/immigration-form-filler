"""Tests for the mapper that combines Clio + intake + LLM extraction."""
from __future__ import annotations

from src.clio_client import ClioClient
from src.extractors import ExtractedField
from src.forms import get
from src.mapper import build_mapping, to_pdf_field_dict, FIRM_DEFAULTS


def _setup_garcia():
    clio = ClioClient()
    matter = clio.get_matter("mat-001")
    petitioner = clio.get_contact(matter.primary_client_id)
    beneficiary = clio.get_contact(matter.related_contact_ids[0])
    return matter, petitioner, beneficiary


def test_g28_uses_firm_defaults_for_attorney():
    clio = ClioClient()
    matter = clio.get_matter("mat-003")
    petitioner = clio.get_contact(matter.primary_client_id)
    g28 = get("G-28")
    res = build_mapping(g28, matter, petitioner=petitioner, beneficiary=None)
    assert res.fields["attorney.full_name"].value == FIRM_DEFAULTS["attorney.full_name"]
    assert res.fields["attorney.full_name"].source.startswith("default")


def test_g28_pulls_client_from_clio():
    clio = ClioClient()
    matter = clio.get_matter("mat-003")
    petitioner = clio.get_contact(matter.primary_client_id)
    g28 = get("G-28")
    res = build_mapping(g28, matter, petitioner=petitioner, beneficiary=None)
    assert res.fields["client.given_name"].value == "Arjun"
    assert res.fields["client.family_name"].value == "Singh"
    assert res.fields["client.a_number"].value == "987654321"


def test_i130_populates_both_parties():
    matter, pet, ben = _setup_garcia()
    i130 = get("I-130")
    res = build_mapping(i130, matter, petitioner=pet, beneficiary=ben)
    assert res.fields["petitioner.given_name"].value == "María"
    assert res.fields["beneficiary.given_name"].value == "Carlos"
    assert res.fields["beneficiary.country_of_citizenship"].value == "Colombia"


def test_i130_relationship_metadata_from_matter_custom_fields():
    matter, pet, ben = _setup_garcia()
    i130 = get("I-130")
    res = build_mapping(i130, matter, petitioner=pet, beneficiary=ben)
    assert res.fields["relationship.type"].value == "Spouse"
    assert res.fields["relationship.marriage_date"].value == "2024-06-22"


def test_intake_overrides_replace_clio_values():
    matter, pet, ben = _setup_garcia()
    i130 = get("I-130")
    override = {
        "beneficiary.given_name": ExtractedField(
            name="beneficiary.given_name", value="CARLOS A.",
            source="intake_json:test", confidence=1.0,
        ),
    }
    res = build_mapping(i130, matter, petitioner=pet, beneficiary=ben,
                        intake_overrides=override)
    assert res.fields["beneficiary.given_name"].value == "CARLOS A."
    assert res.fields["beneficiary.given_name"].source.startswith("intake")


def test_llm_extraction_fills_blanks_only():
    matter, pet, ben = _setup_garcia()
    i130 = get("I-130")
    # LLM "found" the petitioner's first name with low confidence — should NOT win
    llm = {
        "petitioner.given_name": ExtractedField(
            name="petitioner.given_name", value="WRONG",
            source="llm:passport.txt", confidence=0.4,
        ),
        # But this canonical field is blank in Clio, so the LLM gets to fill it
        "beneficiary.i94_number": ExtractedField(
            name="beneficiary.i94_number", value="123456789012",
            source="llm:i94.txt", confidence=0.9,
        ),
    }
    res = build_mapping(i130, matter, petitioner=pet, beneficiary=ben,
                        llm_extractions=llm)
    assert res.fields["petitioner.given_name"].value == "María"  # Clio wins
    assert res.fields["beneficiary.i94_number"].value == "123456789012"  # LLM fills


def test_required_missing_is_detected():
    matter, pet, ben = _setup_garcia()
    # Strip the beneficiary's last name to force a missing required field
    ben.last_name = ""
    i130 = get("I-130")
    res = build_mapping(i130, matter, petitioner=pet, beneficiary=ben)
    assert "beneficiary.family_name" in res.missing_required


def test_to_pdf_field_dict_excludes_unmapped_canonical_names():
    matter, pet, ben = _setup_garcia()
    i130 = get("I-130")
    res = build_mapping(i130, matter, petitioner=pet, beneficiary=ben)
    pdf_values = to_pdf_field_dict(i130, res)
    # Should be using PDF field names, not canonical names
    assert "pet_family_name" in pdf_values
    assert "pet_given_name" in pdf_values
    assert "petitioner.given_name" not in pdf_values
