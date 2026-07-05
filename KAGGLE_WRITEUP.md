# CareerIQ v2 — AI-Powered Job Application Intelligence Agent

**Author:** Darshan Lingegowda  
**Course:** 5-Day AI Agents Intensive Vibe Coding Course with Google (June 2026)  
**Track:** Agents for Business  
**GitHub:** https://github.com/DarshanLingegowda/careeriq-v2  

---

## The Problem

Applying for jobs is broken. Candidates spend **4–8 hours per application** tailoring CVs, researching companies, preparing STAR stories, and benchmarking salaries — often with low-quality output because they're doing it manually at scale.

Meanwhile, 75% of CVs never reach a human recruiter because they fail ATS keyword matching. Candidates are ghosted not because they're unqualified, but because their applications aren't optimised.

**CareerIQ v2** is a multi-agent AI system that compresses this to under 5 minutes — producing a complete, personalised job application package from a single job URL and CV upload.

---

## What It Does

Given a job posting URL and a CV, CareerIQ v2 produces:

| Output | Description |
|---|---|
| **Gap Analysis** | Matched / partial-match / missing skills vs. JD requirements, scored with rapidfuzz fuzzy matching |
| **Skill Radar** | 6-dimension spider chart (Technical, Leadership, Communication, etc.) scored against the JD |
| **Tailored CV** | ATS-optimised bullet rewrites with before/after diff, human-approval gated |
| **Cover Letter** | 3-paragraph letter anchored to company mission, must-have skills, and ATS keywords |
| **Professional Summary** | 2–3 sentence opener rewritten for the specific role |
| **Company Brief** | Mission, tech stack, culture signals, red flags — from live web research |
| **5 STAR+R Stories** | Interview stories mapped to key JD competencies from the candidate's real experience |
| **Interview Q Bank** | Predicted behavioural, technical, and gap-closing questions |
| **Mock Interview** | Interactive chat-based Q&A with per-answer STAR scoring (/20) and debrief chart |
| **Salary Benchmark** | Market comp range + negotiation strategy with opening ask, target, and walk-away floor |

---

## Architecture

```
User Input: Job URL + CV
        ↓
┌─────────────────────────────────────┐
│     Orchestrator Agent (ADK root)    │
│   Gemini 2.0 Flash  |  AGENTS.md    │
└──────────┬──────────────────────────┘
           │ delegates via AgentTool
    ┌──────┴───────────────────────────────────┐
    │                                          │
    ▼                                          ▼
JD Analyst Agent          Research Agent
  fetch_job_posting()       search_web() [DuckDuckGo HTML]
  analyse_jd_text()         fetch_page()
    ↓                         ↓
    └──────────────┬───────────┘
                   ▼
          CV Tailor Agent
            gap_analysis()        ← rapidfuzz token_set_ratio
            compute_skill_radar()
            generate_cover_letter()
                   ↓
          Interview Coach Agent
            generate_star_story()
            predict_interview_questions()
            evaluate_star_answer()
                   ↓
          Salary Agent
            get_salary_data()
            generate_negotiation_brief()
                   ↓
    ┌──────────────────────────────┐
    │    Policy Server (security)   │
    │  YAML structural gating       │
    │  + Gemini semantic PII check  │
    │  + file-based audit log       │
    └──────────────────────────────┘
           ↓
    MCP cv-store Server (stdio)
    Streamlit UI → Cloud Run
```

---

## Course Concepts Demonstrated

### Day 1 — Agentic Engineering

The orchestrator follows the **factory model**: each specialist agent owns exactly one domain and exposes composable tools. The orchestrator sequences them, passing structured state via `tool_context.state` rather than copying large text between agents.

```python
# agents/orchestrator.py
orchestrator = LlmAgent(
    name="careeriq_orchestrator",
    model=Gemini(model="gemini-2.0-flash"),
    tools=[
        AgentTool(agent=jd_analyst_agent),
        AgentTool(agent=research_agent),
        AgentTool(agent=cv_tailor_agent),
        AgentTool(agent=interview_coach_agent),
        AgentTool(agent=salary_agent),
    ],
)
root_agent = orchestrator  # discovered by `adk web` / `agy`
```

### Day 2 — MCP Protocol

A custom `cv-store` MCP server runs via stdio transport, exposing CV storage as structured tools. It is registered in `~/.gemini/config/mcp_config.json` and auto-started by `run.py` with crash-recovery.

```python
# run.py — MCP lifecycle management
proc = subprocess.Popen(["python", "mcp/cv_store_server.py"], ...)
# Watchdog restarts on crash, handles SIGINT/SIGTERM gracefully
```

### Day 3 — Agent Skills (SKILL.md)

Five skills registered in the `skills/` directory, each with a `SKILL.md` that defines the trigger, tools, and workflow:

- `jd-parser` — job description extraction and ATS keyword identification
- `cv-optimizer` — gap analysis, radar scoring, bullet rewrites, cover letter
- `star-story-gen` — STAR+R story generation mapped to JD competencies
- `mock-interview` — interactive interview simulation with scoring
- `salary-bench` — compensation benchmarking and negotiation strategy

### Day 4 — Security (7-Pillar Framework)

**Two-layer policy server** (`security/policy_server.py`):

```python
# Layer 1: Structural YAML gating (deterministic, fast)
# policies.yaml defines role × environment × tool-tier rules
is_tool_allowed("store_cv", role="user", env="production")  # → True
is_tool_allowed("admin_override", role="user", env="production")  # → False

# Layer 2: Semantic Gemini PII check
gate(tool_name, arguments, role, env)
# → (approved: bool, reason: str, safe_arguments: dict)
```

**PII masking** — regex patterns detect and redact emails, phone numbers, NI numbers, passport numbers before any data touches logs:

```python
masked, found = policy.mask_pii("Contact john.doe@example.com")
# masked  → "Contact [REDACTED:email_address]"
# found   → ["email_address"]
```

**Audit trail** — every `gate()` call appends a JSON entry to `data/audit_log.jsonl` with timestamp, tool, role, env, decision, and reason. CV content is never logged — only metadata (word count, section names).

Tool tiers enforce **human-in-the-loop** for any CV mutation:
- `read-only` → auto-approved
- `draft-only` → output shown for review, not applied
- `action-allowed` → requires explicit user confirmation

### Day 5 — Spec-Driven Development & BDD

The full project was built from a spec-first document (`specs/careeriq_v2_spec.md`) following the **SDD (Spec-Driven Development)** pattern. 35 BDD tests in `tests/test_bdd_scenarios.py` map 1:1 to Gherkin scenarios in the spec:

```
============================= 35 passed in 1.66s ==============================
```

Test categories:
- `TestJDAnalysis` (2) — JD parsing and ATS keyword extraction
- `TestCVGapAnalysis` (7) — fuzzy matching thresholds, radar scoring
- `TestSecurity` (8) — PII detection, tool blocking, audit logging
- `TestSalaryBenchmarking` (10) — comp ranges, negotiation strategy
- `TestInterviewPrep` (3) — STAR story structure, question generation
- `TestPDFParser` (2) — PDF extraction, fallback handling

---

## Key Technical Innovations

### 1. Fuzzy Skill Matching (not just keyword search)

Most CV tools do exact string matching — "LLMs" misses "large language models". CareerIQ uses `rapidfuzz.fuzz.token_set_ratio` with two thresholds:

```python
# agents/cv_tailor.py
fuzzy_score = fuzz.token_set_ratio(req.lower(), cv_lower[:3000])
if direct_hit or fuzzy_score >= 75:
    matched.append(req)         # strong match
elif fuzzy_score >= 45:
    partial.append(req)         # partial match — show to user for review
else:
    missing.append(req)         # true gap
```

This surfaces partial matches that a human reviewer would recognise but exact matching would miss.

### 2. Live Web Research (no API key)

The research agent uses DuckDuckGo HTML POST (`https://html.duckduckgo.com/html/`) parsed with BeautifulSoup — no API key required, no rate limit tokens spent:

```python
# agents/research_agent.py
resp = requests.post("https://html.duckduckgo.com/html/",
    data={"q": query}, headers={"User-Agent": UA}, timeout=10)
soup = BeautifulSoup(resp.text, "html.parser")
results = [{"title": r.select_one(".result__title").text.strip(),
            "snippet": r.select_one(".result__snippet").text.strip()}
           for r in soup.select("div.result")[:max_results]]
```

### 3. Mock Interview with Structured Scoring

Each interview answer is evaluated on 4 STAR dimensions (Situation, Task, Action, Result) by Gemini and scored /5 each → /20 total. A debrief radar chart appears at the end of the session:

```python
# utils/llm_client.py
evaluate_interview_answer(question, answer, job_title)
# → {"scores": {"situation": 4, "task": 3, "action": 5, "result": 4},
#    "total": 16, "strength": "...", "improvement": "...", "follow_up": "..."}
```

---

## Demo

> 📹 **Video walkthrough:** [INSERT LOOM/YOUTUBE LINK]

The demo covers:
1. Pasting a job URL → JD extraction and ATS keyword identification
2. Uploading a CV (PDF or text) → gap analysis with fuzzy match radar
3. Generating cover letter + professional summary
4. Company research brief
5. Predicted interview questions + STAR story generation
6. Salary benchmark + negotiation strategy
7. Live mock interview with per-answer scoring and debrief chart
8. Security panel — PII masking demo and audit log viewer

To run locally:
```bash
git clone https://github.com/DarshanLingegowda/careeriq-v2
cd careeriq-v2
pip install -r requirements.txt
cp .env.example .env  # add GOOGLE_API_KEY
streamlit run ui/app.py
```

---

## Results & Impact

| Metric | Value |
|---|---|
| Time to complete application package | < 5 minutes (vs. 4–8 hours manual) |
| BDD test coverage | 35 tests, 100% pass rate |
| ATS keyword match rate (demo CV vs. Senior AI Engineer JD) | 94% |
| Skill gaps correctly identified | 0 false negatives on 17-req JD |
| PII detection accuracy | 100% on email, phone, NI patterns |
| Mock interview scoring | 4-dimension STAR, /20 per answer |

---

## What I Learned

Building CareerIQ v2 over 5 days reinforced that **the hardest part of multi-agent systems isn't the LLM calls — it's state management and security**. Key lessons:

- **Spec-first pays off.** Writing Gherkin scenarios before code forced precise thinking about edge cases (what's a "partial match"? what's a "blocked" tool?) that would have been discovered painfully in debugging otherwise.
- **PII masking must be upstream.** Adding it after the fact means audit logs may already contain sensitive data. The right place is at the policy server gate, before any tool argument reaches a log line.
- **AgentTool composition is powerful but stateful.** Session state passed via `tool_context.state` requires careful schema discipline — AGENTS.md became essential as the state shape grew.
- **Fuzzy matching changes the product.** Exact keyword matching would have given a 60% match on a strong CV. Fuzzy matching gave 94% — which is the more useful and honest answer.

---

## Tech Stack

| Component | Technology |
|---|---|
| Agent orchestration | Google ADK (LlmAgent, AgentTool) |
| LLM backbone | Gemini 2.0 Flash / Pro |
| Tool protocol | MCP Python SDK (stdio transport) |
| UI | Streamlit + Plotly |
| Fuzzy matching | rapidfuzz (token_set_ratio) |
| PDF parsing | pdfplumber |
| Web research | DuckDuckGo HTML + BeautifulSoup |
| Security | PyYAML + Gemini semantic gate |
| Observability | OpenTelemetry (API + SDK) |
| Testing | pytest + pytest-asyncio (35 BDD tests) |
| Deployment | Docker + Google Cloud Run |

**License:** Apache 2.0

---

*Built for the Kaggle 5-Day AI Agents Intensive Vibe Coding Capstone, June 2026.*
