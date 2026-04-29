"""
BioPharma Intelligence Platform
Institutional-grade competitive intelligence for biotech BD & strategy teams.
Architecture: shared-state, 4-tab structure powered by Claude.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import json
import os
import html as _html
import requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ══════════════════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="BioPharma Intelligence Platform",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ══════════════════════════════════════════════════════════════════════════════
# GLOBAL CSS — premium enterprise aesthetic
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
    /* Hide Streamlit chrome */
    #MainMenu, footer, header { visibility: hidden; }

    /* Base typography */
    html, body, [class*="css"] {
        font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
    }

    /* Main container */
    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 2rem !important;
        max-width: 1280px;
    }

    /* Tab bar */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background: #f1f5f9;
        border-radius: 10px;
        padding: 4px;
        margin-bottom: 1.2rem;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 7px;
        font-weight: 600;
        font-size: 0.83rem;
        color: #64748b;
        padding: 0.45rem 1.1rem;
        letter-spacing: 0.01em;
    }
    .stTabs [aria-selected="true"] {
        background: white !important;
        color: #0f172a !important;
        box-shadow: 0 1px 4px rgba(0,0,0,0.08);
    }

    /* Dividers */
    hr { border-color: #e2e8f0 !important; margin: 1.2rem 0 !important; }

    /* Dataframe */
    .stDataFrame { border-radius: 8px; overflow: hidden; }

    /* Buttons */
    .stButton > button[kind="primary"] {
        background: #1e40af;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        letter-spacing: 0.02em;
        padding: 0.55rem 1.5rem;
    }
    .stButton > button[kind="primary"]:hover { background: #1d4ed8; }

    /* Input fields */
    .stTextInput > div > div > input,
    .stSelectbox > div > div {
        border-radius: 7px !important;
        border-color: #e2e8f0 !important;
        font-size: 0.88rem !important;
    }

    /* Expanders */
    details { border: 1px solid #e2e8f0 !important; border-radius: 8px !important; }

    /* ── Mode toggle — segmented control styling ── */
    div[data-testid="stRadio"] > div {
        display: flex;
        flex-direction: row;
        gap: 0;
        background: #f1f5f9;
        border-radius: 10px;
        padding: 4px;
        width: fit-content;
    }
    div[data-testid="stRadio"] label {
        border-radius: 7px;
        padding: 0.4rem 1.25rem;
        font-size: 0.83rem;
        font-weight: 600;
        color: #64748b;
        cursor: pointer;
        margin: 0 !important;
        transition: all 0.15s ease;
    }
    div[data-testid="stRadio"] label:has(input:checked) {
        background: white;
        color: #0f172a;
        box-shadow: 0 1px 4px rgba(0,0,0,0.09);
    }
    div[data-testid="stRadio"] input[type="radio"] {
        display: none;
    }
    /* Hide the radio label wrapper border */
    div[data-testid="stRadio"] > label { display: none; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE INITIALIZATION
# ══════════════════════════════════════════════════════════════════════════════
for key, default in {
    "analysis_generated": False,
    "analysis_data": {},
    "analysis_inputs": {},
    "analysis_objective": "",
    "analysis_mode": "Structured Analysis",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR — API keys only
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    st.markdown("---")
    anthropic_api_key = st.text_input(
        "Anthropic API Key",
        value=os.getenv("ANTHROPIC_API_KEY", ""),
        type="password",
        placeholder="sk-ant-...",
        help="Get a key at console.anthropic.com"
    )
    st.markdown("---")
    st.caption("BioPharma Intelligence Platform")
    st.caption("Built for HBS · Data Science & AI")
    if st.session_state.analysis_generated:
        inp = st.session_state.analysis_inputs
        st.markdown("---")
        st.markdown("**Active Analysis**")
        st.markdown(f"🏷️ {inp.get('indication','')}")
        st.markdown(f"🎯 {inp.get('drug_target','')}")
        if inp.get("modality"):
            st.markdown(f"💊 {inp.get('modality','')}")
        if inp.get("stage"):
            st.markdown(f"📍 {inp.get('stage','')}")

# ══════════════════════════════════════════════════════════════════════════════
# UTILITY COMPONENTS
# ══════════════════════════════════════════════════════════════════════════════
def level_color(level: str) -> str:
    return {"High": "#16a34a", "Medium": "#b45309", "Low": "#dc2626"}.get(level, "#64748b")

def level_bg(level: str) -> str:
    return {"High": "#f0fdf4", "Medium": "#fffbeb", "Low": "#fff1f2"}.get(level, "#f8fafc")

def badge_html(label: str, text: str = None) -> str:
    bg  = level_color(label)
    txt = text or label
    return (f'<span style="background:{bg};color:#fff;padding:2px 10px;'
            f'border-radius:20px;font-size:0.7rem;font-weight:700;'
            f'letter-spacing:0.04em;white-space:nowrap;">{txt}</span>')

def section_title(icon: str, title: str, caption: str = "") -> None:
    """Uses flat <p> tags only — no nested divs that confuse Streamlit's markdown parser."""
    st.markdown(
        f'<p style="font-size:1.05rem;font-weight:700;color:#0f172a;margin:0 0 0.15rem 0;">'
        f'{icon}&nbsp;&nbsp;{title}</p>',
        unsafe_allow_html=True
    )
    if caption:
        st.markdown(
            f'<p style="font-size:0.78rem;color:#64748b;margin:0 0 0.75rem 0;">{caption}</p>',
            unsafe_allow_html=True
        )
    else:
        st.markdown('<p style="margin:0 0 0.75rem 0;"></p>', unsafe_allow_html=True)


def insight_card(icon: str, title: str, body: str, bg: str, border: str) -> None:
    """Flat single-level card — uses <p> tags inside, never nested <div> elements."""
    safe_body  = sanitize_text(body)
    safe_title = sanitize_text(title)
    body_html  = safe_body if safe_body else \
        '<span style="color:#94a3b8;font-style:italic;">No content available</span>'
    st.markdown(
        f'<div style="background:{bg};border:1px solid {border}33;'
        f'border-top:3px solid {border};border-radius:10px;'
        f'padding:1rem 1.1rem;margin-bottom:0.75rem;min-height:90px;">'
        f'<p style="font-weight:700;font-size:0.8rem;color:{border};margin:0 0 0.4rem 0;">'
        f'{icon} {safe_title}</p>'
        f'<p style="font-size:0.8rem;color:#374151;line-height:1.6;margin:0;">'
        f'{body_html}</p>'
        f'</div>',
        unsafe_allow_html=True
    )

def sanitize_text(value) -> str:
    """
    Escape HTML special characters in any Claude-generated text value
    before it is interpolated into an HTML template.
    Prevents stray tags like </div> from breaking layout or becoming visible.
    Returns empty string for None / non-string inputs.
    """
    if value is None:
        return ""
    return _html.escape(str(value).strip())


def validate_bd_link(url: str) -> tuple:
    """
    Returns (display_url, is_valid).
    Rules:
    - Must start with https://
    - Individual LinkedIn profile guesses (linkedin.com/in/...) are always rejected
      because Claude cannot verify person-level profile slugs
    - Company-level pages (linkedin.com/company/..., company.com/...) are accepted
    """
    if not url or not isinstance(url, str):
        return "", False
    url = url.strip()
    if url.lower() in ("not available", "n/a", "none", ""):
        return "", False
    if not url.startswith("https://"):
        return "", False
    # Block individual LinkedIn guesses — too likely to be fabricated
    if "linkedin.com/in/" in url.lower():
        return "", False
    return url, True


def locked_tab_message() -> None:
    st.markdown(
        '<div style="text-align:center;padding:4rem 2rem;color:#94a3b8;">'
        '<p style="font-size:2.5rem;margin:0 0 0.75rem 0;">🔒</p>'
        '<p style="font-size:1.1rem;font-weight:600;color:#64748b;margin:0 0 0.4rem 0;">'
        'No Analysis Generated Yet</p>'
        '<p style="font-size:0.85rem;margin:0;">Go to <strong>Analysis Setup</strong> and click '
        '<strong>Generate Analysis</strong> to unlock all tabs.</p>'
        '</div>',
        unsafe_allow_html=True
    )

def active_analysis_banner() -> None:
    if not st.session_state.analysis_generated:
        return
    inp    = st.session_state.analysis_inputs
    snap   = st.session_state.analysis_data.get("snapshot", {})
    mode   = st.session_state.get("analysis_mode", "Structured Analysis")
    fa     = snap.get("field_attractiveness", "")
    pa     = snap.get("partnering_attractiveness", "")

    # Build label: prefer snapshot fields (Claude always fills these) over raw inputs
    indication_label  = snap.get("indication")  or inp.get("indication", "")
    moa_label         = snap.get("target_moa")  or inp.get("drug_target", "")
    modality_label    = snap.get("modality")     or inp.get("modality", "")
    stage_label       = inp.get("stage", "")

    parts = [p for p in [indication_label, moa_label, modality_label, stage_label] if p]
    label_str = "  ·  ".join(parts)

    mode_badge = (
        '<span style="font-size:0.65rem;background:#dbeafe;color:#1e40af;'
        'padding:2px 7px;border-radius:8px;font-weight:600;">Structured</span>'
        if mode == "Structured Analysis" else
        '<span style="font-size:0.65rem;background:#ede9fe;color:#6d28d9;'
        'padding:2px 7px;border-radius:8px;font-weight:600;">Exploratory</span>'
    )
    fa_badge = badge_html(fa, f"Field: {fa}") if fa else ""
    pa_badge = badge_html(pa, f"Partnering: {pa}") if pa else ""

    st.markdown(
        f'<div style="background:#f8fafc;border:1px solid #e2e8f0;border-left:4px solid #1e40af;'
        f'border-radius:0 8px 8px 0;padding:0.55rem 1rem;margin-bottom:1rem;'
        f'display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;">'
        f'<span style="display:inline-flex;align-items:center;gap:0.6rem;flex-wrap:wrap;">'
        f'<span style="font-size:0.65rem;font-weight:700;color:#1e40af;'
        f'text-transform:uppercase;letter-spacing:0.08em;">Active Analysis</span>'
        f'{mode_badge}'
        f'<span style="font-size:0.82rem;font-weight:600;color:#0f172a;">{label_str}</span>'
        f'</span>'
        f'<span style="display:inline-flex;gap:0.5rem;">{fa_badge}&nbsp;{pa_badge}</span>'
        f'</div>',
        unsafe_allow_html=True
    )

# ══════════════════════════════════════════════════════════════════════════════
# CLINICALTRIALS.GOV — real pipeline data
# ══════════════════════════════════════════════════════════════════════════════
def fetch_clinical_trials(indication: str, max_results: int = 20) -> tuple:
    """
    Fetches real clinical trial data directly from ClinicalTrials.gov API v2.
    No API key needed — completely free and public.
    Returns (list_of_trials, error_string).
    error_string is "" on success, or a plain-English description of what went wrong.
    """
    url = "https://clinicaltrials.gov/api/v2/studies"
    params = {
        "query.cond":           indication,
        "filter.overallStatus": "RECRUITING,ACTIVE_NOT_RECRUITING,COMPLETED,ENROLLING_BY_INVITATION",
        "pageSize":             max_results,
        "format":               "json",
    }

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        trials = []
        for study in data.get("studies", []):
            proto      = study.get("protocolSection", {})
            id_mod     = proto.get("identificationModule", {})
            status_mod = proto.get("statusModule", {})
            design_mod = proto.get("designModule", {})
            sponsor    = proto.get("sponsorCollaboratorsModule", {})
            arms_mod   = proto.get("armsInterventionsModule", {})

            interventions = arms_mod.get("interventions", [])
            drugs = [
                i.get("name", "")
                for i in interventions
                if i.get("type", "") in ("DRUG", "BIOLOGICAL", "COMBINATION_PRODUCT")
            ]

            nct_id = id_mod.get("nctId", "")
            trials.append({
                "NCT ID":              nct_id,
                "Drug / Intervention": ", ".join(drugs) if drugs else "Not listed",
                "Sponsor":             sponsor.get("leadSponsor", {}).get("name", "—"),
                "Phase":               ", ".join(design_mod.get("phases", [])),
                "Status":              status_mod.get("overallStatus", "—").replace("_", " ").title(),
                "Enrollment":          design_mod.get("enrollmentInfo", {}).get("count", "—"),
                "Primary Completion":  status_mod.get("primaryCompletionDateStruct", {}).get("date", "—"),
                "CT Link":             f"https://clinicaltrials.gov/study/{nct_id}",
                "Title":               id_mod.get("briefTitle", ""),
            })

        return trials, ""

    except requests.exceptions.ConnectionError:
        return [], "Connection error — cannot reach ClinicalTrials.gov. Check your internet connection."
    except requests.exceptions.Timeout:
        return [], "Request timed out — ClinicalTrials.gov took too long to respond. Try again."
    except requests.exceptions.HTTPError as e:
        return [], f"ClinicalTrials.gov returned an error: {e}"
    except Exception as e:
        return [], f"Unexpected error: {e}"


# ══════════════════════════════════════════════════════════════════════════════
# CLAUDE API — unified analysis generator
# ══════════════════════════════════════════════════════════════════════════════
def generate_full_analysis(api_key: str, indication: str, drug_target: str,
                           modality: str, stage: str,
                           objective: str = "",
                           mode: str = "Structured Analysis") -> dict:
    """
    Single Claude call returning a unified JSON object that populates
    all four platform tabs: snapshot, disease_overview,
    competitive_landscape, business_development.
    """
    import anthropic

    mod_line   = f"- Modality: {modality}" if modality else ""
    stage_line = f"- Stage: {stage}"       if stage    else ""

    # ── Build the asset context block based on mode ────────────────────────
    if mode == "Exploratory Analysis" and objective.strip():
        # Exploratory: Claude infers everything from the free-text prompt
        asset_context = f"""The user has described their analysis objective as follows:

\"\"\"{objective.strip()}\"\"\"

Infer the indication, drug/target/MOA, modality, and stage from this description.
Prioritize the strategic framing the user asked for across all sections of the output."""
    else:
        # Structured: use labeled fields; optionally append objective as a priority lens
        obj_block = (
            f"\nSTRATEGIC FOCUS (prioritize this framing across all output sections):\n{objective.strip()}"
            if objective.strip() else ""
        )
        asset_context = f"""Asset under analysis:
- Indication: {indication}
- Drug / Target / MOA: {drug_target}
{mod_line}
{stage_line}
{obj_block}"""

    prompt = f"""You are an expert biotech strategy analyst and BD advisor.

Return ONLY a single valid JSON object — no markdown, no code fences, no explanation.

{asset_context}

Use this exact JSON schema. Fill every field with specific, expert-level content.

{{
  "snapshot": {{
    "indication": "string",
    "target_moa": "string",
    "modality": "string",
    "strategic_thesis": "1-sentence BD/investment thesis",
    "field_attractiveness": "High | Medium | Low",
    "crowding_level": "High | Medium | Low",
    "partnering_attractiveness": "High | Medium | Low"
  }},

  "disease_overview": {{
    "background": "2-3 sentences: disease biology, patient burden, clinical severity",
    "epidemiology": "prevalence, incidence, addressable patient numbers — be specific",
    "unmet_need": [
      "specific unmet need 1",
      "specific unmet need 2",
      "specific unmet need 3",
      "specific unmet need 4"
    ],
    "key_biomarkers": [
      {{
        "biomarker": "name",
        "role": "Predictive | Prognostic | Pharmacodynamic",
        "prevalence": "X% of patients or N/A",
        "clinical_relevance": "1 sentence"
      }}
    ],
    "clinical_decision_drivers": [
      "driver 1 — specific clinical insight",
      "driver 2",
      "driver 3",
      "driver 4"
    ],
    "standard_of_care": [
      {{
        "regimen": "drug name / regimen",
        "company": "company",
        "mechanism": "MOA in 4-6 words",
        "line": "1L | 2L | 3L+",
        "biomarker_pop": "biomarker or All-comers",
        "notes": "1 short clinical note"
      }}
    ],
    "treatment_paradigm": [
      "paradigm bullet 1 — how patients are actually treated",
      "paradigm bullet 2",
      "paradigm bullet 3",
      "paradigm bullet 4"
    ]
  }},

  "competitive_landscape": {{
    "pipeline": [
      {{
        "drug": "drug name",
        "company": "company",
        "target_moa": "target / MOA",
        "modality": "modality",
        "stage": "Phase X",
        "patient_segment": "patient pop in 8 words or less",
        "differentiator": "key differentiator in 10 words or less",
        "latest_catalyst": "most recent data readout or upcoming event",
        "threat_level": "High | Medium | Low"
      }}
    ],
    "competitive_dynamics": {{
      "clinical_priority": "2-3 sentences: what matters most clinically",
      "crowded_areas": "2-3 sentences: where competition is heaviest",
      "whitespace": "2-3 sentences: open opportunities in the field",
      "winning_profile": "2-3 sentences: what a winning asset looks like"
    }},
    "strategic_takeaways": [
      "sharp, specific insight 1",
      "sharp, specific insight 2",
      "sharp, specific insight 3",
      "sharp, specific insight 4",
      "sharp, specific insight 5"
    ]
  }},

  "business_development": {{
    "partner_matrix": [
      {{
        "company": "pharma company",
        "marketed_assets": "2-3 relevant marketed drugs",
        "pipeline_assets": "1-2 relevant pipeline assets or None",
        "strategic_overlap": "1 sentence — specific overlap with this asset",
        "portfolio_gap": "what gap this asset fills for them",
        "deal_thesis": "1-sentence deal thesis from their perspective",
        "interest_level": "High | Medium | Low",
        "fit_score": 4,
        "fit_label": "High | Medium | Low"
      }}
    ],
    "partner_prioritization": [
      {{
        "rank": 1,
        "company": "company name",
        "rationale": "1 specific sentence why they rank here"
      }}
    ],
    "bd_contacts": [
      {{
        "company": "company name",
        "department": "e.g. Business Development, Search & Evaluation, Licensing, Corporate Strategy",
        "name": "Full Name if publicly known (e.g. from company website/press release), else 'Not publicly identified'",
        "title": "job title",
        "email": "email only if confirmed on a public company page, else 'Not publicly available'",
        "email_confidence": "Confirmed Public | Estimated Pattern | Not Available",
        "company_bd_page": "URL of the company's official BD or partnering page (e.g. https://www.pfizer.com/partners) — only include if you are confident it is real; otherwise 'Not available'. NEVER guess or fabricate individual LinkedIn profile URLs.",
        "notes": "e.g. 'Leads oncology BD at AZ' or 'Use corporate BD inquiry form as entry point'"
      }}
    ]
  }}
}}

RULES — follow strictly:
- pipeline: exactly 8 rows max — only post-POC or >$100M raised programs
- partner_matrix: exactly 6 companies — REAL specific rationale only
- partner_prioritization: exactly 5 entries
- bd_contacts: 1 contact per top 5 partner only
  — NEVER fabricate names, emails, or LinkedIn/profile URLs
  — NEVER include linkedin.com/in/ URLs — these cannot be verified and must be omitted
  — company_bd_page: only include if you are highly confident the URL is real and public
  — email_confidence MUST reflect reality: default to 'Not Available' unless you have a confirmed public source
  — if no individual is publicly identifiable, set name to 'Not publicly identified' and describe the functional entry point in notes
- standard_of_care: 5 rows max
- key_biomarkers: 3 rows max
- unmet_need: exactly 4 bullets
- treatment_paradigm: exactly 4 bullets
- clinical_decision_drivers: exactly 4 bullets
- strategic_takeaways: exactly 4 bullets
- All string values: keep concise — 15 words max per cell in tables
- ALL content must be specific and expert — no textbook definitions, no filler
- Return ONLY the JSON object, nothing else — no explanation, no markdown
"""

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=8000,
        messages=[{"role": "user", "content": prompt}]
    )
    raw = message.content[0].text.strip()

    # ── Robust JSON extraction ─────────────────────────────────────────────
    # 1. Strip markdown code fences in any variation
    import re
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
    if fence_match:
        raw = fence_match.group(1).strip()

    # 2. Find the first { and last } to isolate the JSON object
    start = raw.find("{")
    end   = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        raw = raw[start:end+1]

    # 3. Store raw for debug display if parsing fails
    st.session_state["_last_raw_response"] = raw

    return json.loads(raw)


# ══════════════════════════════════════════════════════════════════════════════
# TAB RENDER FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

# ── A) ANALYSIS SETUP ─────────────────────────────────────────────────────────
def render_analysis_setup():

    # ── Page title ────────────────────────────────────────────────────────────
    st.markdown(
        '<div style="margin-bottom:1.5rem;">'
        '<p style="font-size:1.5rem;font-weight:800;color:#0f172a;margin:0 0 0.2rem 0;">'
        'Define Your Analysis</p>'
        '<p style="color:#64748b;font-size:0.85rem;margin:0;">'
        'Choose an input mode. One submission populates all downstream tabs.</p>'
        '</div>',
        unsafe_allow_html=True
    )

    # ── Mode toggle ───────────────────────────────────────────────────────────
    mode = st.radio(
        "Input mode",
        ["Structured Analysis", "Exploratory Analysis"],
        index=0 if st.session_state.analysis_mode == "Structured Analysis" else 1,
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state.analysis_mode = mode

    # Helper line beneath toggle
    helper = (
        "Best for standard competitive intelligence workflows — fill in indication, target, and stage."
        if mode == "Structured Analysis"
        else "Best for custom strategic questions — describe exactly what you want to understand."
    )
    st.markdown(
        f'<div style="font-size:0.75rem;color:#94a3b8;margin-top:0.35rem;'
        f'margin-bottom:1.4rem;">{helper}</div>',
        unsafe_allow_html=True
    )

    # ── LOCAL VARIABLES (initialised so both branches can share the generate block)
    indication  = ""
    drug_target = ""
    modality    = ""
    stage       = ""
    objective   = ""

    # ══════════════════════════════════════════════════════════════════════════
    # STRUCTURED MODE
    # ══════════════════════════════════════════════════════════════════════════
    if mode == "Structured Analysis":
        st.markdown(
            '<p style="font-size:0.68rem;font-weight:700;color:#94a3b8;'
            'text-transform:uppercase;letter-spacing:0.1em;margin:0 0 0.7rem 0;">'
            'Asset Definition</p>',
            unsafe_allow_html=True
        )

        col1, col2 = st.columns(2)
        with col1:
            indication = st.text_input(
                "Indication ✱",
                value=st.session_state.analysis_inputs.get("indication", ""),
                placeholder="e.g. Non-small cell lung cancer, Psoriasis, Wet AMD"
            )
            drug_target = st.text_input(
                "Drug / Target / MOA ✱",
                value=st.session_state.analysis_inputs.get("drug_target", ""),
                placeholder="e.g. KRAS G12C inhibitor, IL-17A antibody, GLP-1 agonist"
            )
        with col2:
            modality = st.text_input(
                "Modality",
                value=st.session_state.analysis_inputs.get("modality", ""),
                placeholder="e.g. Small molecule, mAb, ADC, siRNA, Cell therapy"
            )
            stage_opts = ["", "Preclinical", "Phase 1", "Phase 1/2", "Phase 2",
                          "Phase 2/3", "Phase 3", "Pre-registration", "Approved"]
            stage = st.selectbox(
                "Development Stage",
                stage_opts,
                index=stage_opts.index(
                    st.session_state.analysis_inputs.get("stage", "")
                )
            )

    # ══════════════════════════════════════════════════════════════════════════
    # EXPLORATORY MODE
    # ══════════════════════════════════════════════════════════════════════════
    else:
        st.markdown(
            '<p style="font-size:0.68rem;font-weight:700;color:#94a3b8;'
            'text-transform:uppercase;letter-spacing:0.1em;margin:0 0 0.7rem 0;">'
            'Analysis Objective</p>',
            unsafe_allow_html=True
        )

        objective = st.text_area(
            "Analysis Objective",
            value=st.session_state.get("analysis_objective", ""),
            placeholder=(
                "Describe the analysis you want.\n\n"
                "Example: Assess competitive dynamics and BD partner interest for a Phase 2 "
                "TL1A inhibitor in ulcerative colitis, including key competitors, likely "
                "acquirers, and differentiation versus anti-TNF and IL-23 therapies."
            ),
            height=160,
            label_visibility="collapsed",
        )
        st.markdown(
            '<div style="font-size:0.75rem;color:#94a3b8;margin-top:0.3rem;">'
            'Be specific. Include indication, target/MOA, stage, and the strategic '
            'question you want answered. The more detail, the better the output.'
            '</div>',
            unsafe_allow_html=True
        )

    st.markdown("<div style='height:1.3rem'></div>", unsafe_allow_html=True)

    # ── Generate button ───────────────────────────────────────────────────────
    if not anthropic_api_key:
        st.warning("⚠️ Add your Anthropic API key in the sidebar to enable analysis generation.")
        return

    btn_label = "🔄 Regenerate Analysis" if st.session_state.analysis_generated else "🚀 Generate Analysis"
    generate  = st.button(btn_label, type="primary", use_container_width=True)

    if generate:
        # ── Mode-specific validation ──────────────────────────────────────────
        if mode == "Structured Analysis":
            if not indication or not drug_target:
                st.warning("⚠️ Indication and Drug / Target / MOA are required in Structured mode.")
                return
        else:
            if not objective.strip():
                st.warning("⚠️ Please describe your analysis objective before generating.")
                return

        with st.spinner("Building your intelligence dashboard — this takes 30–45 seconds…"):
            try:
                data = generate_full_analysis(
                    anthropic_api_key, indication, drug_target,
                    modality, stage, objective, mode
                )
                st.session_state.analysis_data      = data
                st.session_state.analysis_objective = objective
                st.session_state.analysis_mode      = mode
                st.session_state.analysis_inputs    = {
                    "indication":  indication,
                    "drug_target": drug_target,
                    "modality":    modality,
                    "stage":       stage,
                }
                st.session_state.analysis_generated = True
                st.success(
                    "✅ Analysis complete — navigate to Disease Overview, "
                    "Competitive Landscape, or Business Development to explore results."
                )
            except json.JSONDecodeError as e:
                st.error(f"JSON parsing failed: {e}")
                raw = st.session_state.get("_last_raw_response", "")
                if raw:
                    with st.expander("🔍 Debug — Raw Claude Response (first 2000 chars)"):
                        st.code(raw[:2000], language="json")
                st.info("💡 Click Generate Analysis again — Claude occasionally returns malformed JSON on the first attempt.")
            except Exception as e:
                st.error(f"Error: {e}")
                st.info("💡 Check that your Anthropic API key is valid and has sufficient credits.")


# ── B) DISEASE OVERVIEW ───────────────────────────────────────────────────────
def render_disease_overview(data: dict):
    ov = data.get("disease_overview", {})

    # Background + epidemiology — sanitize before HTML interpolation
    bg  = sanitize_text(ov.get("background", ""))
    epi = sanitize_text(ov.get("epidemiology", ""))
    if bg or epi:
        bg_col, epi_col = st.columns([3, 2])
        with bg_col:
            section_title("🧬", "Disease Background")
            if bg:
                st.markdown(
                    f'<p style="font-size:0.85rem;color:#374151;line-height:1.7;margin:0;">{bg}</p>',
                    unsafe_allow_html=True
                )
        with epi_col:
            section_title("📊", "Epidemiology")
            if epi:
                st.markdown(
                    f'<p style="background:#f0f9ff;border:1px solid #bae6fd;border-radius:10px;'
                    f'padding:1rem 1.1rem;font-size:0.84rem;color:#0c4a6e;line-height:1.6;margin:0;">'
                    f'{epi}</p>',
                    unsafe_allow_html=True
                )

    st.markdown("<br>", unsafe_allow_html=True)

    # Unmet need + clinical decision drivers
    un_col, cd_col = st.columns(2)
    with un_col:
        section_title("⚠️", "Unmet Medical Need")
        unmet = ov.get("unmet_need", [])
        if unmet:
            bullets = "".join(
                f'<p style="padding:0.25rem 0;border-bottom:1px solid #fee2e2;'
                f'font-size:0.82rem;color:#374151;margin:0;">&#8226; {sanitize_text(b)}</p>'
                for b in unmet if b
            )
            st.markdown(
                f'<div style="background:#fff1f2;border:1px solid #fecaca;'
                f'border-radius:10px;padding:0.9rem 1rem;">{bullets}</div>',
                unsafe_allow_html=True
            )

    with cd_col:
        section_title("🎯", "Key Clinical Decision Drivers")
        drivers = ov.get("clinical_decision_drivers", [])
        if drivers:
            bullets2 = "".join(
                f'<p style="padding:0.25rem 0;border-bottom:1px solid #dbeafe;'
                f'font-size:0.82rem;color:#374151;margin:0;">&#8226; {sanitize_text(d)}</p>'
                for d in drivers if d
            )
            st.markdown(
                f'<div style="background:#eff6ff;border:1px solid #bfdbfe;'
                f'border-radius:10px;padding:0.9rem 1rem;">{bullets2}</div>',
                unsafe_allow_html=True
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # Biomarkers table — DataFrames are always safe (no HTML injection)
    biomarkers = ov.get("key_biomarkers", [])
    if biomarkers:
        section_title("🔬", "Key Biomarkers & Patient Segmentation")
        bm_df = pd.DataFrame(biomarkers)
        bm_df.columns = [c.replace("_", " ").title() for c in bm_df.columns]
        st.dataframe(bm_df, use_container_width=True, hide_index=True)
        st.markdown("<br>", unsafe_allow_html=True)

    # Standard of care
    soc_list = ov.get("standard_of_care", [])
    if soc_list:
        section_title("💊", "Standard of Care",
                      "Current approved therapies used in clinical practice")
        soc_df = pd.DataFrame(soc_list)
        soc_df.columns = [c.replace("_", " ").title() for c in soc_df.columns]
        st.dataframe(soc_df, use_container_width=True, hide_index=True)

    # Treatment paradigm
    paradigm = ov.get("treatment_paradigm", [])
    if paradigm:
        st.markdown("<br>", unsafe_allow_html=True)
        section_title("🏥", "Treatment Paradigm",
                      "How patients are actually managed in practice")
        bullets_p = "".join(
            f'<p style="padding:0.25rem 0;border-bottom:1px solid #f1f5f9;'
            f'font-size:0.83rem;color:#334155;margin:0;">&#8226; {sanitize_text(b)}</p>'
            for b in paradigm if b
        )
        st.markdown(
            f'<div style="background:#f8fafc;border:1px solid #e2e8f0;'
            f'border-radius:10px;padding:0.9rem 1.1rem;">{bullets_p}</div>',
            unsafe_allow_html=True
        )


# ── C) COMPETITIVE LANDSCAPE ──────────────────────────────────────────────────
def render_competitive_landscape(data: dict):
    cl        = data.get("competitive_landscape", {})
    indication = st.session_state.analysis_inputs.get("indication", "")

    # ── REAL DATA: ClinicalTrials.gov ─────────────────────────────────────────
    section_title("🏥", "Live Clinical Trials",
                  "Real-time data pulled directly from ClinicalTrials.gov — verified, not AI-generated")

    if indication:
        with st.spinner(f"Fetching live trials for '{indication}' from ClinicalTrials.gov…"):
            trials, err = fetch_clinical_trials(indication)

        if trials:
            st.markdown(
                f'<p style="font-size:0.78rem;color:#16a34a;margin:0 0 0.6rem 0;">'
                f'✅ {len(trials)} trials found</p>',
                unsafe_allow_html=True
            )
            trials_df = pd.DataFrame(trials)
            col_order = ["NCT ID", "Drug / Intervention", "Sponsor", "Phase",
                         "Status", "Enrollment", "Primary Completion", "CT Link", "Title"]
            trials_df = trials_df[[c for c in col_order if c in trials_df.columns]]
            st.dataframe(trials_df, use_container_width=True, hide_index=True, height=420)
            st.markdown(
                '<p style="font-size:0.72rem;color:#94a3b8;margin:0.3rem 0 0 0;">'
                '🔗 Click any CT Link cell to open the full trial record on ClinicalTrials.gov</p>',
                unsafe_allow_html=True
            )
        else:
            st.error(f"❌ ClinicalTrials.gov API error: {err}")
            st.markdown(
                '<p style="font-size:0.78rem;color:#64748b;margin:0.3rem 0 0 0;">'
                'You can also search manually at '
                '<a href="https://clinicaltrials.gov/search" target="_blank">clinicaltrials.gov/search</a></p>',
                unsafe_allow_html=True
            )
    else:
        st.info("Run an analysis first to pull live trial data.")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── AI ANALYSIS: Claude's competitive intelligence ────────────────────────
    pipeline = cl.get("pipeline", [])
    if pipeline:
        section_title("🔬", "AI Competitive Analysis",
                      "Claude's strategic read on the landscape — verify key facts against live data above")
        threat_icon = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}
        display_pipe = []
        for item in pipeline:
            row = dict(item)
            tl = row.get("threat_level", "Medium")
            row["threat_level"] = f"{threat_icon.get(tl,'⚪')} {tl}"
            display_pipe.append(row)
        pipe_df = pd.DataFrame(display_pipe)
        pipe_df.columns = [c.replace("_", " ").title() for c in pipe_df.columns]
        st.dataframe(pipe_df, use_container_width=True, hide_index=True, height=380)

    st.markdown("<br>", unsafe_allow_html=True)

    # Competitive dynamics — 4-card layout
    dyn = cl.get("competitive_dynamics", {})
    section_title("⚡", "Competitive Dynamics")
    cards = [
        ("🎯", "What Matters Most Clinically", dyn.get("clinical_priority",""), "#eff6ff", "#2563eb"),
        ("🔴", "Where the Field Is Crowded",   dyn.get("crowded_areas",""),    "#fff1f2", "#dc2626"),
        ("🟢", "Whitespace & Open Ground",     dyn.get("whitespace",""),       "#f0fdf4", "#16a34a"),
        ("🏆", "Winning Asset Profile",        dyn.get("winning_profile",""),  "#faf5ff", "#7c3aed"),
    ]
    d1, d2 = st.columns(2)
    for i, (icon, title, body, bg, border) in enumerate(cards):
        with (d1 if i % 2 == 0 else d2):
            insight_card(icon, title, body, bg, border)

    st.markdown("<br>", unsafe_allow_html=True)

    # Strategic takeaways
    takeaways = cl.get("strategic_takeaways", [])
    if takeaways:
        section_title("💡", "Strategic Takeaways")
        for i, t in enumerate(takeaways, 1):
            safe_t = sanitize_text(t)
            if not safe_t:
                continue
            st.markdown(
                f'<p style="background:#eff6ff;border-left:4px solid #2563eb;'
                f'padding:0.65rem 1rem;margin-bottom:0.4rem;border-radius:0 8px 8px 0;'
                f'font-size:0.84rem;color:#1e3a5f;line-height:1.5;">'
                f'<strong style="color:#1d4ed8;">{i}.</strong> {safe_t}</p>',
                unsafe_allow_html=True
            )


# ── D) BUSINESS DEVELOPMENT ───────────────────────────────────────────────────
def render_business_development(data: dict):
    bd = data.get("business_development", {})

    # Partner fit matrix
    partners = bd.get("partner_matrix", [])
    if partners:
        section_title("🤝", "Big Pharma Partner Fit Matrix",
                      "Ranked by strategic fit — color coded High / Medium / Low")
        for p in partners:
            label    = p.get("fit_label", "Medium")
            score    = max(0, min(5, int(p.get("fit_score", 3))))
            border   = level_color(label)
            bg       = level_bg(label)
            stars    = "★" * score + "☆" * (5 - score)
            company  = sanitize_text(p.get("company", ""))
            marketed = sanitize_text(p.get("marketed_assets", "—"))
            pipeline = sanitize_text(p.get("pipeline_assets", "—"))
            gap      = sanitize_text(p.get("portfolio_gap", "—"))
            overlap  = sanitize_text(p.get("strategic_overlap", "—"))
            thesis   = sanitize_text(p.get("deal_thesis", "—"))
            st.markdown(
                f'<div style="border-left:5px solid {border};background:{bg};'
                f'padding:0.9rem 1.3rem;margin-bottom:0.6rem;border-radius:0 10px 10px 0;'
                f'border-top:1px solid #e2e8f0;border-right:1px solid #e2e8f0;'
                f'border-bottom:1px solid #e2e8f0;">'
                f'<p style="font-weight:700;font-size:1rem;color:#0f172a;margin:0 0 0.4rem 0;">'
                f'{company}&nbsp;&nbsp;{badge_html(label, f"{stars}&nbsp;{label}&nbsp;({score}/5)")}</p>'
                f'<p style="font-size:0.75rem;color:#9ca3af;font-weight:700;'
                f'text-transform:uppercase;margin:0 0 0.15rem 0;">Marketed</p>'
                f'<p style="font-size:0.78rem;color:#374151;margin:0 0 0.5rem 0;">{marketed}</p>'
                f'<p style="font-size:0.75rem;color:#9ca3af;font-weight:700;'
                f'text-transform:uppercase;margin:0 0 0.15rem 0;">Pipeline</p>'
                f'<p style="font-size:0.78rem;color:#374151;margin:0 0 0.5rem 0;">{pipeline}</p>'
                f'<p style="font-size:0.75rem;color:#9ca3af;font-weight:700;'
                f'text-transform:uppercase;margin:0 0 0.15rem 0;">Portfolio Gap</p>'
                f'<p style="font-size:0.78rem;color:#374151;margin:0 0 0.5rem 0;">{gap}</p>'
                f'<p style="font-size:0.78rem;color:#334155;margin:0 0 0.25rem 0;">'
                f'<span style="color:#9ca3af;font-size:0.65rem;font-weight:700;'
                f'text-transform:uppercase;">Strategic Overlap:&nbsp;</span>{overlap}</p>'
                f'<p style="font-size:0.78rem;color:#334155;margin:0;">'
                f'<span style="color:#9ca3af;font-size:0.65rem;font-weight:700;'
                f'text-transform:uppercase;">Deal Thesis:&nbsp;</span><em>{thesis}</em></p>'
                f'</div>',
                unsafe_allow_html=True
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # Partner prioritization
    priorities = bd.get("partner_prioritization", [])
    if priorities:
        section_title("🏆", "Partner Prioritization — Top 5")
        rank_colors = {1:"#16a34a", 2:"#2563eb", 3:"#7c3aed", 4:"#b45309", 5:"#64748b"}
        for item in priorities:
            rank      = item.get("rank", "")
            company   = sanitize_text(item.get("company", ""))
            rationale = sanitize_text(item.get("rationale", ""))
            rc        = rank_colors.get(rank, "#64748b")
            st.markdown(
                f'<p style="padding:0.65rem 0.5rem;border-bottom:1px solid #f1f5f9;margin:0;'
                f'font-size:0.84rem;color:#1e293b;line-height:1.5;">'
                f'<span style="background:{rc};color:white;padding:2px 7px;border-radius:50%;'
                f'font-weight:800;font-size:0.78rem;margin-right:0.6rem;">{rank}</span>'
                f'<strong>{company}</strong> — {rationale}</p>',
                unsafe_allow_html=True
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # Download full BD data
    if bd:
        st.download_button(
            "📥 Export Business Development Data (JSON)",
            json.dumps(bd, indent=2),
            f"BD_{st.session_state.analysis_inputs.get('indication','').replace(' ','_')}"
            f"_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
            "application/json",
            use_container_width=True
        )


# ══════════════════════════════════════════════════════════════════════════════
# APP HEADER
# ══════════════════════════════════════════════════════════════════════════════
h1, h2 = st.columns([5, 1])
with h1:
    st.markdown(
        '<div style="margin-bottom:0.5rem;">'
        '<span style="font-size:1.35rem;font-weight:800;color:#0f172a;letter-spacing:-0.01em;">'
        '⬡ BioPharma Intelligence</span>'
        '<span style="font-size:0.78rem;color:#94a3b8;margin-left:0.75rem;'
        'font-weight:500;vertical-align:middle;">'
        'Institutional · BD-Grade · Powered by Claude</span>'
        '</div>',
        unsafe_allow_html=True
    )
with h2:
    st.markdown(
        f'<p style="text-align:right;font-size:0.72rem;color:#94a3b8;'
        f'padding-top:0.4rem;margin:0;">{datetime.now().strftime("%b %d, %Y")}</p>',
        unsafe_allow_html=True
    )

# Active analysis banner (shows across all tabs once generated)
active_analysis_banner()

# ══════════════════════════════════════════════════════════════════════════════
# MAIN TAB LAYOUT
# ══════════════════════════════════════════════════════════════════════════════
tab_setup, tab_disease, tab_pipeline, tab_bd = st.tabs([
    "🎯  Analysis Setup",
    "🏥  Disease Overview",
    "🔬  Competitive Landscape",
    "🤝  Business Development",
])

with tab_setup:
    render_analysis_setup()

with tab_disease:
    if not st.session_state.analysis_generated:
        locked_tab_message()
    else:
        active_analysis_banner()
        render_disease_overview(st.session_state.analysis_data)

with tab_pipeline:
    if not st.session_state.analysis_generated:
        locked_tab_message()
    else:
        active_analysis_banner()
        render_competitive_landscape(st.session_state.analysis_data)

with tab_bd:
    if not st.session_state.analysis_generated:
        locked_tab_message()
    else:
        active_analysis_banner()
        render_business_development(st.session_state.analysis_data)

# ── Footer ─────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    '<p style="text-align:center;color:#cbd5e1;font-size:0.72rem;margin:0;">'
    'BioPharma Intelligence Platform · Powered by Claude · Built for HBS Data Science &amp; AI'
    ' · Data sourced from public information only · Not for clinical or investment decisions'
    '</p>',
    unsafe_allow_html=True
)
