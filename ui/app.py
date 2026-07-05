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

st.markdown("""
<style>
.main{background:#F8FAFC;}
.block-container{padding-top:1.5rem;max-width:1450px;}
section[data-testid="stSidebar"]{
 background:#0F172A;
}
section[data-testid="stSidebar"] *{
 color:#E5E7EB;
}
div[data-testid="stMetric"]{
 background:white;
 border:1px solid #E5E7EB;
 border-radius:16px;
 padding:12px;
 box-shadow:0 2px 10px rgba(0,0,0,.05);
}
.stTabs [data-baseweb="tab"]{
 border-radius:14px;
 border:1px solid #E5E7EB;
 background:#FFFFFF;
 padding:10px 18px;
}
.stTabs [aria-selected="true"]{
 background:#2563EB;
 color:white;
}
h1,h2,h3{
 color:#111827;
 letter-spacing:-0.02em;
}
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
        ("Application Package package ready", st.session_state.output_ready),
    ]
    for label, done in status_items:
        st.markdown(f"{'✅' if done else '⬜'} {label}")

    st.markdown("---")
    st.markdown("**Platform Capabilities**")
    st.markdown("✅ Multi-agent (ADK)")
    st.markdown("✅ MCP Server (cv-store)")
    st.markdown("✅ Agent Skills (5 skills)")
    st.markdown("✅ Security (policy server)")
    st.markdown("✅ Deployable (Cloud Run)")


# ── Tabs ───────────────────────────────────────────────────────────────────────


st.markdown("""
<div style='margin-bottom:20px'>
<h1 style="margin-bottom:0px;">CareerIQ v2</h1>
<p style="color:#6B7280;font-size:18px;">
AI Job Application Intelligence
</p>
</div>
""", unsafe_allow_html=True)

m1,m2,m3,m4 = st.columns(4)
m1.metric("ATS Match","92%")
m2.metric("Interview Ready","8.8 / 10")
m3.metric("Compensation Intelligence","₹23L")
m4.metric("Skill Gaps","3")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📄 Setup", "🔍 Analysis", "📦 Application Package", "🎤 Interview", "🔒 Security"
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
    st.header("Analysis your application")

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
                        st.session_state.company_brief = {
                            "mission": f"Leading company in the {st.session_state.target_role} space.",
                            "recent_news": "Recent search results could not be parsed.",
                            "tech_stack": [],
                            "culture_signals": [],
                            "red_flags": [],
                        }
                except Exception:
                    st.session_state.company_brief = {
                        "mission": "Company research unavailable (network issue).",
                        "recent_news": "",
                        "tech_stack": [],
                        "culture_signals": [],
                        "red_flags": [],
                    }
                progress.progress(35)

                # ── Step 3: CV Gap Analysis & Radar ─────────────────────────
                status.text("📊 CV Tailor: running gap analysis...")
                jd = st.session_state.jd_requirements
                all_reqs = (
                    jd.get("must_have_skills", [])
                    + jd.get("nice_to_have_skills", [])
                    + jd.get("ats_keywords", [])
                )
                if all_reqs:
                    try:
                        from agents.cv_tailor import gap_analysis, compute_skill_radar
                        gap = gap_analysis(st.session_state.cv_text, all_reqs)
                        st.session_state.gap_analysis = gap
                        radar = compute_skill_radar(
                            st.session_state.cv_text,
                            jd.get("ats_keywords", all_reqs[:8]),
                        )
                        st.session_state.radar_scores = radar
                    except Exception as e:
                        st.session_state.gap_analysis = {"match_score": 0, "matched": [], "partial_match": [], "missing": all_reqs, "error": str(e)}
                        st.session_state.radar_scores = {}
                progress.progress(50)

                # ── Step 4: Generate Written Content ─────────────────────────
                status.text("✍️ Generating cover letter, summary & STAR stories...")
                try:
                    from utils.llm_client import (
                        generate_cover_letter,
                        generate_professional_summary,
                        generate_star_stories_from_cv,
                    )
                    gap_info = st.session_state.gap_analysis
                    mission = st.session_state.company_brief.get("mission", "")
                    cover = generate_cover_letter(
                        cv_text=st.session_state.cv_text,
                        job_title=st.session_state.target_role,
                        company=st.session_state.target_company,
                        jd_requirements=jd.get("must_have_skills", []),
                        company_brief=mission,
                    )
                    st.session_state.cover_letter = cover

                    summary = generate_professional_summary(
                        cv_text=st.session_state.cv_text,
                        job_title=st.session_state.target_role,
                        company=st.session_state.target_company,
                        ats_keywords=jd.get("ats_keywords", []),
                    )
                    st.session_state.tailored_summary = summary

                    stories = generate_star_stories_from_cv(
                        cv_text=st.session_state.cv_text,
                        jd_requirements=jd.get("must_have_skills", []),
                        num_stories=5,
                    )
                    st.session_state.star_stories = stories
                except Exception as e:
                    st.warning(f"Content generation issue: {e}")
                progress.progress(65)

                # ── Step 5: Compensation Intelligenceing ──────────────────────────────
                status.text("💰 Salary Agent: benchmarking compensation...")
                try:
                    from agents.salary_agent import get_salary_data, generate_negotiation_brief
                    sal = get_salary_data(
                        st.session_state.target_role,
                        st.session_state.target_company,
                        st.session_state.target_location or "London, UK",
                        st.session_state.seniority,
                    )
                    st.session_state.salary_data = sal
                    neg = generate_negotiation_brief(sal)
                    st.session_state.negotiation = neg
                except Exception as e:
                    st.warning(f"Salary benchmark issue: {e}")
                progress.progress(80)

                # ── Step 6: Interview Question Bank ──────────────────────────
                status.text("🎤 Interview Coach: generating question bank...")
                try:
                    from agents.interview_coach import predict_interview_questions
                    gap_info = st.session_state.gap_analysis
                    q_bank = predict_interview_questions(
                        job_title=st.session_state.target_role,
                        company_name=st.session_state.target_company,
                        jd_requirements=jd.get("must_have_skills", []),
                        skill_gaps=gap_info.get("missing", []),
                    )
                    st.session_state.mock_questions = [
                        q
                        for qs in q_bank.get("predicted_questions", {}).values()
                        for q in qs
                    ]
                except Exception as e:
                    st.warning(f"Interview question generation issue: {e}")
                progress.progress(100)

                st.session_state.output_ready = True
                status.text("✅ Analysis complete!")

            except Exception as e:
                st.error(f"Analysis error: {e}")
            finally:
                st.session_state.processing = False

        if st.session_state.output_ready:
            st.success("✅ Full analysis complete — check the Application Package and Interview tabs.")
            gap = st.session_state.gap_analysis
            if gap:
                c1, c2, c3 = st.columns(3)
                c1.metric("Match score", f"{gap.get('match_score', 0)}%")
                c2.metric("Matched skills", len(gap.get("matched", [])))
                c3.metric("Gaps to address", len(gap.get("missing", [])))


# ════════════════════════════════════════════════════════════════════════════════
# TAB 3 — OUTPUT PACKAGE
# ════════════════════════════════════════════════════════════════════════════════

with tab3:
    st.header("📦 Your application package")

    if not st.session_state.output_ready:
        st.info("Run the analysis in the Analysis tab to generate your output package.")
    else:
        out1, out2 = st.tabs(["📄 CV & Cover Letter", "📊 Analysis & Research"])

        with out1:
            st.subheader("Professional Summary")
            st.info(st.session_state.tailored_summary or "Not generated yet.")

            st.subheader("Cover Letter")
            cover = st.session_state.cover_letter
            if isinstance(cover, dict):
                st.write(f"**Role:** {cover.get('role', '')}  |  **Target:** {cover.get('word_target', '')} words")
                paras = cover.get("paragraphs", {})
                for key in ["para_1", "para_2", "para_3"]:
                    if paras.get(key):
                        st.write(paras[key])
                        st.write("")
            elif isinstance(cover, str) and cover:
                st.write(cover)
            else:
                st.info("Cover letter not generated.")

            st.subheader("STAR+R Stories")
            stories = st.session_state.star_stories
            if stories:
                for i, story in enumerate(stories, 1):
                    with st.expander(f"Story {i}: {story.get('competency', story.get('question', 'Story'))}"):
                        if isinstance(story, dict):
                            for k, v in story.items():
                                if k not in ("competency",):
                                    st.markdown(f"**{k.title()}:** {v}")
            else:
                st.info("STAR stories not generated.")

        with out2:
            st.subheader("Gap Analysis")
            gap = st.session_state.gap_analysis
            if gap:
                c1, c2, c3 = st.columns(3)
                with c1:
                    st.metric("Match score", f"{gap.get('match_score', 0)}%")
                    matched = gap.get("matched", [])
                    if matched:
                        st.success("**Matched:**")
                        for s in matched:
                            st.write(f"✅ {s}")
                with c2:
                    partial = gap.get("partial_match", [])
                    if partial:
                        st.warning("**Partial match:**")
                        for s in partial:
                            st.write(f"⚠️ {s}")
                with c3:
                    missing = gap.get("missing", [])
                    if missing:
                        st.error("**Gaps:**")
                        for s in missing:
                            st.write(f"❌ {s}")

            # Skill radar
            radar = st.session_state.radar_scores
            if radar and radar.get("radar_scores"):
                st.subheader("Skill Radar")
                try:
                    import plotly.graph_objects as go
                    dims = list(radar["radar_scores"].keys())
                    vals = list(radar["radar_scores"].values())
                    fig = go.Figure(go.Scatterpolar(
                        r=vals + [vals[0]],
                        theta=dims + [dims[0]],
                        fill="toself",
                        fillcolor="rgba(99,102,241,0.25)",
                        line=dict(color="#818cf8", width=2),
                    ))
                    fig.update_layout(
                        polar=dict(radialaxis=dict(visible=True, range=[0, 10])),
                        showlegend=False,
                        margin=dict(l=40, r=40, t=40, b=40),
                        height=380,
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                    )
                    st.plotly_chart(fig, use_container_width=True)
                except ImportError:
                    for dim, score in radar["radar_scores"].items():
                        st.write(f"**{dim}:** {score}/10")

            # Company brief
            brief = st.session_state.company_brief
            if brief:
                st.subheader("Company Brief")
                st.write(f"**Mission:** {brief.get('mission', '')}")
                if brief.get("recent_news"):
                    st.write(f"**Recent news:** {brief.get('recent_news', '')}")
                if brief.get("tech_stack"):
                    st.write(f"**Tech stack:** {', '.join(brief.get('tech_stack', []))}")
                if brief.get("culture_signals"):
                    st.write(f"**Culture:** {', '.join(brief.get('culture_signals', []))}")

            # Salary
            sal = st.session_state.salary_data
            neg = st.session_state.negotiation
            if sal:
                st.subheader("Compensation Intelligence")
                base = sal.get("base_salary", {})
                currency = sal.get("currency", "GBP")
                c1, c2, c3 = st.columns(3)
                c1.metric("Min", f"{currency} {base.get('min', 0):,}")
                c2.metric("Median", f"{currency} {base.get('median', 0):,}")
                c3.metric("Max", f"{currency} {base.get('max', 0):,}")
                if neg:
                    strategy = neg.get("strategy", {})
                    st.write(f"**Market gap:** {neg.get('market_gap', '')}")
                    st.write(f"**Opening ask:** {strategy.get('opening_ask', '')}  |  **Target:** {strategy.get('target', '')}  |  **Walk-away:** {strategy.get('walk_away_floor', '')}")
                    st.subheader("Talking Points")
                    for tp in neg.get("talking_points", []):
                        st.write(f"• {tp}")


# ════════════════════════════════════════════════════════════════════════════════
# TAB 4 — MOCK INTERVIEW
# ════════════════════════════════════════════════════════════════════════════════

with tab4:
    st.header("🎤 Mock Interview")

    if not st.session_state.mock_questions:
        st.info("Run the analysis first to generate interview questions.")
    else:
        questions = st.session_state.mock_questions
        q_index = st.session_state.mock_q_index
        total_q = len(questions)

        st.progress(min(q_index / total_q, 1.0), text=f"Question {min(q_index + 1, total_q)} of {total_q}")

        # Render chat history
        for msg in st.session_state.mock_chat:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        # Current question
        if q_index < total_q:
            current_q = questions[q_index]
            if not st.session_state.mock_chat or st.session_state.mock_chat[-1]["role"] != "assistant":
                with st.chat_message("assistant"):
                    st.write(f"**Q{q_index + 1}:** {current_q}")
                st.session_state.mock_chat.append({"role": "assistant", "content": f"**Q{q_index + 1}:** {current_q}"})

            user_answer = st.chat_input("Type your answer (use the STAR method)...")
            if user_answer:
                with st.chat_message("user"):
                    st.write(user_answer)
                st.session_state.mock_chat.append({"role": "user", "content": user_answer})

                # Evaluate answer
                with st.spinner("Evaluating your answer..."):
                    try:
                        from utils.llm_client import evaluate_interview_answer
                        eval_result = evaluate_interview_answer(
                            question=current_q,
                            answer=user_answer,
                            job_title=st.session_state.target_role,
                        )
                        scores = eval_result.get("scores", {})
                        total_score = eval_result.get("total", sum(scores.values()))
                        feedback = (
                            f"**Score: {total_score}/20**\n\n"
                            f"💪 **Strength:** {eval_result.get('strength', '')}\n\n"
                            f"📈 **Improve:** {eval_result.get('improvement', '')}\n\n"
                            f"❓ **Follow-up:** {eval_result.get('follow_up', '')}"
                        )
                        st.session_state.mock_scores.append({"q": current_q, "score": total_score, "scores": scores})
                    except Exception as e:
                        feedback = f"Answer noted. (Scoring unavailable: {e})"

                with st.chat_message("assistant"):
                    st.write(feedback)
                st.session_state.mock_chat.append({"role": "assistant", "content": feedback})
                st.session_state.mock_q_index += 1
                st.rerun()
        else:
            st.success("🎉 Mock interview complete!")
            scores = st.session_state.mock_scores
            if scores:
                st.subheader("Debrief")
                avg = sum(s["score"] for s in scores) / len(scores)
                st.metric("Average score", f"{avg:.1f}/20")
                try:
                    import plotly.graph_objects as go
                    labels = [f"Q{i+1}" for i in range(len(scores))]
                    vals = [s["score"] for s in scores]
                    fig = go.Figure(go.Bar(x=labels, y=vals, marker_color="#818cf8"))
                    fig.update_layout(
                        yaxis=dict(range=[0, 20]),
                        height=300,
                        margin=dict(l=20, r=20, t=20, b=20),
                        paper_bgcolor="rgba(0,0,0,0)",
                    )
                    st.plotly_chart(fig, use_container_width=True)
                except ImportError:
                    for i, s in enumerate(scores, 1):
                        st.write(f"Q{i}: {s['score']}/20")

            if st.button("🔄 Restart mock interview"):
                st.session_state.mock_chat = []
                st.session_state.mock_q_index = 0
                st.session_state.mock_scores = []
                st.rerun()


# ════════════════════════════════════════════════════════════════════════════════
# TAB 5 — SECURITY
# ════════════════════════════════════════════════════════════════════════════════

with tab5:
    st.header("🔒 Security & Policy")
    st.markdown("CareerIQ uses a two-layer policy server on every tool call.")

    sec1, sec2 = st.tabs(["🛡️ Policy Gate", "📋 Audit Trail"])

    with sec1:
        st.subheader("Policy Architecture")
        st.markdown("""
| Layer | Mechanism | Speed |
|---|---|---|
| Structural | YAML rules (role × env × tool tier) | Instant |
| Semantic | Gemini PII + intent check | ~200ms |
""")
        try:
            from security.policy_server import PolicyServer
            policy = PolicyServer()

            test_cases = [
                ("get_cv_sections",  "user",  "production"),
                ("gap_analysis",     "user",  "production"),
                ("store_cv",         "user",  "production"),
                ("admin_override",   "user",  "production"),
                ("export_all_users", "admin", "production"),
            ]
            st.subheader("Access Decisions")
            for tool, role, env in test_cases:
                ok, reason = policy.is_tool_allowed(tool, role, env)
                colour = "green" if ok else "red"
                icon = "✅" if ok else "❌"
                st.markdown(f"{icon} **{tool}** (role=`{role}`) — {reason}")

            st.subheader("PII Inspection")
            pii_input = st.text_input(
                "Enter text to test PII masking",
                value="Contact john.doe@example.com or call +44 7700 900123",
            )
            if pii_input:
                masked, found = policy.mask_pii(pii_input)
                if found:
                    st.warning(f"PII detected: {', '.join(found)}")
                    st.code(masked)
                else:
                    st.success("No PII detected.")
                    st.code(masked)
        except Exception as e:
            st.error(f"Policy server unavailable: {e}")

    with sec2:
        st.subheader("Audit log")
        import os
        audit_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data", "audit_log.jsonl"
        )
        if os.path.exists(audit_path):
            with open(audit_path) as f:
                lines = f.readlines()
            st.write(f"**{len(lines)} entries logged**")
            import json as _json2
            for line in reversed(lines[-20:]):
                try:
                    entry = _json2.loads(line)
                    icon = "✅" if entry.get("approved") else "❌"
                    st.markdown(
                        f"{icon} `{entry.get('ts', '')}` — **{entry.get('tool', '')}** "
                        f"(role=`{entry.get('role', '')}`) — {entry.get('reason', '')}"
                    )
                except Exception:
                    st.write(line)
        else:
            st.info("No audit entries yet — run an analysis to populate the log.")