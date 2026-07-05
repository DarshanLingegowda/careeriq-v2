# CareerIQ v2 — Agent Configuration

## Stack
- Runtime: Google Agent Development Kit (ADK)
- Model: gemini-2.0-flash (default), gemini-2.0-pro (complex tasks)
- MCP: custom cv-store server + web search + web fetch
- Deployment: Cloud Run + Vertex AI Agent Engine
- UI: Streamlit

## Conventions
- All agents must use snake_case for tool names
- Always load skills dynamically — never embed full skill bodies in system prompts
- Every tool call must pass through the policy server before execution
- PII (email addresses, phone numbers, salary figures) must be masked in logs
- Use structured JSON outputs between agents — never pass raw LLM text

## Hard Rules
- NEVER include API keys or secrets in code — use environment variables only
- NEVER log full CV content — log only metadata (word count, section names)
- NEVER call external APIs without policy server approval
- NEVER modify files outside /workspace — sandboxed execution only

## Agent Roles
- orchestrator: routes tasks, assembles final output, manages session state
- jd_analyst: parses job descriptions only — no CV access
- research_agent: web research only — no CV access
- cv_tailor: CV modification — requires user approval before writing
- interview_coach: generates STAR+R stories and mock Q&A
- salary_agent: compensation benchmarking — read-only external data

## Skill Library
Skills live in skills/ and .agent/skills/. The orchestrator loads skill
metadata at startup. Full skill bodies load only when triggered.

## Session State Schema
```json
{
  "job_url": "string",
  "job_title": "string",
  "company_name": "string",
  "location": "string",
  "seniority": "junior|mid|senior|staff|principal|director",
  "cv_text": "string",
  "jd_requirements": {
    "must_have_skills": [],
    "nice_to_have_skills": [],
    "ats_keywords": [],
    "responsibilities": [],
    "culture_signals": [],
    "red_flags": []
  },
  "gap_analysis": {
    "matched": [],
    "partial_match": [],
    "missing": [],
    "match_score": 0.0,
    "matcher": "rapidfuzz|word_overlap"
  },
  "radar_scores": {
    "Technical skills": 0.0,
    "Leadership": 0.0,
    "Impact": 0.0,
    "Communication": 0.0,
    "Domain expertise": 0.0
  },
  "skill_gaps": [],
  "tailored_summary": "string",
  "tailored_cv": "string",
  "cover_letter": "string",
  "star_stories": [],
  "salary_range": {
    "currency": "string",
    "base_min": 0,
    "base_median": 0,
    "base_max": 0,
    "bonus_pct": 0
  },
  "negotiation_strategy": {
    "opening_ask": "string",
    "target": "string",
    "walk_away_floor": "string"
  },
  "company_brief": {
    "mission": "string",
    "recent_news": "string",
    "tech_stack": [],
    "culture_signals": [],
    "red_flags": []
  }
}
```
