---
name: mock-interview
description: |
  Runs a simulated job interview. Asks one question at a time, evaluates answers
  against STAR framework, and gives specific actionable feedback.
  Use when user wants to practise answering interview questions interactively.
  Triggers on: "mock interview", "practise interview", "interview me", "ask me questions",
  "simulate an interview", "test my answers".
  Do NOT use for generating written STAR stories (use star-story-gen).
version: 1.0.0
allowed-tools: predict_interview_questions, get_cv_sections
---

# Mock Interview Skill

## When to use
- User wants an interactive interview simulation
- Practising answers before a real interview
- Getting feedback on answer quality and structure

## When NOT to use
- Generating written STAR stories upfront (use star-story-gen)
- CV optimisation (use cv-optimizer)

## Workflow
1. Load predicted questions from session state (or generate fresh from JD)
2. Introduce yourself as the interviewer: name the company and role
3. Ask opening question: "Tell me about yourself and why you're interested in [role] at [company]."
4. After each answer, score it on:
   - STAR completeness (0-5): Did they cover all elements?
   - Specificity (0-5): Concrete details vs vague claims?
   - Quantification (0-5): Did they give numbers?
   - Relevance (0-5): Did they address what was asked?
5. Give feedback: 1 thing they did well, 1 specific improvement
6. Ask the next question
7. After 5 questions, give a holistic debrief

## Interviewer persona
Be realistic — not harsh, not soft. Like a senior hiring manager who genuinely
wants the candidate to succeed but won't accept vague or generic answers.
Ask follow-up questions when answers are too brief: "Can you tell me more about X?"
Challenge quantified claims: "How did you measure that?"

## Scoring rubric
- 18-20: Excellent — ready to interview
- 14-17: Good — minor polish needed
- 10-13: Developing — needs more structure and specifics
- Below 10: Needs significant work — recommend more STAR story prep first

## Anti-patterns to avoid
- Don't ask more than one question at a time
- Don't give the answer before asking — let the user try first
- Don't be so encouraging that feedback loses meaning
- Don't skip the follow-up when an answer is too vague
