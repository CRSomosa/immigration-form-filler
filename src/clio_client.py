"""Clio API client - currently a mock backed by a local JSON file.

The interface is shaped after Clio's real REST API v4:
  https://app.clio.com/api/v4/documentation

To switch to the real API:
1. Register an app at https://app.clio.com/settings/developer_applications
2. Implement OAuth 2.0 (Authorization Code flow)
3. Replace the body of each method with HTTP calls using the OAuth token
4. Set CLIO_MODE=api in your .env

Both modes (mock + api) share the same method signatures so the rest of
the app is provider-agnostic.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from .config import settings


PROJECT_ROOT = Path(__file__).resolve().parent.parent
MOCK_DATA = PROJECT_ROOT / "data" / "sample_clio_export.json"


# -----------------------------------------------------------------------------
# Simplified domain types
# -----------------------------------------------------------------------------
@dataclass
class Contact:
    id: str
    type: str            # "Person" | "Company"
    first_name: str = ""
    middle_name: str = ""
    last_name: str = ""
    date_of_birth: str = ""        # ISO yyyy-mm-dd
    nationality: str = ""
    a_number: str = ""
    passport_number: str = ""
    passport_expiry: str = ""
    email: str = ""
    phone: str = ""
    address: Dict[str, str] = field(default_factory=dict)
    custom_fields: Dict[str, str] = field(default_factory=dict)


@dataclass
class Matter:
    id: str
    display_number: str
    description: str
    practice_area: str
    open_date: str
    status: str          # "Open" | "Pending" | "Closed"
    primary_client_id: str
    related_contact_ids: List[str] = field(default_factory=list)
    custom_fields: Dict[str, str] = field(default_factory=dict)


# -----------------------------------------------------------------------------
# Client
# -----------------------------------------------------------------------------
class ClioClient:
    """Provider-agnostic Clio client. Mock for now, OAuth later."""

    def __init__(self, mode: Optional[str] = None) -> None:
        self.mode = (mode or settings.clio_mode).lower()
        self._data: Optional[dict] = None
        if self.mode == "mock":
            self._load_mock_data()
        elif self.mode == "api":
            if not settings.clio_access_token:
                raise RuntimeError("CLIO_MODE=api but CLIO_ACCESS_TOKEN is not set")
        else:
            raise ValueError(f"Unknown CLIO_MODE: {self.mode}")

    def _load_mock_data(self) -> None:
        if not MOCK_DATA.exists():
            self._data = {"matters": [], "contacts": []}
            return
        self._data = json.loads(MOCK_DATA.read_text(encoding="utf-8"))

    # ---------- mock helpers ----------
    def _mock_matters(self) -> List[dict]:
        return (self._data or {}).get("matters", [])

    def _mock_contacts(self) -> List[dict]:
        return (self._data or {}).get("contacts", [])

    # ---------- public API ----------
    def list_matters(self) -> List[Matter]:
        if self.mode != "mock":
            raise NotImplementedError("Wire up the real Clio API call here")
        return [self._matter_from_dict(m) for m in self._mock_matters()]

    def get_matter(self, matter_id: str) -> Optional[Matter]:
        for m in self.list_matters():
            if m.id == matter_id:
                return m
        return None

    def list_contacts(self) -> List[Contact]:
        if self.mode != "mock":
            raise NotImplementedError("Wire up the real Clio API call here")
        return [self._contact_from_dict(c) for c in self._mock_contacts()]

    def get_contact(self, contact_id: str) -> Optional[Contact]:
        for c in self.list_contacts():
            if c.id == contact_id:
                return c
        return None

    def get_matter_contacts(self, matter_id: str) -> Dict[str, Contact]:
        """Return the matter's primary + related contacts, keyed by id."""
        matter = self.get_matter(matter_id)
        if matter is None:
            return {}
        wanted = {matter.primary_client_id, *matter.related_contact_ids}
        return {c.id: c for c in self.list_contacts() if c.id in wanted}

    # ---------- (de)serialization ----------
    def _matter_from_dict(self, d: dict) -> Matter:
        return Matter(
            id=str(d["id"]),
            display_number=d.get("display_number", ""),
            description=d.get("description", ""),
            practice_area=d.get("practice_area", ""),
            open_date=d.get("open_date", ""),
            status=d.get("status", "Open"),
            primary_client_id=str(d.get("primary_client_id", "")),
            related_contact_ids=[str(x) for x in d.get("related_contact_ids", [])],
            custom_fields=dict(d.get("custom_fields", {})),
        )

    def _contact_from_dict(self, d: dict) -> Contact:
        return Contact(
            id=str(d["id"]),
            type=d.get("type", "Person"),
            first_name=d.get("first_name", ""),
            middle_name=d.get("middle_name", ""),
            last_name=d.get("last_name", ""),
            date_of_birth=d.get("date_of_birth", ""),
            nationality=d.get("nationality", ""),
            a_number=d.get("a_number", ""),
            passport_number=d.get("passport_number", ""),
            passport_expiry=d.get("passport_expiry", ""),
            email=d.get("email", ""),
            phone=d.get("phone", ""),
            address=dict(d.get("address", {})),
            custom_fields=dict(d.get("custom_fields", {})),
        )
