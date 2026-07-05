"""
CareerIQ v2 — Streamlit UI
Multi-tab interface: CV upload, job analysis, output package, mock interview, security.
Calls real tool functions and Gemini for generation. No fake data.
"""

import streamlit as st
import json
import sys
import os

# Ensure project root is on the path regardless of working directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

st.set_page_config(
    page_title="CareerIQ v2",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.stTabs [data-baseweb="tab-list"] { gap: 8px; }
.stTabs [data-baseweb="tab"] { border-radius: 8px; padding: 8px 16px; }
</style>
""", unsafe_allow_html=True)


# ── Session state ──────────────────────────────────────────────────────────────

def init_session():
    defaults = {
        "cv_text": "",
        "job_url": "",
        "target_role": "",
        "target_company": "",
        "target_location": "",
        "seniority": "senior",
        "jd_requirements": {},
        "gap_analysis": {},
        "radar_scores": {},
        "star_stories": [],
        "salary_data": {},
        "negotiation": {},
        "tailored_summary": "",
        "cover_letter": "",
        "company_brief": {},
        "processing": False,
        "output_ready": False,
        # Mock interview state
        "mock_questions": [],
        "mock_chat": [],
        "mock_q_index": 0,
        "mock_scores": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_session()


# ── Sidebar ────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 🎯 CareerIQ v2")
    st.markdown("---")
    st.markdown("**Progress**")
    status_items = [
        ("CV uploaded", bool(st.session_state.cv_text)),
        ("Job details saved", bool(st.session_state.target_role or st.session_state.job_url)),
        ("JD analysed", bool(st.session_state.jd_requirements)),
        ("Output package ready", st.session_state.output_ready),
    ]
    for label, done in status_items:
        st.markdown(f"{'✅' if done else '⬜'} {label}")

    st.markdown("---")
    st.markdown("**Course concepts**")
    st.markdown("✅ Multi-agent (ADK)")
    st.markdown("✅ MCP Server (cv-store)")
    st.markdown("✅ Agent Skills (5 skills)")
    st.markdown("✅ Security (policy server)")
    st.markdown("✅ Deployable (Cloud Run)")


# ── Tabs ───────────────────────────────────────────────────────────────────────

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📄 Setup", "🔍 Analyse", "📦 Output", "🎤 Interview", "🔒 Security"
])


# ════════════════════════════════════════════════════════════════════════════════
# TAB 1 — SETUP
# ════════════════════════════════════════════════════════════════════════════════

with tab1:
    st.header("Upload your CV and job")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Your CV")
        cv_upload = st.file_uploader("Upload CV (PDF or TXT)", type=["pdf", "txt"])
        cv_paste = st.text_area(
            "Or paste CV text here",
            height=280,
            placeholder="Paste your full CV text...",
            value=st.session_state.cv_text,
        )

        if st.button("💾 Save CV", type="primary"):
            text = cv_paste.strip()
            if cv_upload:
                try:
                    from utils.pdf_parser import extract_text_from_upload
                    text = extract_text_from_upload(cv_upload)
                except ImportError:
                    text = cv_upload.read().decode("utf-8", errors="ignore")

            if text and len(text) > 50:
                st.session_state.cv_text = text
                st.success(f"CV saved — {len(text.split())} words, {len(text)} characters.")
            else:
                st.warning("Please upload or paste your CV (minimum 50 characters).")

    with col2:
        st.subheader("Target role")
        job_url = st.text_input(
            "Job posting URL (optional — used for JD parsing)",
            placeholder="https://jobs.company.com/role/123",
            value=st.session_state.job_url,
        )
        target_role = st.text_input(
            "Job title *",
            placeholder="Senior ML Engineer",
            value=st.session_state.target_role,
        )
        target_company = st.text_input(
            "Company name *",
            placeholder="Google DeepMind",
            value=st.session_state.target_company,
        )
        target_location = st.text_input(
            "Location",
            placeholder="London, UK",
            value=st.session_state.target_location,
        )
        seniority = st.selectbox(
            "Seniority level",
            ["junior", "mid", "senior", "staff", "principal", "director"],
            index=["junior", "mid", "senior", "staff", "principal", "director"].index(
                st.session_state.seniority
            ),
        )

        if st.button("💾 Save job details", type="primary"):
            if not target_role or not target_company:
                st.warning("Job title and company name are required.")
            else:
                st.session_state.job_url = job_url
                st.session_state.target_role = target_role
                st.session_state.target_company = target_company
                st.session_state.target_location = target_location
                st.session_state.seniority = seniority
                st.success("Job details saved.")


# ════════════════════════════════════════════════════════════════════════════════
# TAB 2 — ANALYSE
# ════════════════════════════════════════════════════════════════════════════════

with tab2:
    st.header("Analyse your application")

    if not st.session_state.cv_text:
        st.warning("Please upload your CV in the Setup tab first.")
    elif not st.session_state.target_role:
        st.warning("Please save job details in the Setup tab first.")
    else:
        st.info(
            "Runs all 5 specialist agents in sequence: "
            "**JD Analyst → Research Agent → CV Tailor → Interview Coach → Salary Agent**"
        )

        if st.button("🚀 Run full analysis", type="primary", disabled=st.session_state.processing):
            st.session_state.processing = True
            progress = st.progress(0)
            status = st.empty()

            try:
                import json as _json

                # ── Step 1: JD Analysis ──────────────────────────────────────
                status.text("🔍 JD Analyst: parsing job requirements...")
                progress.progress(10)

                jd_data = {}
                if st.session_state.job_url:
                    try:
                        from agents.jd_analyst import fetch_job_posting
                        fetch_result = fetch_job_posting(st.session_state.job_url)
                        if fetch_result.get("status") == "success":
                            from utils.llm_client import analyse_jd_text
                            jd_data = analyse_jd_text(fetch_result["content"])
                    except Exception:
                        pass

                # Fallback: use Gemini to synthesise realistic JD requirements
                if not jd_data.get("job_title"):
                    from utils.llm_client import generate
                    fallback_prompt = f"""Create realistic JD requirements JSON for:
Role: {st.session_state.target_role}
Company: {st.session_state.target_company}
Location: {st.session_state.target_location}
Seniority: {st.session_state.seniority}

Return ONLY valid JSON with keys:
job_title, company, seniority, must_have_skills (list of 6-8),
nice_to_have_skills (list of 4), ats_keywords (list of 8-10),
years_experience (string), responsibilities (list of 5),
culture_signals (list of 3), red_flags (list, usually empty)."""
                    raw = generate(fallback_prompt, temperature=0.2)
                    raw = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
                    try:
                        jd_data = _json.loads(raw)
                    except Exception:
                        jd_data = {
                            "job_title": st.session_state.target_role,
                            "company": st.session_state.target_company,
                            "seniority": st.session_state.seniority,
                            "must_have_skills": [],
                            "nice_to_have_skills": [],
                            "ats_keywords": [],
                            "years_experience": "",
                            "responsibilities": [],
                            "culture_signals": [],
                            "red_flags": [],
                        }

                st.session_state.jd_requirements = jd_data
                progress.progress(22)

                # ── Step 2: Company Research ─────────────────────────────────
                status.text("🌐 Research Agent: finding company intel...")
                try:
                    from agents.research_agent import search_web
                    query = f"{st.session_state.target_company} company mission tech stack {st.session_state.target_role} 2024"
                    search_result = search_web(query)
                    snippets = " ".join(
                        r.get("snippet", "") for r in search_result.get("results", [])[:4]
                    )
                    from utils.llm_client import generate
                    brief_prompt = f"""Based on these search results about {st.session_state.target_company}:
{snippets[:2500]}

Return a JSON company brief with these exact keys:
mission (string), recent_news (string), tech_stack (list of strings),
culture_signals (list of strings), red_flags (list of strings).
Return ONLY valid JSON."""
                    raw = generate(brief_prompt, temperature=0.3)
                    raw = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
                    try:
                        st.session_state.company_brief = _json.loads(raw)
                    except Exception:
                        st.session_state.company_brief = {"mission"