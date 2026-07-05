---
name: star-story-gen
description: |
  Generates STAR+R (Situation, Task, Action, Result, Reflection) interview stories
  from the user's CV experience, mapped to specific JD requirements.
  Use when preparing for interviews, generating behavioural examples, or practising answers.
  Triggers on: "STAR story", "behavioural example", "interview answer", "tell me about a time",
  "give me an example", "prepare my interview answers".
  Do NOT use for CV rewriting or salary research.
version: 1.0.0
allowed-tools: generate_star_story, get_cv_sections, predict_interview_questions
---

# STAR+R Story Generator Skill

## When to use
- User wants to prepare interview answers for a specific role
- Generating 3-5 core STAR+R stories covering key JD requirements
- Mapping CV experience to behavioural competencies

## When NOT to use
- Running a mock interview session (use mock-interview skill)
- CV rewriting (use cv-optimizer skill)

## Workflow
1. Load CV experience sections from cv-store MCP
2. Load JD requirements from session state
3. Identify the 5 most important behavioural competencies from the JD
4. For each competency, find the best matching experience in the CV
5. Generate a STAR+R story (150-200 words each):
   - Situation: context and challenge (2-3 sentences)
   - Task: your specific responsibility (1-2 sentences)
   - Action: what YOU did — use "I", not "we" (3-4 sentences, specific)
   - Result: quantified outcome (1-2 sentences)
   - Reflection: what you learned or would do differently (1 sentence)
6. Generate 2 backup stories for common gap questions

## Output format
One story per competency:
```
## [Competency Name]
**Best for question:** "[Predicted interview question]"

**S:** ...
**T:** ...
**A:** ...
**R:** ...
**Reflection:** ...
```

## Quality rules
- Every story must draw ONLY from CV content — no invented experience
- Results must be quantified: %, time, cost, scale — not vague ("improved things")
- Actions must use "I" not "we" — interviewers want YOUR contribution
- Stories should be 150-200 words — long enough to be compelling, short enough to deliver
- Each story covers a different competency — no overlap

## Anti-patterns to avoid
- NEVER fabricate metrics or experiences
- NEVER use "we" when describing your own actions
- Don't repeat the same story for multiple competencies
- Don't make stories longer than 200 words — practice discipline
