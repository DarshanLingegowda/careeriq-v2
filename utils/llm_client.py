"""
CareerIQ v2 — LLM Client Utility
Thin wrapper around google-genai for direct generation calls from the UI.
Used for: cover letter, STAR stories, professional summary, analysis narrative.
All calls respect the same model env vars as the ADK agents.
"""

import os
from dotenv import load_dotenv

load_dotenv()

_client = None


def _get_client():
    global _client
    if _client is None:
        from google import genai
        api_key = os.getenv("GOOGLE_API_KEY")
        if api_key:
            _client = genai.Client(api_key=api_key)
        else:
            # Vertex AI path
            _client = genai.Client(
                vertexai=True,
                project=os.getenv("GOOGLE_CLOUD_PROJECT", ""),
                location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
            )
    return _client


def generate(prompt: str, model: str | None = None, temperature: float = 0.7) -> str:
    """
    Single-turn generation. Returns the text response.
    Raises on error — callers should catch and display gracefully.
    """
    from google.genai import types

    model = model or os.getenv("ORCHESTRATOR_MODEL", "gemini-2.0-flash")
    client = _get_client()

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=temperature),
    )
    return response.text.strip()


def generate_cover_letter(
    cv_text: str,
    job_title: str,
    company: str,
    jd_requirements: dict,
    company_brief: dict | None = None,
) -> str:
    ats_keywords = jd_requirements.get("ats_keywords", [])
    must_haves = jd_requirements.get("must_have_skills", [])
    mission = (company_brief or {}).get("mission", "")

    prompt = f"""You are an expert career coach. Write a compelling, personalised cover letter.

ROLE: {job_title} at {company}
MUST-HAVE SKILLS FROM JD: {", ".join(must_haves[:6])}
ATS KEYWORDS TO INCLUDE: {", ".join(ats_keywords[:8])}
COMPANY MISSION: {mission or "Not available"}

CV SUMMARY (use this to personalise — do NOT invent experience):
{cv_text[:3000]}

INSTRUCTIONS:
- 3 paragraphs, ~280-320 words total
- Para 1: Hook — why THIS role at THIS company (reference company mission/product if known)
- Para 2: Evidence — 2-3 specific achievements from the CV that map to must-have skills
- Para 3: Close — enthusiasm + call to action
- Natural, confident tone — not sycophantic
- Weave in ATS keywords naturally — don't keyword-stuff
- Use "I" throughout — first-person, active voice
- Do NOT include address headers or "Dear Hiring Manager" boilerplate — start directly

Write only the cover letter body. No preamble, no meta-commentary."""

    return generate(prompt, temperature=0.6)


def generate_professional_summary(
    cv_text: str,
    job_title: str,
    company: str,
    ats_keywords: list,
) -> str:
    prompt = f"""Rewrite this professional summary for a {job_title} role at {company}.

ORIGINAL CV (first ~1500 chars):
{cv_text[:1500]}

ATS KEYWORDS TO WEAVE IN: {", ".join(ats_keywords[:6])}

Write a 2-3 sentence professional summary. It must:
- Open with seniority level + years of relevant experience
- Name 2-3 specific technical skills from the ATS keyword list
- End with the value they bring (what makes them distinctive)
- Be written in third-person (no "I")

Return only the summary text. No labels, no preamble."""

    return generate(prompt, temperature=0.5)


def generate_star_stories_from_cv(
    cv_text: str,
    jd_requirements: dict,
    num_stories: int = 5,
) -> list[dict]:
    """
    Generates STAR+R stories using the LLM directly.
    Returns a list of dicts: {competency, question, story}
    """
    must_haves = jd_requirements.get("must_have_skills", [])
    job_title = jd_requirements.get("job_title", "the role")

    prompt = f"""You are an expert interview coach. Generate {num_stories} STAR+R interview stories.

CV (use ONLY experience present here — never fabricate):
{cv_text[:4000]}

TARGET ROLE REQUIREMENTS: {", ".join(must_haves[:8])}
JOB TITLE: {job_title}

For each story, output a JSON object with these exact keys:
- competency: the behavioural competency this story demonstrates
- question: the most likely interview question this story answers
- story: the full STAR+R story (150-200 words, using "I" not "we", with quantified results)

Format your response as a JSON array of {num_stories} objects.
Each story must cover a DIFFERENT competency.
Draw only from the CV — if there's not enough detail for a story, say so in the story field.

Return only the JSON array. No preamble."""

    import json
    raw = generate(prompt, temperature=0.4)
    # Strip markdown code fences if present
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip().rstrip("```")

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Return a single item indicating parsing failure
        return [{"competency": "Error", "question": "Could not parse", "story": raw}]


def analyse_jd_text(jd_text: str) -> dict:
    """
    Extracts structured JD requirements using Gemini directly.
    Used when the URL fetch succeeds but we need LLM extraction.
    """
    import json

    prompt = f"""Extract structured requirements from this job description.

JOB DESCRIPTION:
{jd_text[:4000]}

Return a JSON object with these exact keys:
{{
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
}}

Copy ATS keywords verbatim from the JD — exact phrases matter for ATS matching.
Return only the JSON object. No preamble."""

    raw = generate(prompt, temperature=0.1)
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip().rstrip("```")

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "job_title": "Unknown",
            "company": "Unknown",
            "seniority": "senior",
            "must_have_skills": [],
            "nice_to_have_skills": [],
            "ats_keywords": [],
            "years_experience": "",
            "responsibilities": [],
            "culture_signals": [],
            "red_flags": [],
        }


def evaluate_interview_answer(
    question: str,
    answer: str,
    job_title: str,
) -> dict:
    """
    Scores a mock interview answer on 4 dimensions.
    Returns scores + feedback dict.
    """
    import json

    prompt = f"""You are a senior hiring manager for a {job_title} role.
Evaluate this interview answer strictly but fairly.

QUESTION: {question}
CANDIDATE ANSWER: {answer}

Score on 4 dimensions (0-5 each):
1. STAR completeness: did they cover Situation, Task, Action, Result?
2. Specificity: concrete details vs vague claims?
3. Quantification: did they give numbers, %, scale, time?
4. Relevance: did they directly address what was asked?

Return a JSON object:
{{
  "star_score": <0-5>,
  "specificity_score": <0-5>,
  "quantification_score": <0-5>,
  "relevance_score": <0-5>,
  "total": <0-20>,
  "rating": "Excellent|Good|Developing|Needs work",
  "strength": "<one specific thing they did well>",
  "improvement": "<one specific, actionable improvement>",
  "follow_up": "<a natural follow-up question the interviewer would ask>"
}}

Return only the JSON. No preamble."""

    raw = generate(prompt, temperature=0.3)
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip().rstrip("```")

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "star_score": 0, "specificity_score": 0, "quantification_score": 0,
            "relevance_score": 0, "total": 0, "rating": "Error",
            "strength": "Could not parse response",
            "improvement": raw[:200],
            "follow_up": "Can you tell me more?",
        }
