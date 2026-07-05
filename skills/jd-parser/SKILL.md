---
name: jd-parser
description: |
  Extracts structured requirements from job descriptions and identifies ATS keywords.
  Use when the user provides a job URL, job posting text, or asks to analyse a role.
  Triggers on: "parse this job", "what are the requirements", "analyse this JD",
  "what skills do they want", "job description".
  Do NOT use for CV editing, salary research, or interview preparation.
version: 1.0.0
allowed-tools: fetch_job_posting, parse_jd_structure, search_web
---

# JD Parser Skill

## When to use
- User provides a job URL or pastes job description text
- User asks what skills or requirements are needed for a role
- Orchestrator needs structured JD data before CV tailoring

## When NOT to use
- CV editing or rewriting (use cv-optimizer skill)
- Salary research (use salary-bench skill)
- Company culture research beyond what's in the JD

## Workflow
1. Fetch the job posting if a URL is provided
2. Extract structured data: title, company, must-have skills, nice-to-have skills
3. Identify exact ATS keyword phrases (copy verbatim from JD)
4. Flag seniority level signals (years experience, scope of ownership)
5. Return structured JSON — never freeform prose
6. Store results in session state as `jd_requirements`

## Output format
```json
{
  "job_title": "",
  "company": "",
  "seniority": "junior|mid|senior|staff|principal|director",
  "must_have_skills": [],
  "nice_to_have_skills": [],
  "ats_keywords": [],
  "years_experience": "",
  "responsibilities": [],
  "culture_signals": [],
  "red_flags": []
}
```

## Anti-patterns to avoid
- Don't paraphrase ATS keywords — copy exact phrases from the JD
- Don't infer requirements not stated in the posting
- Don't include salary data — that's the salary-bench skill
