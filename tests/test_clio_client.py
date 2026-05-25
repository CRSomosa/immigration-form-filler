"""Tests for the mock Clio client."""
from __future__ import annotations

from src.clio_client import ClioClient


def test_lists_matters():
    c = ClioClient()
    matters = c.list_matters()
    assert len(matters) >= 3
    assert all(m.id and m.display_number for m in matters)


def test_get_matter_by_id():
    c = ClioClient()
    m = c.get_matter("mat-001")
    assert m is not None
    assert m.display_number == "2026-IMM-001"


def test_get_matter_returns_none_for_unknown_id():
    c = ClioClient()
    assert c.get_matter("nonexistent") is None


def test_get_matter_contacts_returns_primary_plus_related():
    c = ClioClient()
    contacts = c.get_matter_contacts("mat-001")
    # mat-001 has petitioner ct-001 + beneficiary ct-002
    assert "ct-001" in contacts
    assert "ct-002" in contacts


def test_g28_only_case_has_no_related_contacts():
    c = ClioClient()
    m = c.get_matter("mat-003")
    assert m.related_contact_ids == []


def test_contact_custom_fields_propagate():
    c = ClioClient()
    petitioner = c.get_contact("ct-001")
    assert petitioner.custom_fields.get("citizenship_status") == "Citizen"
