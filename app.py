"""Streamlit UI for the Immigration Form Filler.

Workflow:
1. Sidebar: select Clio case + USCIS form
2. Field editor tab: review every canonical field with provenance + confidence
3. PDF preview tab: download the filled PDF
"""
from __future__ import annotations

import base64
from pathlib import Path

import pandas as pd
import streamlit as st

from src.clio_client import ClioClient, Contact, Matter
from src.config import settings
from src.extractors import ExtractedField
from src.form_filler import fill_pdf, list_pdf_fields
from src.forms import get as get_form, list_codes
from src.mapper import build_mapping, to_pdf_field_dict


PROJECT_ROOT = Path(__file__).parent
TEMPLATES_DIR = PROJECT_ROOT / "data" / "form_templates"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


# =============================================================================
# Page setup
# =============================================================================
st.set_page_config(
    page_title=settings.app_title,
    page_icon="🛂",
    layout="wide",
    initial_sidebar_state="expanded",
)


def init_state():
    if "clio" not in st.session_state:
        st.session_state.clio = ClioClient()
    if "selected_matter_id" not in st.session_state:
        st.session_state.selected_matter_id = None
    if "selected_form_code" not in st.session_state:
        st.session_state.selected_form_code = "G-28"
    if "field_values" not in st.session_state:
        st.session_state.field_values = {}     # {canonical_name: str}
    if "field_meta" not in st.session_state:
        st.session_state.field_meta = {}       # {canonical_name: ExtractedField}
    if "last_pdf_path" not in st.session_state:
        st.session_state.last_pdf_path = None


init_state()


# =============================================================================
# Helpers
# =============================================================================
def matter_display(m: Matter) -> str:
    return f"{m.display_number} - {m.description}"


def load_case_into_state():
    """Refresh field values from the current matter + form selection."""
    matter_id = st.session_state.selected_matter_id
    form_code = st.session_state.selected_form_code
    if not matter_id or not form_code:
        return
    clio = st.session_state.clio
    matter = clio.get_matter(matter_id)
    if matter is None:
        return
    petitioner = clio.get_contact(matter.primary_client_id)
    beneficiary = None
    if matter.related_contact_ids:
        beneficiary = clio.get_contact(matter.related_contact_ids[0])
    schema = get_form(form_code)

    mapping = build_mapping(schema, matter, petitioner=petitioner, beneficiary=beneficiary)
    st.session_state.field_values = {n: ef.value for n, ef in mapping.fields.items()}
    st.session_state.field_meta = dict(mapping.fields)
    st.session_state.last_pdf_path = None


def render_pdf_embed(pdf_path: Path, height: int = 700) -> None:
    """Embed the PDF in the page using base64 + <iframe>."""
    data = pdf_path.read_bytes()
    b64 = base64.b64encode(data).decode("utf-8")
    st.markdown(
        f'<iframe src="data:application/pdf;base64,{b64}" '
        f'width="100%" height="{height}px" style="border:1px solid #ccc;"></iframe>',
        unsafe_allow_html=True,
    )


# =============================================================================
# Sidebar
# =============================================================================
with st.sidebar:
    st.title("🛂 " + settings.app_title)
    st.caption(f"{settings.firm_name} · {settings.clio_mode} mode")

    st.divider()
    st.subheader("1. Select Clio matter")
    matters = st.session_state.clio.list_matters()
    matter_options = ["—"] + [m.id for m in matters]

    def _on_matter_change():
        load_case_into_state()

    selected = st.selectbox(
        "Matter",
        options=matter_options,
        format_func=lambda x: "—" if x == "—" else matter_display(
            next(m for m in matters if m.id == x)
        ),
        key="selected_matter_id",
        on_change=_on_matter_change,
    )

    st.subheader("2. Select form")
    st.selectbox(
        "Form",
        options=list_codes(),
        key="selected_form_code",
        on_change=_on_matter_change,
    )

    st.divider()
    if st.button("🔄 Refresh from Clio", use_container_width=True):
        load_case_into_state()
        st.success("Refreshed.")

    st.divider()
    st.caption(f"Confidence threshold: {settings.confidence_threshold:.2f}")
    st.caption(f"LLM: {settings.llm_provider} - {settings.ollama_model}")
    st.caption("💡 For real Clio: set CLIO_MODE=api + OAuth token in .env")


# =============================================================================
# Main: empty state
# =============================================================================
if not st.session_state.selected_matter_id or st.session_state.selected_matter_id == "—":
    st.title(settings.app_title)
    st.info("👈 Select a Clio matter from the sidebar to get started.")
    st.markdown("### Demo cases included")
    for m in matters:
        st.markdown(f"- **{m.display_number}** — {m.description}")
    st.stop()


# =============================================================================
# Main UI
# =============================================================================
matter = st.session_state.clio.get_matter(st.session_state.selected_matter_id)
schema = get_form(st.session_state.selected_form_code)

st.title(f"📄 Form {schema.code}")
st.caption(schema.title)
st.markdown(f"**Matter:** {matter.display_number} — {matter.description}")

# Summary metrics
total = len(schema.fields)
filled = sum(1 for f in schema.fields if st.session_state.field_values.get(f.name))
missing_required = [
    f for f in schema.required_fields()
    if not st.session_state.field_values.get(f.name)
]
low_conf = [
    name for name, ef in st.session_state.field_meta.items()
    if ef.is_low_confidence(settings.confidence_threshold)
]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Fields populated", f"{filled}/{total}")
c2.metric("Required missing", len(missing_required),
          delta=None, delta_color="inverse")
c3.metric("Low confidence", len(low_conf))
c4.metric("Estimated time saved", f"~{filled * 30 // 60}m")


# =============================================================================
# Tabs
# =============================================================================
tab_editor, tab_preview = st.tabs(["✏️ Field editor", "📑 PDF preview"])


# ----------------------------- FIELD EDITOR -----------------------------
def _source_badge(source: str) -> str:
    if source.startswith("clio"):
        return "🟢 Clio"
    if source.startswith("default"):
        return "🔵 Default"
    if source.startswith("intake"):
        return "🟡 Intake JSON"
    if source.startswith("llm"):
        return "🟣 LLM"
    return source


with tab_editor:
    st.markdown("Edit values inline. Fields with low confidence are highlighted.")
    for section in schema.sections:
        section_fields = schema.fields_by_section(section)
        if not section_fields:
            continue
        with st.expander(f"**{section}**  ({len(section_fields)} fields)", expanded=True):
            for f in section_fields:
                current_value = st.session_state.field_values.get(f.name, "")
                meta = st.session_state.field_meta.get(f.name)

                col_label, col_value, col_meta = st.columns([2, 3, 2])
                with col_label:
                    label = f.label
                    if f.required:
                        label += " *"
                    st.markdown(f"**{label}**")
                    if f.help:
                        st.caption(f.help)

                with col_value:
                    key = f"input-{f.name}"
                    if f.type.value == "checkbox":
                        new_val = st.checkbox(
                            f.label,
                            value=str(current_value).lower() in ("true", "yes", "1"),
                            key=key, label_visibility="collapsed",
                        )
                        st.session_state.field_values[f.name] = str(bool(new_val))
                    elif f.type.value == "long_text":
                        new_val = st.text_area(
                            f.label, value=current_value, key=key,
                            label_visibility="collapsed",
                        )
                        st.session_state.field_values[f.name] = new_val
                    else:
                        new_val = st.text_input(
                            f.label, value=current_value, key=key,
                            label_visibility="collapsed",
                            placeholder=f"({f.type.value})",
                        )
                        st.session_state.field_values[f.name] = new_val

                with col_meta:
                    if meta is None:
                        st.caption("⚪ not populated")
                    else:
                        badge = _source_badge(meta.source)
                        conf = meta.confidence
                        conf_color = "🟢" if conf >= 0.85 else ("🟡" if conf >= 0.6 else "🔴")
                        st.caption(f"{badge} · {conf_color} {conf:.2f}")
                        if meta.note:
                            st.caption(f"_{meta.note[:60]}_")
                # Empty-required warning
                if f.required and not st.session_state.field_values.get(f.name):
                    st.warning(f"⚠️ Required field is empty", icon="⚠️")

            st.markdown("---")


# ----------------------------- PDF PREVIEW ------------------------------
with tab_preview:
    st.markdown("Generate the filled PDF and download it for review.")

    col_btn, col_status = st.columns([1, 2])
    with col_btn:
        if st.button("🛠️ Generate filled PDF", type="primary", use_container_width=True):
            # Build {pdf_field: value} dict from current edits
            pdf_values = {}
            for f in schema.fields:
                if not f.pdf_field:
                    continue
                v = st.session_state.field_values.get(f.name, "")
                if v in ("", None):
                    continue
                # Skip booleans for the synthetic template's checkboxes — they cause pypdf noise
                if f.type.value == "checkbox":
                    continue
                pdf_values[f.pdf_field] = str(v)

            template = TEMPLATES_DIR / f"{schema.code.lower().replace('-', '')}_template.pdf"
            out_name = f"{schema.code.lower().replace('-', '')}_{matter.id}_filled.pdf"
            output = OUTPUT_DIR / out_name
            try:
                fill_pdf(template, output, pdf_values)
                st.session_state.last_pdf_path = output
                st.success(f"Generated {output.name}")
            except Exception as exc:
                st.error(f"Failed: {exc}")

    with col_status:
        if missing_required:
            st.warning(
                f"⚠️ {len(missing_required)} required field(s) are still empty: "
                + ", ".join(f.label for f in missing_required[:3])
                + (f" + {len(missing_required) - 3} more" if len(missing_required) > 3 else "")
            )
        else:
            st.success("✅ All required fields are populated.")

    st.divider()
    if st.session_state.last_pdf_path and st.session_state.last_pdf_path.exists():
        st.download_button(
            label=f"⬇️ Download {st.session_state.last_pdf_path.name}",
            data=st.session_state.last_pdf_path.read_bytes(),
            file_name=st.session_state.last_pdf_path.name,
            mime="application/pdf",
            use_container_width=True,
        )
        st.markdown("**Preview:**")
        render_pdf_embed(st.session_state.last_pdf_path)
    else:
        st.info("Click **🛠️ Generate filled PDF** to produce and preview the form.")
