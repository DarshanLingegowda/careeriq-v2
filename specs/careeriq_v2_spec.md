# CareerIQ v2 — Spec-Driven Development Specification
# Format: Markdown + YAML hybrid (Day 5 SDD pattern)
# Version: 1.0.0

## Overview

CareerIQ v2 is a multi-agent job application intelligence system.
It takes a job URL and CV, and produces a complete, tailored application
package including CV section rewrites, a cover letter, STAR+R interview
stories, company research, and salary benchmarks.

Built on Google ADK with 5 specialist agents, 5 Agent Skills, 1 custom
MCP server, a policy server, and deployed to Cloud Run.

---

## Architecture

```yaml
system:
  name: CareerIQ v2
  runtime: Google ADK
  model_default: gemini-2.0-flash
  model_complex: gemini-2.0-pro
  mcp_servers:
    - name: cv-store
      path: mcp/cv_store_server.py
      transport: stdio
  agent_skills:
    - jd-parser
    - cv-optimizer
    - star-story-gen
    - mock-interview
    - salary-bench
  security:
    policy_server: security/policy_server.py
    pii_masking: true
    audit_logging: true
  deployment:
    platform: Cloud Run
    port: 8080
    min_instances: 0
    max_instances: 3
```

---

## BDD Scenarios

### Feature: JD Analysis

```gherkin
Scenario: User provides a job URL
  Given the user has pasted a job URL into the input field
  When the orchestrator delegates to the JD Analyst agent
  Then the system should extract job_title, company, must_have_skills,
       ats_keywords, and seniority level
  And the results should be stored in session state as jd_requirements
  And the raw JD text should NOT appear in any agent response

Scenario: JD URL is inaccessible
  Given the user provides a URL that returns a 403 or timeout error
  When the JD Analyst attempts to fetch the page
  Then the system should return an error message with suggested alternatives
  And should ask the user to paste the JD text manually
```

### Feature: CV Gap Analysis

```gherkin
Scenario: CV matches most JD requirements
  Given a CV is stored in the cv-store MCP server
  And jd_requirements are available in session state
  When the CV Tailor agent runs gap_analysis
  Then the system should return matched, partial, and missing requirement lists
  And compute a match_score percentage
  And generate radar chart scores across 5 dimensions

Scenario: CV is missing critical ATS keywords
  Given gap_analysis returns 3+ missing must_have_skills
  When the CV Tailor presents recommendations
  Then it should show a before/after diff for each suggested change
  And must NOT apply any changes without explicit user approval
  And must NOT invent experience not present in the original CV
```

### Feature: Security — Tool call gating

```gherkin
Scenario: User-role tool call — read-only tool
  Given the user has role "user" in a "production" environment
  When the agent calls "get_cv_sections"
  Then the policy server should approve the call (structural check passes)
  And the semantic check should confirm no PII in arguments
  And the tool should execute

Scenario: Action-allowed tool — store_cv without approval
  Given the agent wants to call "store_cv"
  And user_approved is false or missing
  When the policy server evaluates the call
  Then the call should be blocked
  And the agent should ask the user for explicit confirmation
  And log the blocked attempt to the audit trail

Scenario: PII detected in tool arguments
  Given an agent constructs arguments containing an email address
  When the semantic gating layer evaluates the call
  Then the call should be blocked with reason "PII detected: email_address"
  And the agent should strip the PII and retry with masked values
```

### Feature: Salary benchmarking

```gherkin
Scenario: User asks for salary range for a UK senior role
  Given the user has provided a target role, company, location "London UK", seniority "senior"
  When the Salary Agent calls get_salary_data
  Then the system should return base_salary min/median/max in GBP
  And bonus percentage estimate
  And negotiation talking points citing named sources
  And all figures should be marked [estimated] if not from live API

Scenario: User has a specific offer to evaluate
  Given the user provides an offer amount
  When generate_negotiation_brief is called with current_offer set
  Then the system should compare offer to market median
  And flag if offer is below market by more than 10%
  And provide opening ask, target, and walk-away floor
```

---

## Output Schema

```yaml
output_package:
  tailored_summary: string          # 2-3 sentence professional summary
  bullet_rewrites:                  # list of before/after pairs
    - role: string
      original: string
      rewritten: string
  cover_letter: string              # ~300 word cover letter
  star_stories:                     # list of 5 STAR+R stories
    - competency: string
      predicted_question: string
      story: string                 # 150-200 words
  company_brief:
    mission: string
    recent_news: string
    tech_stack: list
    culture_signals: list
    red_flags: list
  salary_benchmark:
    currency: string
    base_min: int
    base_median: int
    base_max: int
    bonus_pct: int
    negotiation_strategy:
      opening_ask: string
      target: string
      walk_away: string
      talking_points: list
  radar_scores:
    Technical skills: float
    Leadership: float
    Impact: float
    Communication: float
    Domain expertise: float
  gap_analysis:
    matched: list
    partial: list
    missing: list
    match_score: float
```

---

## Deployment

```bash
# Local development
cp .env.example .env
# Edit .env with your keys
pip install -r requirements.txt
python mcp/cv_store_server.py &   # Start MCP server
streamlit run ui/app.py           # Start UI

# Cloud Run deployment
gcloud builds submit --tag gcr.io/$PROJECT_ID/careeriq-v2
gcloud run deploy careeriq-v2 \
  --image gcr.io/$PROJECT_ID/careeriq-v2 \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_CLOUD_PROJECT=$PROJECT_ID
```
