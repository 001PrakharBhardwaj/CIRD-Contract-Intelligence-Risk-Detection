"""
app.py
Streamlit Web Interface for the AI Contract Intelligence & Risk Detection System.
Designed with a clean, editorial legal-tech layout suitable for academic demonstrations.
"""

import os
import streamlit as st
from dotenv import load_dotenv

from document_utils import extract_text_from_pdf, save_report_files
from analyzer import (
    load_standard_clauses,
    analyze_contract,
    generate_markdown_report,
    generate_json_report,
)

# Load environment variables from .env if present
load_dotenv()

st.set_page_config(
    page_title="Contract Intelligence & Risk Detection System",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for a refined, editorial legal-tech interface
CUSTOM_CSS = """
<style>
    /* Global layout refinements */
    .stApp {
        background-color: #F7F8FA;
        color: #1E293B;
    }
    .block-container {
        padding-top: 1.75rem;
        padding-bottom: 3rem;
        max-width: 1220px;
    }

    /* Editorial Masthead */
    .masthead {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 5px solid #1B365D;
        border-radius: 6px;
        padding: 1.35rem 1.6rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .masthead-kicker {
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.09em;
        text-transform: uppercase;
        color: #475569;
        margin-bottom: 0.3rem;
    }
    .masthead-title {
        font-family: Georgia, "Times New Roman", serif;
        font-size: 1.75rem;
        font-weight: 700;
        color: #0F172A;
        margin: 0 0 0.35rem 0;
        line-height: 1.2;
    }
    .masthead-subtitle {
        font-size: 0.94rem;
        color: #475569;
        margin: 0;
        line-height: 1.5;
    }

    /* Engine Mode Indicator Banner */
    .mode-pill-ai {
        display: inline-block;
        background-color: #EFF6FF;
        color: #1D4ED8;
        border: 1px solid #BFDBFE;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 0.25rem 0.65rem;
        border-radius: 4px;
        margin-top: 0.65rem;
    }
    .mode-pill-kw {
        display: inline-block;
        background-color: #F8FAFC;
        color: #334155;
        border: 1px solid #CBD5E1;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 0.25rem 0.65rem;
        border-radius: 4px;
        margin-top: 0.65rem;
    }

    /* Metric KPI Cards */
    .kpi-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        height: 100%;
    }
    .kpi-label {
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748B;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.65rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.15;
    }
    .kpi-sub {
        font-size: 0.8rem;
        color: #64748B;
        margin-top: 0.3rem;
    }

    /* Semantic Risk & Status Badges */
    .badge {
        display: inline-block;
        padding: 0.2rem 0.55rem;
        font-size: 0.75rem;
        font-weight: 700;
        border-radius: 4px;
        letter-spacing: 0.02em;
    }
    .badge-low {
        background-color: #DCFCE7;
        color: #166534;
        border: 1px solid #BBF7D0;
    }
    .badge-medium {
        background-color: #FEF3C7;
        color: #92400E;
        border: 1px solid #FDE68A;
    }
    .badge-high {
        background-color: #FEE2E2;
        color: #991B1B;
        border: 1px solid #FECACA;
    }
    .badge-neutral {
        background-color: #F1F5F9;
        color: #334155;
        border: 1px solid #CBD5E1;
    }

    /* Editorial Summary & Evidence Cards */
    .section-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        padding: 1.25rem 1.4rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .section-card-title {
        font-size: 1rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.6rem;
        border-bottom: 1px solid #F1F5F9;
        padding-bottom: 0.45rem;
    }
    .evidence-quote {
        background-color: #F8FAFC;
        border-left: 3px solid #1B365D;
        padding: 0.75rem 1rem;
        font-family: Georgia, "Times New Roman", serif;
        font-size: 0.92rem;
        color: #1E293B;
        border-radius: 0 4px 4px 0;
        margin: 0.45rem 0 0.85rem 0;
        line-height: 1.55;
    }
    .disclaimer-box {
        background-color: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-radius: 6px;
        padding: 0.85rem 1.1rem;
        font-size: 0.82rem;
        color: #475569;
        margin-top: 1.5rem;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_risk_badge(risk_level: str) -> str:
    if risk_level == "Low Risk":
        return '<span class="badge badge-low">LOW RISK</span>'
    if risk_level == "Medium Risk":
        return '<span class="badge badge-medium">MEDIUM RISK</span>'
    return '<span class="badge badge-high">HIGH RISK</span>'


def render_status_badge(status: str) -> str:
    if status == "Present":
        return '<span class="badge badge-low">Present</span>'
    if status == "Needs Review":
        return '<span class="badge badge-medium">Needs Review</span>'
    return '<span class="badge badge-high">Missing / Not Detected</span>'


def main():
    # Initialize session state variables
    if "active_pdf_bytes" not in st.session_state:
        st.session_state.active_pdf_bytes = None
    if "active_pdf_name" not in st.session_state:
        st.session_state.active_pdf_name = None
    if "extraction_result" not in st.session_state:
        st.session_state.extraction_result = None
    if "analysis_result" not in st.session_state:
        st.session_state.analysis_result = None

    # Load standard NDA baseline library
    standards_path = os.path.join("data", "nda_standards.json")
    try:
        standards_data = load_standard_clauses(standards_path)
        standards_list = standards_data.get("clauses", [])
    except Exception as exc:
        st.error(f"Critical Configuration Error: Could not load {standards_path}. {exc}")
        st.stop()

    # -------------------------------------------------------------------------
    # SIDEBAR: Settings, Demo Contract Loader & Reference Library Inspector
    # -------------------------------------------------------------------------
    with st.sidebar:
        st.markdown("### Analysis Settings")
        env_api_key = os.getenv("OPENAI_API_KEY", "")
        default_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

        mode_choice = st.selectbox(
            "Analysis Engine Mode",
            options=[
                "Auto (AI if key provided, else Keyword Fallback)",
                "AI Semantic Analysis (OpenAI API)",
                "Offline Keyword & Heuristic Fallback",
            ],
            index=0,
            help="Auto mode uses OpenAI when an API key is available and cleanly falls back to offline keyword screening otherwise.",
        )

        mode_map = {
            "Auto (AI if key provided, else Keyword Fallback)": "auto",
            "AI Semantic Analysis (OpenAI API)": "openai",
            "Offline Keyword & Heuristic Fallback": "keyword",
        }
        selected_mode = mode_map[mode_choice]

        api_key_input = st.text_input(
            "OpenAI API Key",
            value=env_api_key,
            type="password",
            placeholder="sk-...",
            help="Stored only in your current browser session or local .env file.",
        )

        model_choice = st.selectbox(
            "OpenAI Model",
            options=["gpt-4o-mini", "gpt-4o"],
            index=0 if default_model == "gpt-4o-mini" else 1,
        )

        st.markdown("---")
        st.markdown("### Sample NDA Documents")
        st.caption("Load a built-in sample PDF to test or demonstrate the pipeline immediately:")

        sample_std_path = os.path.join("sample_documents", "standard_mutual_nda.pdf")
        sample_risk_path = os.path.join("sample_documents", "high_risk_flawed_nda.pdf")

        col_s1, col_s2 = st.columns(2)
        with col_s1:
            if st.button("Standard NDA", use_container_width=True, help="Load a complete, balanced mutual NDA"):
                if os.path.exists(sample_std_path):
                    with open(sample_std_path, "rb") as f:
                        st.session_state.active_pdf_bytes = f.read()
                    st.session_state.active_pdf_name = "standard_mutual_nda.pdf"
                    st.session_state.extraction_result = extract_text_from_pdf(
                        st.session_state.active_pdf_bytes, st.session_state.active_pdf_name
                    )
                    st.session_state.analysis_result = None
                else:
                    st.warning("Sample file not found. Run generate_samples.py first.")

        with col_s2:
            if st.button("Flawed NDA", use_container_width=True, help="Load an NDA with missing clauses and perpetual terms"):
                if os.path.exists(sample_risk_path):
                    with open(sample_risk_path, "rb") as f:
                        st.session_state.active_pdf_bytes = f.read()
                    st.session_state.active_pdf_name = "high_risk_flawed_nda.pdf"
                    st.session_state.extraction_result = extract_text_from_pdf(
                        st.session_state.active_pdf_bytes, st.session_state.active_pdf_name
                    )
                    st.session_state.analysis_result = None
                else:
                    st.warning("Sample file not found. Run generate_samples.py first.")

        st.markdown("---")
        st.markdown("### Standard NDA Reference Library")
        st.caption("Inspect the 10 baseline clause categories stored in `data/nda_standards.json`:")
        clause_labels = [f"{c['id']}. {c['name']}" for c in standards_list]
        selected_ref_label = st.selectbox("Select Reference Clause", clause_labels, label_visibility="collapsed")
        selected_ref = standards_list[clause_labels.index(selected_ref_label)]

        with st.expander("View Baseline Criteria", expanded=False):
            st.markdown(f"**Weight:** `{selected_ref['weight']}x`")
            st.markdown(f"**Standard Description:** {selected_ref['standard_description']}")
            st.markdown(f"**Expected Purpose:** {selected_ref['expected_purpose']}")
            st.markdown("**Key Elements Checked:**")
            for elem in selected_ref.get("important_elements", []):
                st.markdown(f"- {elem}")

    # -------------------------------------------------------------------------
    # MAIN HEADER MASTHEAD
    # -------------------------------------------------------------------------
    has_key = bool(api_key_input and api_key_input.strip())
    if selected_mode == "keyword" or (selected_mode == "auto" and not has_key):
        engine_badge = '<span class="mode-pill-kw">Active Engine: Offline Keyword &amp; Heuristic Screening (No API Key)</span>'
    else:
        engine_badge = f'<span class="mode-pill-ai">Active Engine: AI Semantic Analysis (OpenAI &bull; {model_choice})</span>'

    st.markdown(
        f"""
        <div class="masthead">
            <div class="masthead-kicker">Preliminary Legal Document Screening &bull; Mutual NDA Module</div>
            <h1 class="masthead-title">AI Contract Intelligence &amp; Risk Detection System</h1>
            <p class="masthead-subtitle">
                Upload a Non-Disclosure Agreement (PDF) to extract clauses, benchmark wording against a 10-point
                standard NDA baseline, detect omissions or unusual deviations, and generate plain-English risk explanations.
            </p>
            {engine_badge}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # -------------------------------------------------------------------------
    # STEP 1: CONTRACT UPLOAD & PDF EXTRACTION
    # -------------------------------------------------------------------------
    st.markdown("#### 1. Contract Upload & Document Inspection")
    upload_col, action_col = st.columns([2.2, 1.3], gap="large")

    with upload_col:
        uploaded_file = st.file_uploader(
            "Upload a text-based NDA PDF document",
            type=["pdf"],
            help="Supported format: text-based PDF (.pdf). Scanned image-only PDFs are detected and flagged.",
        )
        if uploaded_file is not None:
            file_bytes = uploaded_file.read()
            if (
                st.session_state.active_pdf_name != uploaded_file.name
                or st.session_state.active_pdf_bytes != file_bytes
            ):
                st.session_state.active_pdf_bytes = file_bytes
                st.session_state.active_pdf_name = uploaded_file.name
                st.session_state.extraction_result = extract_text_from_pdf(file_bytes, uploaded_file.name)
                st.session_state.analysis_result = None

    with action_col:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        if st.session_state.active_pdf_name:
            st.markdown(f"**Selected File:** `{st.session_state.active_pdf_name}`")
            ext = st.session_state.extraction_result
            if ext and ext.get("success"):
                st.caption(
                    f"Pages: {ext['page_count']} | Words: {ext['word_count']:,} | "
                    f"Empty Pages: {ext['empty_pages']}"
                )
            elif ext and not ext.get("success"):
                st.caption("Document validation failed — see notice below.")
        else:
            st.markdown("**No PDF Selected**")
            st.caption("Upload a PDF on the left or choose a sample NDA from the sidebar.")

        analyse_clicked = st.button(
            "Analyse Contract",
            type="primary",
            use_container_width=True,
            disabled=st.session_state.active_pdf_bytes is None,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    # Validate extraction status
    ext_res = st.session_state.extraction_result
    if ext_res and not ext_res.get("success"):
        st.error(f"PDF Extraction Error: {ext_res.get('error')}")
        st.stop()

    # Run analysis when user clicks "Analyse Contract"
    if analyse_clicked and ext_res and ext_res.get("success"):
        with st.spinner("Extracting clauses, comparing against baseline standards, and evaluating risk..."):
            analysis = analyze_contract(
                contract_text=ext_res["full_text"],
                standards_data=standards_data,
                mode=selected_mode,
                api_key=api_key_input,
                model=model_choice,
            )
            st.session_state.analysis_result = analysis

    # -------------------------------------------------------------------------
    # STEP 2: RESULTS DASHBOARD
    # -------------------------------------------------------------------------
    analysis = st.session_state.analysis_result
    if analysis is not None:
        if not analysis.get("success"):
            st.error(f"Analysis Failed: {analysis.get('error')}")
            st.stop()

        if analysis.get("fallback_notice"):
            st.info(analysis["fallback_notice"])

        score = analysis["score_summary"]
        clauses = analysis["clauses"]

        st.markdown("---")
        st.markdown("#### 2. Contract Risk Assessment Dashboard")

        # KPI Row
        k1, k2, k3, k4, k5 = st.columns(5)
        score_color = (
            "#166534" if score["overall_category"] == "Low Risk"
            else "#92400E" if score["overall_category"] == "Medium Risk"
            else "#991B1B"
        )

        with k1:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Overall Risk Score</div>
                    <div class="kpi-value" style="color:{score_color};">{score['overall_score']} <span style="font-size:1rem;color:#64748B;">/ 100</span></div>
                    <div class="kpi-sub">Screening Index (0–100)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k2:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Risk Category</div>
                    <div style="margin-top:0.35rem;">{render_risk_badge(score['overall_category'])}</div>
                    <div class="kpi-sub" style="margin-top:0.55rem;">{score['present_count']} Present &bull; {score['missing_count']} Missing</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k3:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Clauses Reviewed</div>
                    <div class="kpi-value">{score['clauses_reviewed']}</div>
                    <div class="kpi-sub">Standard NDA Categories</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k4:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">High-Risk Findings</div>
                    <div class="kpi-value" style="color:#991B1B;">{score['high_risk_count']}</div>
                    <div class="kpi-sub">Missing or severe deviation</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with k5:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">Medium / Low Risk</div>
                    <div class="kpi-value">{score['medium_risk_count']} <span style="font-size:1rem;color:#64748B;">Med</span> / {score['low_risk_count']} <span style="font-size:1rem;color:#64748B;">Low</span></div>
                    <div class="kpi-sub">{score['needs_review_count']} need closer review</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

        # Executive Summary & Top Review Priorities
        sum_col, prio_col = st.columns([1.35, 1.0], gap="large")
        with sum_col:
            st.markdown(
                f"""
                <div class="section-card">
                    <div class="section-card-title">Executive Summary</div>
                    <p style="margin:0; line-height:1.6; font-size:0.95rem; color:#1E293B;">
                        {analysis['executive_summary']}
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with prio_col:
            priorities_html = "".join(
                f"<li style='margin-bottom:0.4rem; line-height:1.45;'>{item}</li>"
                for item in analysis.get("top_review_priorities", [])
            )
            st.markdown(
                f"""
                <div class="section-card">
                    <div class="section-card-title">Recommended Review Priorities</div>
                    <ol style="margin:0; padding-left:1.2rem; font-size:0.92rem; color:#1E293B;">
                        {priorities_html}
                    </ol>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with st.expander("View Transparent Risk Scoring Formula & Methodology"):
            st.write(score["formula_explanation"])
            st.markdown(
                """
                - **Low Risk (10 base pts):** Clause addresses the expected baseline topic with no major red flags.
                - **Medium Risk (50 base pts):** Clause exists but contains ambiguous, narrow, or slightly unusual terms.
                - **High Risk (90 base pts):** Clause is missing entirely or contains a major deviation (such as perpetual duration or one-sided liability).
                """
            )

        # Structured Analysis Tabs
        tab_clauses, tab_missing, tab_text, tab_report = st.tabs([
            "Clause-by-Clause Comparison",
            f"Missing & High-Risk Items ({score['high_risk_count'] + score['missing_count']})",
            "Extracted PDF Text",
            "Downloadable Reports",
        ])

        # TAB 1: Clause-by-Clause Comparison
        with tab_clauses:
            f_col1, f_col2 = st.columns(2)
            with f_col1:
                status_filter = st.selectbox(
                    "Filter by Comparison Status",
                    options=["All Statuses", "Missing / Not Detected", "Needs Review", "Present"],
                )
            with f_col2:
                risk_filter = st.selectbox(
                    "Filter by Risk Level",
                    options=["All Risk Levels", "High Risk", "Medium Risk", "Low Risk"],
                )

            filtered_clauses = [
                c for c in clauses
                if (status_filter == "All Statuses" or c["status"] == status_filter)
                and (risk_filter == "All Risk Levels" or c["risk_level"] == risk_filter)
            ]

            # Compact overview table
            summary_rows = [
                {
                    "ID": c["clause_id"],
                    "Clause Category": c["clause_name"],
                    "Comparison Result": c["status"],
                    "Risk Level": c["risk_level"],
                }
                for c in filtered_clauses
            ]
            if summary_rows:
                st.dataframe(summary_rows, use_container_width=True, hide_index=True)
            else:
                st.info("No clauses match the selected filter criteria.")

            st.markdown("##### Detailed Clause Findings")
            for c in filtered_clauses:
                header_label = f"{c['clause_id']}. {c['clause_name']}  —  {c['status']}  ({c['risk_level']})"
                expand_by_default = c["risk_level"] in {"High Risk", "Medium Risk"}
                with st.expander(header_label, expanded=expand_by_default):
                    st.markdown(
                        f"{render_status_badge(c['status'])} &nbsp; {render_risk_badge(c['risk_level'])}",
                        unsafe_allow_html=True,
                    )
                    st.markdown("**Extracted Contract Wording / Evidence:**")
                    st.markdown(
                        f'<div class="evidence-quote">{c["extracted_evidence"]}</div>',
                        unsafe_allow_html=True,
                    )
                    d1, d2 = st.columns(2)
                    with d1:
                        st.markdown("**Standard Reference Baseline:**")
                        st.write(c["standard_baseline"])
                        st.markdown("**Comparison & Difference Explanation:**")
                        st.write(c["difference_explanation"])
                    with d2:
                        st.markdown("**Potential Implication:**")
                        st.write(c["potential_implication"])
                        st.markdown("**Suggested Action for Review:**")
                        st.write(c["suggested_action"])

        # TAB 2: Missing & High-Risk Items
        with tab_missing:
            missing_clauses = [c for c in clauses if c["status"] == "Missing / Not Detected"]
            elevated_clauses = [
                c for c in clauses
                if c["risk_level"] in {"High Risk", "Medium Risk"} and c["status"] != "Missing / Not Detected"
            ]

            st.markdown("##### Missing Standard Clauses")
            if missing_clauses:
                for mc in missing_clauses:
                    st.markdown(
                        f"""
                        <div class="section-card" style="border-left:4px solid #991B1B;">
                            <strong>{mc['clause_id']}. {mc['clause_name']}</strong> &nbsp; {render_risk_badge(mc['risk_level'])}
                            <p style="margin:0.45rem 0 0.3rem 0; font-size:0.92rem;"><strong>Baseline Requirement:</strong> {mc['standard_baseline']}</p>
                            <p style="margin:0; font-size:0.92rem; color:#991B1B;"><strong>Recommended Action:</strong> {mc['suggested_action']}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.success("All 10 standard NDA clause categories were detected in the uploaded contract.")

            st.markdown("##### Present Clauses Flagged for Closer Review")
            if elevated_clauses:
                for ec in elevated_clauses:
                    border_hex = "#991B1B" if ec["risk_level"] == "High Risk" else "#B45309"
                    st.markdown(
                        f"""
                        <div class="section-card" style="border-left:4px solid {border_hex};">
                            <strong>{ec['clause_id']}. {ec['clause_name']}</strong> &nbsp; {render_status_badge(ec['status'])} &nbsp; {render_risk_badge(ec['risk_level'])}
                            <p style="margin:0.45rem 0 0.3rem 0; font-size:0.92rem;"><strong>Finding:</strong> {ec['difference_explanation']}</p>
                            <p style="margin:0; font-size:0.92rem;"><strong>Suggested Action:</strong> {ec['suggested_action']}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No present clauses were flagged with elevated deviations.")

        # TAB 3: Extracted PDF Text
        with tab_text:
            st.caption(
                f"Extracted using PyMuPDF (fitz) from '{ext_res['filename']}' — "
                f"{ext_res['page_count']} page(s), {ext_res['word_count']:,} words, {ext_res['char_count']:,} characters."
            )
            view_mode = st.radio(
                "Text Display Format",
                options=["Combined Document Text", "Page-by-Page Breakdown"],
                horizontal=True,
            )
            if view_mode == "Combined Document Text":
                st.text_area(
                    "Extracted Contract Text",
                    value=ext_res["full_text"],
                    height=420,
                    label_visibility="collapsed",
                )
            else:
                for page in ext_res["pages"]:
                    title = f"Page {page['page_number']} ({page['word_count']} words)"
                    with st.expander(title, expanded=(page["page_number"] == 1)):
                        if page["is_empty"]:
                            st.warning("This page contained no extractable text.")
                        else:
                            st.text(page["text"])

        # TAB 4: Downloadable Reports
        with tab_report:
            md_report = generate_markdown_report(analysis, ext_res)
            json_report = generate_json_report(analysis, ext_res)
            base_stem = os.path.splitext(ext_res["filename"])[0]

            st.markdown("##### Export Analysis Results")
            st.write(
                "Download the structured contract analysis report in Markdown (`.md`) for readable documentation "
                "or JSON (`.json`) for structured data inspection."
            )

            dl1, dl2, dl3 = st.columns([1, 1, 1.2])
            with dl1:
                st.download_button(
                    label="Download Markdown Report (.md)",
                    data=md_report,
                    file_name=f"{base_stem}_risk_report.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
            with dl2:
                st.download_button(
                    label="Download JSON Report (.json)",
                    data=json_report,
                    file_name=f"{base_stem}_risk_report.json",
                    mime="application/json",
                    use_container_width=True,
                )
            with dl3:
                if st.button("Save Copy to Local reports/ Folder", use_container_width=True):
                    saved_md, saved_json = save_report_files(md_report, json_report, ext_res["filename"])
                    st.success(f"Saved to `{saved_md}` and `{saved_json}`")

            with st.expander("Preview Markdown Report", expanded=True):
                st.markdown(md_report)

    # Persistent Footer Disclaimer
    st.markdown(
        """
        <div class="disclaimer-box">
            <strong>Academic &amp; Preliminary Screening Disclaimer:</strong>
            This application is developed as a college academic project to assist preliminary NDA review.
            It uses an educational reference baseline and does not provide formal legal advice or replace
            consultation with a qualified legal professional.
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
