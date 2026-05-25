"""Form schema primitives.

A `FormSchema` describes a USCIS form as a list of canonical fields. Each
canonical field has a stable name (e.g. "client.given_name") that the
mapper can populate from any source (Clio, intake JSON, LLM extraction)
without knowing anything about the PDF layout.

A separate `pdf_field` attribute maps the canonical name to the AcroForm
field name in the actual USCIS PDF. Keeping these decoupled means you can
plug in a real USCIS PDF later just by updating `pdf_field` values.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class FieldType(str, Enum):
    TEXT = "text"
    DATE = "date"          # ISO yyyy-mm-dd
    PHONE = "phone"
    EMAIL = "email"
    CHECKBOX = "checkbox"  # bool
    COUNTRY = "country"    # ISO 3166 or full name
    ZIP = "zip"
    STATE = "state"
    A_NUMBER = "a_number"  # USCIS Alien Registration (9 digits)
    SSN = "ssn"
    USCIS_NUMBER = "uscis_number"
    LONG_TEXT = "long_text"


@dataclass
class FormField:
    name: str                     # canonical hierarchical name, e.g. "client.given_name"
    label: str                    # human-readable label for the UI
    type: FieldType = FieldType.TEXT
    required: bool = False
    pdf_field: Optional[str] = None   # AcroForm field name in the actual PDF
    section: str = "general"      # for grouping in the UI
    max_length: Optional[int] = None
    help: str = ""


@dataclass
class FormSchema:
    code: str                     # "G-28", "I-130"
    title: str
    description: str
    fields: List[FormField] = field(default_factory=list)
    sections: List[str] = field(default_factory=list)

    def field_by_name(self, name: str) -> Optional[FormField]:
        for f in self.fields:
            if f.name == name:
                return f
        return None

    def required_fields(self) -> List[FormField]:
        return [f for f in self.fields if f.required]

    def fields_by_section(self, section: str) -> List[FormField]:
        return [f for f in self.fields if f.section == section]
