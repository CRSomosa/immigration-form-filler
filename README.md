# 🛂 Immigration Form Filler

Semi-automated **USCIS form filling** for immigration law firms. Pulls case data from **Clio Manage**, layers in client intake docs + LLM extraction, and produces filled, paralegal-ready PDFs of forms like **G-28** and **I-130** — with full provenance and per-field confidence so the paralegal can audit every value before filing.

> Built for the immigration-law niche: a paralegal at a busy firm fills 5–15 USCIS forms per case, copying data from intake forms, passports, marriage certificates, and Clio matters by hand. This tool reduces that to a 5-minute review-and-export per form.

---

## ✨ What it does

1. **Pulls case data from Clio Manage** (mock mode included; real OAuth2 wiring is a one-file change)
2. **Layers in intake JSON** for client-specific fields not in Clio
3. **(Optional)** Runs an **LLM extractor** over free-form text documents (OCR'd passports, marriage certificates, employment letters) to fill remaining gaps
4. **Maps every value to canonical fields** with provenance + confidence
5. **Generates an AcroForm PDF** filled with all populated fields
6. **Renders an editable UI** where the paralegal can review, override, and approve every field before exporting the final PDF

---

## 💰 Why this matters (ROI)

| Manual today | With this tool |
| --- | --- |
| Paralegal copy-pastes ~50 fields per form from 3-5 sources | Pre-populated, paralegal reviews only the low-confidence ones |
| 30–45 min per form | 5 min review + export |
| Typos and stale data from outdated client docs | Provenance shows source + confidence for every field |
| Inconsistent across staff | Same firm defaults applied automatically |

At 200 cases/month × 30 min saved × $50/hr → **$5,000/month** in recovered paralegal time per firm.

---

## 🚀 Quick start

### Docker (recommended)

```bash
docker compose up -d --build
docker compose exec ollama ollama pull llama3.2     # optional, only if you use LLM extraction
open http://localhost:8504     # port 8504 (8501/8502/8503 are P1/P2/P3)
```

### Local Python

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_sample_data.py
python scripts/generate_form_templates.py
streamlit run app.py
```

The app boots with **3 sample Clio matters** already loaded so you can run the full demo without setting up anything.

---

## 🎮 Demo flow

1. Sidebar → **Matter** → pick `2026-IMM-001 — I-130 García/Castro (spouse)`
2. Sidebar → **Form** → `I-130`
3. The **Field editor** tab populates instantly — 38 of 45 fields pre-filled from Clio
4. Each field shows: value · source badge (🟢 Clio / 🔵 Default / 🟡 Intake / 🟣 LLM) · confidence score
5. Edit any low-confidence field inline
6. Switch to **PDF preview** tab → **🛠️ Generate filled PDF** → preview + download

Try also `2026-IMM-003 — G-28 only (Singh EAD renewal)` with the **G-28** form: a single-click 15/15 pre-fill.

---

## 📋 Forms supported

| Form | Title | Fields | Required |
| --- | --- | --- | --- |
| **G-28** | Notice of Entry of Appearance as Attorney | 16 | 13 |
| **I-130** | Petition for Alien Relative | 45 | 19 |

Adding a new form (I-765 EAD, I-485 Adjustment of Status, I-589 Asylum, G-639 FOIA, etc.) is **~50 lines** in `src/forms/<form>.py` — declare the canonical fields, register it, done. The mapper, extractors, UI, and form filler don't need any changes.

### Using real USCIS PDFs (production)

The included `data/form_templates/*.pdf` are synthetic templates with the same AcroForm field names as our schemas. To use the real USCIS PDFs:

1. Download from uscis.gov (e.g., `g-28.pdf`, `i-130.pdf`)
2. Inspect the AcroForm fields:
   ```bash
   python -c "from pypdf import PdfReader; r = PdfReader('g-28.pdf'); print(list(r.get_form_text_fields().keys()))"
   ```
3. Update the `pdf_field=...` values in `src/forms/g28.py` / `i130.py` to match
4. Save the real PDF over the synthetic template path

The pipeline is identical for synthetic vs real — only the `pdf_field` mapping changes.

---

## 🏗️ Architecture

```
┌────────────────┐    ┌─────────────────────┐    ┌────────────────┐
│  Clio Manage   │    │  Client intake docs │    │  Firm defaults │
│ (mock or OAuth)│    │  (JSON + text/OCR)  │    │  (attorney info)│
└────────┬───────┘    └──────────┬──────────┘    └────────┬───────┘
         │                       │                        │
         ▼                       ▼                        ▼
   ┌────────────────────────────────────────────────────────┐
   │  Mapper                                                │
   │  - Clio → canonical fields (high confidence)           │
   │  - Intake JSON overrides                               │
   │  - LLM extraction fills blanks only                    │
   │  - Firm defaults (attorney info)                       │
   └──────────────────────────┬─────────────────────────────┘
                              ▼
         ┌────────────────────────────────────────┐
         │  Canonical field dict                  │
         │  {name: ExtractedField(value, source,  │
         │                        confidence)}    │
         └────────┬───────────────────────────┬───┘
                  ▼                           ▼
       ┌─────────────────────┐      ┌─────────────────────────┐
       │ Streamlit Editor    │      │ pypdf form_filler       │
       │  - inline edit      │      │  - fills AcroForm fields│
       │  - confidence color │──────▶│  - flatten optional     │
       │  - missing warnings │      │  - works on real USCIS  │
       └─────────────────────┘      │    PDFs                 │
                                    └────────────┬────────────┘
                                                 ▼
                                       ┌─────────────────┐
                                       │  Filled PDF     │
                                       │  ready to file  │
                                       └─────────────────┘
```

### Provenance + confidence

Every field tracks **where it came from** and **how confident** we are:

| Source | Confidence | Color |
| --- | --- | --- |
| `clio:*` | 1.0 | 🟢 Green |
| `default:firm` | 1.0 | 🔵 Blue |
| `intake_json:*` | 1.0 | 🟡 Yellow |
| `llm:<doc>` | 0.0–1.0 (LLM-rated) | 🟣 Purple |

Fields below `CONFIDENCE_THRESHOLD` (default 0.75) get highlighted in red, sending the paralegal's eyes straight to what needs checking.

---

## 📁 Project structure

```
immigration-form-filler/
├── app.py                              # Streamlit UI (field editor + PDF preview)
├── src/
│   ├── config.py                       # settings (pydantic)
│   ├── clio_client.py                  # mock + real OAuth scaffold
│   ├── llm.py                          # Ollama / OpenAI adapter
│   ├── mapper.py                       # Clio + extractors → canonical
│   ├── form_filler.py                  # pypdf AcroForm filling
│   ├── forms/
│   │   ├── base.py                     # FormSchema, FormField, FieldType
│   │   ├── g28.py                      # G-28 canonical schema (16 fields)
│   │   ├── i130.py                     # I-130 canonical schema (45 fields)
│   │   └── registry.py
│   └── extractors/
│       ├── base.py                     # ExtractedField (value + source + confidence)
│       ├── intake_json.py              # structured JSON intake
│       └── llm_field_extractor.py      # LLM-based extraction from text
├── data/
│   ├── sample_clio_export.json         # mock Clio data (3 immigration cases)
│   ├── sample_intakes/                 # passport + marriage cert text samples
│   ├── form_templates/                 # synthetic G-28 + I-130 PDFs (AcroForm)
│   └── output/                         # generated filled PDFs land here
├── scripts/
│   ├── generate_sample_data.py
│   └── generate_form_templates.py
├── tests/                              # 31 tests
├── Dockerfile · docker-compose.yml
├── requirements.txt · .env.example
└── README.md
```

---

## ⚙️ Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama` | `ollama` or `openai` |
| `OLLAMA_MODEL` | `llama3.2` | LLM for free-text extraction (optional) |
| `CLIO_MODE` | `mock` | `mock` uses JSON; `api` uses real OAuth |
| `CLIO_ACCESS_TOKEN` | *(empty)* | Required if `CLIO_MODE=api` |
| `CONFIDENCE_THRESHOLD` | `0.75` | Below this → highlighted in red for review |
| `FIRM_NAME` | `Ramos Immigration Law PLLC` | Pre-filled into G-28 attorney section |

The `FIRM_DEFAULTS` dict in `src/mapper.py` holds attorney name, bar number, firm address, etc. — change once, applies to every form for every case.

---

## 🧪 Tests

```bash
pytest -v
# 31 tests covering forms registry, Clio client, mapper, extractors, form filler
```

All LLM calls are stubbed. The suite runs in ~250 ms.

---

## 💼 Real-world use cases

- **Mid-size immigration firms** (5–25 attorneys) using Clio Manage and filing high volumes of family-based, employment-based, and asylum petitions
- **Solo practitioners** automating their G-28 + I-130 + I-485 stack
- **Paralegal teams** at large firms standardising data flow from intake → forms
- **Legal tech consultants** building custom intake-to-filing pipelines for clients

### Why a firm would buy this

- Reduces ~30-45 min/form to ~5 min/form (review + export)
- Eliminates the "wait, which version of the passport is current?" problem (provenance)
- Centralises firm attorney info — no more wrong bar numbers on rushed filings
- Audit trail per field for malpractice insurance
- Plugs into the case-management system the firm already uses (Clio)

---

## 🛠️ Tech stack

| Layer | Choice |
| --- | --- |
| UI | Streamlit |
| Case management | Clio API v4 (mock + OAuth-ready) |
| PDF generation | reportlab (synthetic templates) |
| PDF filling | pypdf (AcroForm fields) |
| LLM | Ollama (default) / OpenAI (free-text extraction only) |
| Config | pydantic-settings |
| Tests | pytest |

---

## 🗺️ Roadmap

- [ ] **OAuth2 to real Clio** (Authorization Code flow + token refresh)
- [ ] **More USCIS forms**: I-485 (AOS), I-765 (EAD), I-589 (asylum), G-639 (FOIA)
- [ ] **Vision-based extraction**: parse photos of passports/IDs with Llama 3.2 Vision
- [ ] **Bulk mode**: generate forms for multiple matters at once
- [ ] **Audit log**: every paralegal override is recorded for compliance
- [ ] **Form change detection**: when USCIS publishes a new revision, diff fields
- [ ] **EOIR forms** (immigration court): EOIR-28, EOIR-33, EOIR-42B

---

## ⚠️ Disclaimer

This tool **does not provide legal advice** and is **not a substitute for an immigration attorney**. It is a productivity tool for licensed attorneys and supervised paralegals. Every generated form must be reviewed by qualified counsel before filing.

---

## 📜 License

MIT — use it, fork it, ship it.

---

## 👤 Author

Built by **Carlos Ramos** as part of an AI-for-legal portfolio.

- **Project 1** — Document Q&A Chatbot (PDFs / DOCX)
- **Project 2** — Business Knowledge Base (multilingual FAQ + confidence + escalation)
- **Project 3** — Legal & Financial Document Analyzer (contracts + jurisdiction packs)
- **Project 4** — Immigration Form Filler ← *you are here*
