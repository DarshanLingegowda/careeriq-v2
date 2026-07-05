# CareerIQ v2

**AI-powered job application intelligence agent** — built for the Kaggle 5-Day AI Agents
Intensive Vibe Coding Course Capstone (June 2026).

## What it does

CareerIQ v2 takes a job URL and your CV, then produces a complete application package:

- **CV tailoring** — rewrites sections to match JD keywords and ATS requirements
- **Gap analysis** — identifies missing skills with a visual radar chart
- **STAR+R stories** — generates 5 interview stories from your real experience
- **Company research** — mission, tech stack, culture signals, red flags
- **Salary benchmarks** — market range, total comp breakdown, negotiation script
- **Mock interviews** — interactive Q&A with structured feedback

## Architecture

```
User input (job URL + CV)
        ↓
Orchestrator Agent (ADK root)
        ↓ delegates to
┌───────────────────────────────────────────┐
│  JD Analyst  │ Research │ CV Tailor       │
│  Interview   │ Coach    │ Salary Agent    │
└───────────────────────────────────────────┘
        ↓ all tool calls gated by
Policy Server (structural + semantic gating)
        ↓
Output Package → Streamlit UI → Cloud Run
```

**Course concepts demonstrated:**

| Concept | Implementation |
|---|---|
| Multi-agent system (ADK) | Orchestrator + 5 specialist agents |
| MCP Server | Custom `cv-store` MCP server (stdio) |
| Agent Skills | 5 SKILL.md files (jd-parser, cv-optimizer, star-story-gen, mock-interview, salary-bench) |
| Security | Policy server: structural YAML gating + semantic Gemini PII check |
| Deployability | Dockerfile + Cloud Run deployment |
| Antigravity | Full flow demonstrated in video via `agy` |

## Setup

### Prerequisites
- Python 3.11+
- Google Cloud project with Vertex AI enabled
- Google AI Studio API key (`GOOGLE_API_KEY`)
- Antigravity CLI (`agy`) installed

### Local development

```bash
git clone https://github.com/DarshanLingegowda/careeriq-v2
cd careeriq-v2

cp .env.example .env
# Edit .env — add your GOOGLE_API_KEY and GOOGLE_CLOUD_PROJECT

pip install -r requirements.txt

# Start MCP server (in a separate terminal)
python mcp/cv_store_server.py

# Start UI
streamlit run ui/app.py
# Opens at http://localhost:8501
```

### MCP server config

Add to `~/.gemini/config/mcp_config.json`:

```json
{
  "mcpServers": {
    "careeriq-cv-store": {
      "command": "python",
      "args": ["mcp/cv_store_server.py"],
      "cwd": "/path/to/careeriq-v2"
    }
  }
}
```

### Cloud Run deployment

```bash
export PROJECT_ID=your-gcp-project-id
export REGION=us-central1

gcloud auth login
gcloud config set project $PROJECT_ID

# Build and deploy
gcloud builds submit --tag gcr.io/$PROJECT_ID/careeriq-v2
gcloud run deploy careeriq-v2 \
  --image gcr.io/$PROJECT_ID/careeriq-v2 \
  --platform managed \
  --region $REGION \
  --allow-unauthenticated \
  --memory 1Gi \
  --set-env-vars GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=$REGION
```

## Project structure

```
careeriq-v2/
├── agents/
│   ├── orchestrator.py       # ADK root agent
│   ├── jd_analyst.py         # Job description parser
│   ├── research_agent.py     # Company + market research
│   ├── cv_tailor.py          # CV gap analysis + rewriting
│   ├── interview_coach.py    # STAR+R + mock interview
│   └── salary_agent.py       # Compensation benchmarking
├── skills/
│   ├── jd-parser/SKILL.md
│   ├── cv-optimizer/SKILL.md
│   ├── star-story-gen/SKILL.md
│   ├── mock-interview/SKILL.md
│   └── salary-bench/SKILL.md
├── mcp/
│   └── cv_store_server.py    # Custom MCP server (CV storage)
├── security/
│   ├── policy_server.py      # Structural + semantic gating
│   └── policies.yaml         # YAML policy rules
├── ui/
│   └── app.py                # Streamlit UI
├── specs/
│   └── careeriq_v2_spec.md   # BDD specification (SDD pattern)
├── data/                     # CV store (gitignored)
├── AGENTS.md                 # Agent configuration
├── .env.example              # Environment variable template
├── Dockerfile                # Cloud Run deployment
├── requirements.txt
└── README.md
```

## Security

All tool calls pass through a two-layer policy server before execution:

1. **Structural gating** — deterministic YAML rules (role × environment × tool tier)
2. **Semantic gating** — Gemini checks for PII, intent alignment, and policy violations

Tool tiers:
- `read-only` — safe, no approval needed
- `draft-only` — presents output for human review before use
- `action-allowed` — requires explicit user approval (e.g. writing CV changes)

CV content is never logged. Only metadata (word count, section names) appears in traces.

## Capstone track

**Agents for Business** — CareerIQ addresses a real business problem (hiring and job seeking)
with measurable value: reduced application time, higher ATS match rates, better
interview preparation.

## Tech stack

- Google ADK (agent orchestration)
- Gemini 2.0 Flash / Pro (LLM)
- MCP Python SDK (tool protocol)
- Streamlit (UI)
- Plotly (radar chart)
- Google Cloud Run (deployment)
- OpenTelemetry (observability)
- FastAPI (optional REST API layer)

## Acknowledgements

Built using concepts from the 5-Day AI Agents Intensive Vibe Coding Course with Google (June 2026):
- Day 1: Agentic engineering spectrum, factory model, harness
- Day 2: MCP protocol, A2A, tool interoperability
- Day 3: Agent Skills, progressive disclosure, token economics
- Day 4: Security 7-pillar framework, evaluation dimensions
- Day 5: Spec-driven development, BDD, Zero-Trust development
