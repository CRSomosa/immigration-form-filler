"""Generate synthetic USCIS-like PDF templates with AcroForm fields.

The real USCIS PDFs cannot be downloaded inside the sandbox, but the form
filling logic in `form_filler.py` is identical for synthetic vs real forms
— it fills any AcroForm field by name. To use the real USCIS PDFs:

1. Download the official PDF from uscis.gov (e.g., g-28.pdf, i-130.pdf)
2. Inspect its fields:
       python -c "from pypdf import PdfReader; r = PdfReader('g-28.pdf'); print(r.get_form_text_fields())"
3. Update the `pdf_field` values in src/forms/g28.py / i130.py to match
4. Drop the PDF into data/form_templates/ as g28_template.pdf / i130_template.pdf

For the demo, we generate templates with the same field NAMES (so the
pipeline produces real, openable filled PDFs out of the box).
"""
from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib import colors

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.forms import get, list_codes  # noqa: E402

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "form_templates"

# Page layout
MARGIN_LEFT = 60
MARGIN_TOP = 760
LINE_HEIGHT = 22
FIELD_WIDTH = 280
FIELD_HEIGHT = 16


def render_form(code: str) -> Path:
    schema = get(code)
    out = OUTPUT_DIR / f"{code.lower().replace('-', '')}_template.pdf"
    c = Canvas(str(out), pagesize=LETTER)
    width, height = LETTER

    # Header
    c.setFont("Helvetica-Bold", 14)
    c.drawString(MARGIN_LEFT, height - 40, f"USCIS Form {schema.code}")
    c.setFont("Helvetica", 11)
    c.drawString(MARGIN_LEFT, height - 58, schema.title)
    c.setFont("Helvetica-Oblique", 8)
    c.drawString(MARGIN_LEFT, height - 72, "[Synthetic template for demo - replace with official USCIS PDF in production]")

    y = MARGIN_TOP
    current_section = None
    page = 1
    label_font = ("Helvetica", 9)
    section_font = ("Helvetica-Bold", 11)

    for field in schema.fields:
        # Section header
        if field.section != current_section:
            y -= 12
            if y < 90:
                _new_page(c, schema.code, page); page += 1; y = MARGIN_TOP
            c.setFont(*section_font)
            c.drawString(MARGIN_LEFT, y, f"— {field.section} —")
            y -= LINE_HEIGHT
            current_section = field.section

        # Label
        if y < 90:
            _new_page(c, schema.code, page); page += 1; y = MARGIN_TOP
        c.setFont(*label_font)
        label = field.label + (" *" if field.required else "")
        c.drawString(MARGIN_LEFT, y, label)

        # Field
        form = c.acroForm
        x_field = MARGIN_LEFT + 200
        if field.type.value == "checkbox":
            form.checkbox(
                name=field.pdf_field or field.name,
                tooltip=field.label,
                x=x_field, y=y - 2,
                buttonStyle="check", borderColor=colors.black,
                fillColor=colors.white, textColor=colors.black, forceBorder=True,
            )
        elif field.type.value == "long_text":
            form.textfield(
                name=field.pdf_field or field.name,
                tooltip=field.label,
                x=x_field, y=y - 25, width=FIELD_WIDTH, height=FIELD_HEIGHT * 2,
                borderColor=colors.black, fillColor=colors.white, textColor=colors.black,
                forceBorder=True, fontSize=9, maxlen=field.max_length or 500,
            )
            y -= FIELD_HEIGHT
        else:
            form.textfield(
                name=field.pdf_field or field.name,
                tooltip=field.label,
                x=x_field, y=y - 2, width=FIELD_WIDTH, height=FIELD_HEIGHT,
                borderColor=colors.black, fillColor=colors.white, textColor=colors.black,
                forceBorder=True, fontSize=9, maxlen=field.max_length or 200,
            )
        y -= LINE_HEIGHT

    c.save()
    return out


def _new_page(c, code: str, page: int) -> None:
    c.showPage()
    width, height = LETTER
    c.setFont("Helvetica-Bold", 14)
    c.drawString(MARGIN_LEFT, height - 40, f"USCIS Form {code} (continued)")
    c.setFont("Helvetica", 8)
    c.drawRightString(width - MARGIN_LEFT, height - 40, f"Page {page + 1}")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for code in list_codes():
        path = render_form(code)
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
