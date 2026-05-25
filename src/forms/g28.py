"""USCIS Form G-28 - Notice of Entry of Appearance as Attorney.

Filed by an attorney to inform USCIS that they represent a client. Required
on virtually every USCIS submission, which makes it the perfect starter
form to demo end-to-end automation.
"""
from __future__ import annotations

from .base import FieldType, FormField, FormSchema


G28 = FormSchema(
    code="G-28",
    title="Notice of Entry of Appearance as Attorney or Accredited Representative",
    description=(
        "Filed by an attorney to notify USCIS that they represent a client "
        "in a benefit request. Must be filed with every petition."
    ),
    sections=["Attorney", "Client", "Case"],
    fields=[
        # ---- Attorney section ----
        FormField("attorney.full_name", "Attorney full name", FieldType.TEXT,
                  required=True, pdf_field="atty_name", section="Attorney"),
        FormField("attorney.bar_number", "State bar number", FieldType.TEXT,
                  required=True, pdf_field="atty_bar", section="Attorney"),
        FormField("attorney.bar_state", "State of bar admission", FieldType.STATE,
                  required=True, pdf_field="atty_bar_state", section="Attorney"),
        FormField("attorney.firm_name", "Law firm name", FieldType.TEXT,
                  required=True, pdf_field="atty_firm", section="Attorney"),
        FormField("attorney.address_street", "Firm street address", FieldType.TEXT,
                  required=True, pdf_field="atty_addr_street", section="Attorney"),
        FormField("attorney.address_city", "City", FieldType.TEXT,
                  required=True, pdf_field="atty_city", section="Attorney"),
        FormField("attorney.address_state", "State", FieldType.STATE,
                  required=True, pdf_field="atty_state", section="Attorney"),
        FormField("attorney.address_zip", "ZIP code", FieldType.ZIP,
                  required=True, pdf_field="atty_zip", section="Attorney"),
        FormField("attorney.phone", "Phone", FieldType.PHONE,
                  required=True, pdf_field="atty_phone", section="Attorney"),
        FormField("attorney.email", "Email", FieldType.EMAIL,
                  required=True, pdf_field="atty_email", section="Attorney"),
        # ---- Client section ----
        FormField("client.family_name", "Client family name", FieldType.TEXT,
                  required=True, pdf_field="client_family_name", section="Client"),
        FormField("client.given_name", "Client given name", FieldType.TEXT,
                  required=True, pdf_field="client_given_name", section="Client"),
        FormField("client.middle_name", "Client middle name", FieldType.TEXT,
                  pdf_field="client_middle_name", section="Client"),
        FormField("client.a_number", "Alien Registration Number (A#)", FieldType.A_NUMBER,
                  pdf_field="client_a_number", section="Client",
                  help="9-digit USCIS A-number, if applicable"),
        # ---- Case section ----
        FormField("case.uscis_receipt_number", "USCIS receipt number", FieldType.USCIS_NUMBER,
                  pdf_field="case_receipt", section="Case",
                  help="If continuing representation in an existing case"),
        FormField("case.form_being_filed", "Form being filed (e.g. I-130)", FieldType.TEXT,
                  required=True, pdf_field="case_form_filed", section="Case"),
    ],
)
