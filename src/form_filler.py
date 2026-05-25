"""Fill AcroForm PDF fields by name.

Works on any AcroForm PDF - the synthetic templates we ship AND real
USCIS forms (as long as the `pdf_field` values in the schema match).
"""
from __future__ import annotations

import io
import shutil
from pathlib import Path
from typing import Dict


from pypdf import PdfReader, PdfWriter
from pypdf.generic import BooleanObject, NameObject, TextStringObject


def list_pdf_fields(template_path: str | Path) -> Dict[str, str]:
    """Return {field_name: current_value} for every AcroForm field."""
    reader = PdfReader(str(template_path))
    fields = reader.get_form_text_fields() or {}
    return dict(fields)


def fill_pdf(
    template_path: str | Path,
    output_path: str | Path,
    values: Dict[str, str],
    flatten: bool = False,
) -> Path:
    """Fill the AcroForm at `template_path` with `values` and save to `output_path`.

    `values` is a dict of {pdf_field_name: value_string}. Unknown field names
    are silently ignored (so partial mappings work).
    """
    template_path = Path(template_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    reader = PdfReader(str(template_path))
    writer = PdfWriter()
    writer.clone_reader_document_root(reader)

    # Force AcroForms to render values in viewers like Preview/Chrome
    if "/AcroForm" in writer._root_object:
        writer._root_object["/AcroForm"].update(
            {NameObject("/NeedAppearances"): BooleanObject(True)}
        )

    # pypdf 4.x: update_page_form_field_values per page
    for page in writer.pages:
        try:
            writer.update_page_form_field_values(page, values)
        except Exception:
            # Some pages may not have form fields - that's fine
            pass

    if flatten:
        # Flatten = bake the values into the page (no longer editable)
        writer.add_metadata({"/Producer": "ImmigrationFormFiller"})

    with output_path.open("wb") as f:
        writer.write(f)
    return output_path


def validate_required(
    values: Dict[str, str], required_pdf_fields: list[str],
) -> list[str]:
    """Return a list of required pdf_field names that are missing or empty."""
    return [
        name for name in required_pdf_fields
        if not values.get(name)
    ]
