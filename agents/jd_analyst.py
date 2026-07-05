"""
CareerIQ v2 — JD Analyst Agent
Fetches and parses job descriptions. Extracts role requirements,
must-have skills, ATS keywords, and seniority signals.
No CV access — reads job postings only.
"""

import os
import httpx
from bs4 import BeautifulSoup
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.agents import tool

JD_ANALYST_INSTRUCTION = """
You are a specialist job description analyst. When given a job URL or raw JD text:

1. Fetch the page content if a URL is provided.
2. Extract and structure:
   - Job title and seniority level
   - Company name and team
   - Must-have technical skills (hard requirements)
   - Nice-to-have skills
   - ATS keywords (exact phrases from the JD)
   - Years of experience required
   - Key responsibilities (top 5)
   - Culture signals (values, ways of working)
3. Return a structured JSON object — never freeform prose.

Be precise. Copy exact keyword phrases from the JD for ATS matching.
Flag any red flags (unrealistic requirements, vague role definition).
"""


@tool
def fetch_job_posting(url: str) -> dict:
    """Fetches a job posting page and returns cleaned text content."""
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; CareerIQ/2.0)"}
        response = httpx.get(url, headers=headers, timeout=15, follow_redirects=True)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
        lines = [l.strip() for l in text.splitlines() if len(l.strip()) > 20]
        return {
            "status": "success",
            "url": url,
            "content": "\n".join(lines[:300]),
            "char_count": len(text),
        }
    except Exception as e:
        return {"status": "error", "url": url, "error": str(e)}


@tool
def parse_jd_structure(jd_text: str) -> dict:
    """Structures raw JD text into a canonical schema for downstream agents."""
    return {
        "status": "ready_for_llm_extraction",
        "raw_text": jd_text[:4000],
        "instructions": (
            "Extract: title, company, must_have_skills[], nice_to_have_skills[], "
            "ats_keywords[], years_experience, responsibilities[], culture_signals[], "
            "red_flags[]"
        ),
    }


jd_analyst_agent = LlmAgent(
    name="jd_analyst",
    model=Gemini(model=os.getenv("ORCHESTRATOR_MODEL", "gemini-2.0-flash")),
    instruction=JD_ANALYST_INSTRUCTION,
    tools=[fetch_job_posting, parse_jd_structure],
    description=(
        "Fetches and parses job descriptions. Extracts ATS keywords, "
        "skill requirements, and role context. Use when given a job URL or JD text."
    ),
)
