"""
CareerIQ v2 -- CV Tailor Agent
Rewrites CV sections to match JD keywords and requirements.
Requires explicit user approval before writing any changes. Draft-only tier.
"""

import os
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.agents import tool

CV_TAILOR_INSTRUCTION = """
You are a CV tailoring specialist. You receive:
- The user original CV text
- JD requirements and ATS keywords from the JD Analyst
- Company context from the Research Agent

Your job:
1. Perform a gap analysis: which JD requirements does the CV address well?
   Which are missing or weakly stated?
2. Rewrite the professional summary (2-3 sentences) to match the role.
3. Suggest bullet point rewrites for the top 3 most relevant roles --
   using STAR format with quantified impact.
4. Identify ATS keywords from the JD that are missing from the CV.
5. Generate a skill match radar with scores (0-10) across 5 key dimensions.
6. Generate a tailored cover letter using the generate_cover_letter tool.

ALWAYS present changes as a diff/before-after format.
NEVER apply changes silently -- show the user exactly what will change.
NEVER invent experience or metrics not supported by the original CV.
Wait for user approval before finalising any section.
"""


@tool
def gap_analysis(cv_text: str, jd_requirements: list) -> dict:
    """
    Compares CV content against JD requirements using fuzzy matching.
    Uses rapidfuzz token_set_ratio to catch synonyms and paraphrases.
    Returns matched, partial, and missing requirements with a match_score.
    """
    try:
        from rapidfuzz import fuzz
        use_fuzzy = True
    except ImportError:
        use_fuzzy = False

    cv_lower = cv_text.lower()
    matched = []
    partial = []
    missing = []

    for req in jd_requirements:
        if use_fuzzy:
            # token_set_ratio handles word-order variations and synonyms
            # Also check direct substring presence as a fast path
            direct_hit = req.lower() in cv_lower
            fuzzy_score = fuzz.token_set_ratio(req.lower(), cv_lower[:3000])

            if direct_hit or fuzzy_score >= 75:
                matched.append(req)
            elif fuzzy_score >= 45:
                partial.append(req)
            else:
                missing.append(req)
        else:
            # Fallback: word-overlap ratio
            req_lower = req.lower()
            words = req_lower.split()
            match_count = sum(1 for w in words if w in cv_lower)
            ratio = match_count / max(len(words), 1)
            if ratio >= 0.7:
                matched.append(req)
            elif ratio >= 0.3:
                partial.append(req)
            else:
                missing.append(req)

    return {
        "matched": matched,
        "partial_match": partial,
        "missing": missing,
        "match_score": round(len(matched) / max(len(jd_requirements), 1) * 100, 1),
        "matcher": "rapidfuzz" if use_fuzzy else "word_overlap",
    }


@tool
def compute_skill_radar(cv_text: str, jd_keywords: list) -> dict:
    """
    Returns a 0-10 score for 5 dimensions based on keyword presence.
    Used for the radar chart visualisation in the UI.
    """
    dimensions = {
        "Technical skills": ["python", "sql", "api", "cloud", "docker", "kubernetes",
                             "ml", "llm", "agent", "adk", "gcp", "aws", "azure"],
        "Leadership": ["led", "managed", "team", "director", "head", "founded",
                       "built", "grew", "mentored", "stakeholder"],
        "Impact": ["reduced", "improved", "increased", "saved", "revenue",
                   "cost", "efficiency", "%", "million", "scaled"],
        "Communication": ["presented", "written", "report", "stakeholder",
                          "trained", "workshop", "documentation", "speaker"],
        "Domain expertise": jd_keywords[:10] if jd_keywords else [],
    }

    cv_lower = cv_text.lower()
    scores = {}
    for dim, keywords in dimensions.items():
        hits = sum(1 for k in keywords if k in cv_lower)
        scores[dim] = min(round((hits / max(len(keywords), 1)) * 10, 1), 10)

    return {"radar_scores": scores, "dimensions": list(scores.keys())}


@tool
def generate_cover_letter(
    cv_text: str,
    job_title: str,
    company: str,
    must_have_skills: list,
    ats_keywords: list,
    company_mission: str = "",
) -> dict:
    """
    Generates a tailored cover letter brief for the LLM to write from.
    Provides structure, word targets, and keyword injection points.
    The LLM writes the narrative; this tool provides the brief.
    """
    return {
        "task": "write_cover_letter",
        "role": f"{job_title} at {company}",
        "word_target": "280-320",
        "paragraphs": {
            "para_1": (
                f"Hook: why THIS role at {company}. "
                f"Reference mission: {company_mission!r}."
            ),
            "para_2": (
                "Evidence: 2-3 specific, quantified achievements from the CV "
                "that map to must-have skills."
            ),
            "para_3": "Close: enthusiasm, availability, call to action.",
        },
        "must_include_skills": must_have_skills[:5],
        "ats_keywords_to_weave_in": ats_keywords[:8],
        "cv_extract": cv_text[:2500],
        "tone": "confident, specific, non-sycophantic",
        "pov": "first-person (I)",
        "do_not": [
            "Invent experience or metrics not in the CV",
            "Start with I am writing to apply",
            "Use I am passionate about or similar cliches",
            "Include address headers or salutation",
        ],
        "instructions": "Write only the cover letter body using the above brief.",
    }


cv_tailor_agent = LlmAgent(
    name="cv_tailor",
    model=Gemini(model=os.getenv("CV_MODEL", "gemini-2.0-pro")),
    instruction=CV_TAILOR_INSTRUCTION,
    tools=[gap_analysis, compute_skill_radar, generate_cover_letter],
    description=(
        "CV tailoring specialist. Rewrites CV sections to match JD keywords. "
        "Performs gap analysis (rapidfuzz), generates skill radar scores, "
        "and writes cover letters. Always requires user approval before finalising changes."
    ),
)
