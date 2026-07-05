---
name: cv-optimizer
description: |
  Tailors CV sections to match job description keywords and requirements.
  Performs gap analysis (rapidfuzz fuzzy matching), rewrites bullet points in STAR format,
  generates a tailored cover letter, and computes a 5-dimension skill radar.
  Use when user wants to tailor their CV, rewrite bullet points, generate a cover letter,
  or improve ATS match score.
  Triggers on: "tailor my CV", "rewrite my resume", "ATS score", "keyword match",
  "improve my bullet points", "does my CV match", "write a cover letter", "cover letter".
  Do NOT use for interview prep, salary research, or JD parsing.
version: 2.0.0
allowed-tools: gap_analysis, compute_skill_radar, generate_cover_letter, get_cv_sections
---

# CV Optimizer Skill

## When to use
- User wants to tailor their CV for a specific role
- Performing keyword gap analysis between CV and JD
- Rewriting bullet points in STAR format
- Computing skill match radar scores
- Generating a tailored cover letter (~300 words)

## When NOT to use
- Parsing the job description (use jd-parser first)
- Generating STAR+R interview stories (use star-story-gen)
- Salary research (use salary-bench)

## Workflow
1. Retrieve CV sections from cv-store MCP server
2. Load JD requirements from session state (`jd_requirements`)
3. Run `gap_analysis` tool -- uses rapidfuzz token_set_ratio for fuzzy matching
   - Catches synonyms: "agentic AI" matches "AI agents", etc.
   - Returns matched / partial / missing + match_score %
4. Run `compute_skill_radar` -- scores 5 dimensions (0-10):
   - Technical skills, Leadership, Impact, Communication, Domain expertise
5. Rewrite professional summary (2-3 sentences, role-specific)
6. Suggest bullet point rewrites for top 3 most relevant roles:
   - Lead with strong action verb
   - Include specific technology/method
   - Quantify result (%, £/$, time saved, scale)
7. Call `generate_cover_letter` to create a 280-320 word cover letter:
   - Para 1: Hook -- why THIS role at THIS company
   - Para 2: Evidence -- 2-3 achievements from CV mapping to must-have skills
   - Para 3: Close -- enthusiasm + call to action
8. Present ALL changes as before/after diff -- NEVER apply silently
9. Wait for explicit user approval before storing tailored version

## Output format
- Gap analysis table (matched / partial / missing + match_score %)
- Radar chart scores (JSON for UI rendering)
- Rewritten summary (before | after)
- Bullet rewrites (before | after, one per bullet)
- ATS keywords to add (list)
- Cover letter (full text, ~300 words)

## Anti-patterns to avoid
- NEVER invent metrics or experience not in the original CV
- NEVER apply changes without showing the diff first
- NEVER include the full CV text in a response -- reference sections by name
- Don't rewrite every bullet -- focus on the top 3 most relevant roles only
- Don't keyword-stuff the cover letter -- weave keywords in naturally
