"""
CareerIQ v2 -- Research Agent
Web research specialist. Finds company intel, recent news,
culture signals, and team context. No CV access.
"""

import os
import httpx
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.agents import tool

RESEARCH_INSTRUCTION = """
You are a company research specialist for job applications. When given a
company name and role title:

1. Research the company: mission, products, recent news, funding/scale.
2. Find the specific team or department if mentioned.
3. Surface recent company achievements to reference in a cover letter.
4. Find salary signals from public sources (Glassdoor, Levels.fyi, LinkedIn).
5. Identify the companys tech stack from job postings and engineering blogs.
6. Note any red flags (layoffs, leadership changes, poor reviews).

Return a structured brief -- no freeform prose.
Cite sources for every claim. Mark unverified info as [unverified].
"""


@tool
def search_web(query: str, max_results: int = 5) -> dict:
    """
    Searches the web via DuckDuckGo HTML (no API key needed).
    Falls back to a structured placeholder if the request fails.
    """
    try:
        from bs4 import BeautifulSoup

        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; CareerIQ/2.0; +https://careeriq.app)",
            "Accept-Language": "en-US,en;q=0.9",
        }
        resp = httpx.post(
            "https://html.duckduckgo.com/html/",
            data={"q": query},
            headers=headers,
            timeout=12,
        )
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")
        results = []
        for r in soup.find_all("div", class_="result", limit=max_results):
            title_el = r.find("a", class_="result__a")
            snippet_el = r.find("a", class_="result__snippet")
            if title_el:
                results.append({
                    "title": title_el.get_text(strip=True),
                    "url": title_el.get("href", ""),
                    "snippet": snippet_el.get_text(strip=True) if snippet_el else "",
                })

        if not results:
            raise ValueError("No results parsed from DuckDuckGo HTML")

        return {"status": "success", "query": query, "results": results}

    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "query": query,
            "fallback_instruction": (
                f"Web search failed for {query!r}. "
                "Use your training knowledge, clearly marking it as [unverified from training data]."
            ),
        }


@tool
def fetch_page(url: str) -> dict:
    """Fetches a web page and returns clean text. Used for company pages and blogs."""
    try:
        from bs4 import BeautifulSoup
        headers = {"User-Agent": "Mozilla/5.0 (compatible; CareerIQ/2.0)"}
        resp = httpx.get(url, headers=headers, timeout=15, follow_redirects=True)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        text = soup.get_text(separator=" ", strip=True)
        return {"status": "success", "url": url, "content": text[:3000]}
    except Exception as e:
        return {"status": "error", "url": url, "error": str(e)}


research_agent = LlmAgent(
    name="research_agent",
    model=Gemini(model=os.getenv("ORCHESTRATOR_MODEL", "gemini-2.0-flash")),
    instruction=RESEARCH_INSTRUCTION,
    tools=[search_web, fetch_page],
    description=(
        "Web research specialist. Provides company intel, culture signals, "
        "tech stack, and salary data for a given company and role. "
        "Use after JD analysis."
    ),
)
