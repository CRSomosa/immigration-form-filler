"""Map Clio matter + extracted fields → fully-populated canonical fields.

Strategy:
1. Start with empty dict
2. Layer in Clio data with high confidence (1.0) but provenance "clio"
3. Layer in intake JSON values (overwrite Clio if present, also conf 1.0)
4. Layer in LLM-extracted values BUT only fill blanks (don't overwrite
   structured sources)
5. Apply defaults for fields tied to the firm (attorney info)

The result is a dict of every canonical field the form needs, with
provenance and confidence so the paralegal can audit each value.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .clio_client import Contact, Matter
from .config import settings
from .extractors import ExtractedField
from .forms import FormSchema


# -----------------------------------------------------------------------------
# Default attorney info (the firm)
# -----------------------------------------------------------------------------
FIRM_DEFAULTS: Dict[str, str] = {
    "attorney.full_name":     "Carlos Ramos, Esq.",
    "attorney.bar_number":    "FL-1029384",
    "attorney.bar_state":     "FL",
    "attorney.firm_name":     "Ramos Immigration Law PLLC",
    "attorney.address_street": "1000 Brickell Avenue, Suite 200",
    "attorney.address_city":  "Miami",
    "attorney.address_state": "FL",
    "attorney.address_zip":   "33131",
    "attorney.phone":         "+1-305-555-1010",
    "attorney.email":         "carlos@ramosimmigration.example",
}


# -----------------------------------------------------------------------------
# Clio → canonical mapping
# -----------------------------------------------------------------------------
def _clio_petitioner_fields(petitioner: Optional[Contact]) -> Dict[str, str]:
    """For I-130: the US citizen / LPR petitioner."""
    if not petitioner:
        return {}
    out = {
        "petitioner.family_name": petitioner.last_name,
        "petitioner.given_name": petitioner.first_name,
        "petitioner.middle_name": petitioner.middle_name,
        "petitioner.date_of_birth": petitioner.date_of_birth,
        "petitioner.address_street": petitioner.address.get("street", ""),
        "petitioner.address_apt": petitioner.address.get("apt", ""),
        "petitioner.address_city": petitioner.address.get("city", ""),
        "petitioner.address_state": petitioner.address.get("state", ""),
        "petitioner.address_zip": petitioner.address.get("zip", ""),
        "petitioner.address_country": petitioner.address.get("country", ""),
        "petitioner.phone_daytime": petitioner.phone,
        "petitioner.email": petitioner.email,
        "petitioner.a_number": petitioner.a_number,
        "petitioner.place_of_birth_city": petitioner.custom_fields.get("place_of_birth_city", ""),
        "petitioner.place_of_birth_country": petitioner.custom_fields.get("place_of_birth_country", ""),
        "petitioner.citizenship_status": petitioner.custom_fields.get("citizenship_status", ""),
    }
    # SSN if present in custom_fields or directly
    ssn = getattr(petitioner, "ssn", "") or petitioner.custom_fields.get("ssn", "")
    if ssn:
        out["petitioner.ssn"] = ssn
    return {k: v for k, v in out.items() if v}


def _clio_beneficiary_fields(beneficiary: Optional[Contact]) -> Dict[str, str]:
    """For I-130: the foreign-national relative."""
    if not beneficiary:
        return {}
    out = {
        "beneficiary.family_name": beneficiary.last_name,
        "beneficiary.given_name": beneficiary.first_name,
        "beneficiary.middle_name": beneficiary.middle_name,
        "beneficiary.date_of_birth": beneficiary.date_of_birth,
        "beneficiary.country_of_citizenship": beneficiary.nationality,
        "beneficiary.a_number": beneficiary.a_number,
        "beneficiary.passport_number": beneficiary.passport_number,
        "beneficiary.passport_expiry": beneficiary.passport_expiry,
        "beneficiary.address_street": beneficiary.address.get("street", ""),
        "beneficiary.address_city": beneficiary.address.get("city", ""),
        "beneficiary.address_state_or_region": beneficiary.address.get("state", ""),
        "beneficiary.address_postal": beneficiary.address.get("zip", ""),
        "beneficiary.address_country": beneficiary.address.get("country", ""),
        "beneficiary.place_of_birth_city": beneficiary.custom_fields.get("place_of_birth_city", ""),
        "beneficiary.place_of_birth_country": beneficiary.custom_fields.get("place_of_birth_country", ""),
        "beneficiary.gender": beneficiary.custom_fields.get("gender", ""),
        "beneficiary.marital_status": beneficiary.custom_fields.get("marital_status", ""),
        "beneficiary.in_us": str(beneficiary.custom_fields.get("in_us", "")),
        "beneficiary.consulate_city": beneficiary.custom_fields.get("consulate_city", ""),
        "beneficiary.consulate_country": beneficiary.custom_fields.get("consulate_country", ""),
        "beneficiary.current_status": beneficiary.custom_fields.get("current_status", ""),
    }
    return {k: v for k, v in out.items() if v}


def _clio_client_fields(client: Optional[Contact]) -> Dict[str, str]:
    """For G-28: the represented client."""
    if not client:
        return {}
    out = {
        "client.family_name": client.last_name,
        "client.given_name": client.first_name,
        "client.middle_name": client.middle_name,
        "client.a_number": client.a_number,
    }
    return {k: v for k, v in out.items() if v}


def _clio_relationship_fields(matter: Matter) -> Dict[str, str]:
    cf = matter.custom_fields
    out = {
        "relationship.type": cf.get("relationship_type", ""),
        "relationship.marriage_date": cf.get("marriage_date", ""),
        "relationship.marriage_place": cf.get("marriage_place", ""),
    }
    return {k: v for k, v in out.items() if v}


def _clio_case_fields(matter: Matter) -> Dict[str, str]:
    cf = matter.custom_fields
    out = {
        "case.form_being_filed": cf.get("form_being_filed", ""),
        "case.uscis_receipt_number": cf.get("uscis_receipt_number", ""),
    }
    return {k: v for k, v in out.items() if v}


# -----------------------------------------------------------------------------
# Main mapper
# -----------------------------------------------------------------------------
@dataclass
class MappingResult:
    """All canonical fields for one form, ready for the UI."""
    fields: Dict[str, ExtractedField]
    missing_required: List[str]
    low_confidence: List[str]


def build_mapping(
    schema: FormSchema,
    matter: Matter,
    petitioner: Optional[Contact],
    beneficiary: Optional[Contact],
    intake_overrides: Optional[Dict[str, ExtractedField]] = None,
    llm_extractions: Optional[Dict[str, ExtractedField]] = None,
    confidence_threshold: Optional[float] = None,
) -> MappingResult:
    """Build the full canonical-field mapping for a single form."""
    threshold = confidence_threshold or settings.confidence_threshold
    fields: Dict[str, ExtractedField] = {}

    # ---- 1. Firm defaults ----
    for name, value in FIRM_DEFAULTS.items():
        fields[name] = ExtractedField(
            name=name, value=value, source="default:firm",
            confidence=1.0, note="from firm defaults",
        )

    # ---- 2. Clio matter + contacts ----
    if matter is not None:
        for src_name, src_dict in [
            ("case",         _clio_case_fields(matter)),
            ("relationship", _clio_relationship_fields(matter)),
            ("client",       _clio_client_fields(petitioner if schema.code == "G-28" else None)),
            ("petitioner",   _clio_petitioner_fields(petitioner) if schema.code == "I-130" else {}),
            ("beneficiary",  _clio_beneficiary_fields(beneficiary) if schema.code == "I-130" else {}),
        ]:
            for k, v in src_dict.items():
                fields[k] = ExtractedField(
                    name=k, value=v, source=f"clio:{src_name}",
                    confidence=1.0, note=f"from Clio matter {matter.display_number}",
                )

    # ---- 3. Intake JSON overrides ----
    if intake_overrides:
        for k, ef in intake_overrides.items():
            fields[k] = ef

    # ---- 4. LLM-extracted values - only fill blanks ----
    if llm_extractions:
        for k, ef in llm_extractions.items():
            if k not in fields or not fields[k].value:
                fields[k] = ef

    # ---- 5. Restrict to canonical fields that this schema defines ----
    valid_names = {f.name for f in schema.fields}
    fields = {k: v for k, v in fields.items() if k in valid_names}

    # ---- 6. Compute audit lists ----
    missing_required = [
        f.name for f in schema.required_fields()
        if f.name not in fields or not fields[f.name].value
    ]
    low_confidence = [
        name for name, ef in fields.items() if ef.is_low_confidence(threshold)
    ]

    return MappingResult(
        fields=fields,
        missing_required=missing_required,
        low_confidence=low_confidence,
    )


def to_pdf_field_dict(
    schema: FormSchema, mapping: MappingResult,
) -> Dict[str, str]:
    """Convert canonical-field mapping → {pdf_field_name: value} for the filler."""
    out: Dict[str, str] = {}
    for f in schema.fields:
        if not f.pdf_field:
            continue
        ef = mapping.fields.get(f.name)
        if ef is None:
            continue
        out[f.pdf_field] = ef.value
    return out
