"""Generate sample Clio export + client intake docs for the demo.

Run from project root:
    python scripts/generate_sample_data.py
"""
from __future__ import annotations

import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_CLIO = PROJECT_ROOT / "data" / "sample_clio_export.json"
OUT_INTAKES = PROJECT_ROOT / "data" / "sample_intakes"


CLIO_EXPORT = {
    "matters": [
        {
            "id": "mat-001",
            "display_number": "2026-IMM-001",
            "description": "I-130 Petition - García/Castro (spouse)",
            "practice_area": "Immigration - Family",
            "open_date": "2026-02-15",
            "status": "Open",
            "primary_client_id": "ct-001",
            "related_contact_ids": ["ct-002"],
            "custom_fields": {
                "form_being_filed": "I-130",
                "uscis_receipt_number": "",
                "marriage_date": "2024-06-22",
                "marriage_place": "Bogotá, Colombia",
                "relationship_type": "Spouse",
            },
        },
        {
            "id": "mat-002",
            "display_number": "2026-IMM-002",
            "description": "I-130 Petition - Nguyen/Pham (parent)",
            "practice_area": "Immigration - Family",
            "open_date": "2026-03-10",
            "status": "Open",
            "primary_client_id": "ct-003",
            "related_contact_ids": ["ct-004"],
            "custom_fields": {
                "form_being_filed": "I-130",
                "uscis_receipt_number": "",
                "relationship_type": "Parent",
            },
        },
        {
            "id": "mat-003",
            "display_number": "2026-IMM-003",
            "description": "G-28 only - Singh (continuing rep on EAD renewal)",
            "practice_area": "Immigration - Work",
            "open_date": "2026-04-01",
            "status": "Open",
            "primary_client_id": "ct-005",
            "related_contact_ids": [],
            "custom_fields": {
                "form_being_filed": "I-765",
                "uscis_receipt_number": "EAC2210012345",
            },
        },
    ],
    "contacts": [
        # ---- mat-001: García/Castro spouse case ----
        {
            "id": "ct-001",
            "type": "Person",
            "first_name": "María",
            "middle_name": "Isabel",
            "last_name": "García López",
            "date_of_birth": "1988-04-12",
            "nationality": "United States",
            "ssn": "123-45-6789",
            "email": "maria.garcia@example.com",
            "phone": "+1-305-555-0142",
            "address": {
                "street": "8421 NW 33rd Street, Apt 5B",
                "apt": "5B",
                "city": "Doral",
                "state": "FL",
                "zip": "33122",
                "country": "United States",
            },
            "custom_fields": {
                "citizenship_status": "Citizen",
                "place_of_birth_city": "Miami",
                "place_of_birth_country": "United States",
            },
        },
        {
            "id": "ct-002",
            "type": "Person",
            "first_name": "Carlos",
            "middle_name": "Andrés",
            "last_name": "Castro Ramírez",
            "date_of_birth": "1986-11-03",
            "nationality": "Colombia",
            "a_number": "123456789",
            "passport_number": "AS123456",
            "passport_expiry": "2030-07-15",
            "email": "carlos.castro@example.com",
            "phone": "+57-310-555-7821",
            "address": {
                "street": "Calle 93B # 17-25, Apto 503",
                "city": "Bogotá",
                "state": "Cundinamarca",
                "zip": "110221",
                "country": "Colombia",
            },
            "custom_fields": {
                "place_of_birth_city": "Medellín",
                "place_of_birth_country": "Colombia",
                "in_us": False,
                "consulate_city": "Bogotá",
                "consulate_country": "Colombia",
                "gender": "Male",
                "marital_status": "Married",
            },
        },
        # ---- mat-002: Nguyen/Pham parent case ----
        {
            "id": "ct-003",
            "type": "Person",
            "first_name": "Linh",
            "middle_name": "",
            "last_name": "Nguyen",
            "date_of_birth": "1992-08-30",
            "nationality": "United States",
            "ssn": "987-65-4321",
            "email": "linh.nguyen@example.com",
            "phone": "+1-714-555-0199",
            "address": {
                "street": "1402 Bolsa Avenue",
                "city": "Westminster",
                "state": "CA",
                "zip": "92683",
                "country": "United States",
            },
            "custom_fields": {
                "citizenship_status": "Citizen",
                "place_of_birth_city": "Ho Chi Minh City",
                "place_of_birth_country": "Vietnam",
            },
        },
        {
            "id": "ct-004",
            "type": "Person",
            "first_name": "Hoa",
            "middle_name": "Thi",
            "last_name": "Pham",
            "date_of_birth": "1961-03-15",
            "nationality": "Vietnam",
            "passport_number": "B7654321",
            "passport_expiry": "2028-11-30",
            "email": "",
            "phone": "+84-28-3822-1234",
            "address": {
                "street": "12 Nguyễn Huệ Boulevard",
                "city": "Ho Chi Minh City",
                "state": "",
                "zip": "70000",
                "country": "Vietnam",
            },
            "custom_fields": {
                "place_of_birth_city": "Ho Chi Minh City",
                "place_of_birth_country": "Vietnam",
                "in_us": False,
                "consulate_city": "Ho Chi Minh City",
                "consulate_country": "Vietnam",
                "gender": "Female",
                "marital_status": "Widowed",
            },
        },
        # ---- mat-003: Singh EAD renewal ----
        {
            "id": "ct-005",
            "type": "Person",
            "first_name": "Arjun",
            "middle_name": "",
            "last_name": "Singh",
            "date_of_birth": "1995-12-01",
            "nationality": "India",
            "a_number": "987654321",
            "email": "arjun.singh@example.com",
            "phone": "+1-408-555-0123",
            "address": {
                "street": "1240 Castro Street",
                "city": "Mountain View",
                "state": "CA",
                "zip": "94040",
                "country": "United States",
            },
            "custom_fields": {
                "current_status": "F-1 OPT",
                "in_us": True,
            },
        },
    ],
}


# ---- Sample intake docs (text snippets representing OCR'd passport pages, etc.) ----
INTAKES = {
    "case_garcia_passport.txt": (
        "REPÚBLICA DE COLOMBIA\n"
        "PASAPORTE / PASSPORT\n"
        "Type: P  Country code: COL  Passport No: AS123456\n"
        "Surname / Apellidos: CASTRO RAMIREZ\n"
        "Given names / Nombres: CARLOS ANDRES\n"
        "Nationality / Nacionalidad: COLOMBIANA / COLOMBIAN\n"
        "Date of birth / Fecha de nacimiento: 03 NOV 1986\n"
        "Place of birth / Lugar de nacimiento: MEDELLIN ANT\n"
        "Sex / Sexo: M\n"
        "Date of issue / Fecha de expedición: 15 JUL 2020\n"
        "Date of expiry / Fecha de vencimiento: 15 JUL 2030\n"
        "Authority / Autoridad: MINISTERIO DE RELACIONES EXTERIORES\n"
    ),
    "case_garcia_marriage_cert.txt": (
        "REPÚBLICA DE COLOMBIA - REGISTRO CIVIL DE MATRIMONIO\n"
        "Indicativo serial: 9087654321\n"
        "Conyuge 1: María Isabel García López\n"
        "  Lugar de nacimiento: Miami, United States  Fecha: 12 ABR 1988\n"
        "Conyuge 2: Carlos Andrés Castro Ramírez\n"
        "  Lugar de nacimiento: Medellín, Colombia    Fecha: 03 NOV 1986\n"
        "Fecha de matrimonio: 22 de junio de 2024\n"
        "Lugar de matrimonio: Notaría 17, Bogotá D.C., Colombia\n"
    ),
    "case_nguyen_intake.json": json.dumps({
        "client.beneficiary.gender": "Female",
        "client.beneficiary.marital_status": "Widowed",
        "case.relationship_type": "Parent",
        "notes": "Petitioner is Vietnamese-born US citizen petitioning for her mother."
    }, indent=2),
}


def main() -> None:
    OUT_CLIO.parent.mkdir(parents=True, exist_ok=True)
    OUT_CLIO.write_text(
        json.dumps(CLIO_EXPORT, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Wrote {OUT_CLIO}")

    OUT_INTAKES.mkdir(parents=True, exist_ok=True)
    for name, content in INTAKES.items():
        p = OUT_INTAKES / name
        p.write_text(content, encoding="utf-8")
        print(f"Wrote {p}")


if __name__ == "__main__":
    main()
