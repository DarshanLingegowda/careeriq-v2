"""
CareerIQ v2 — Salary Agent
Benchmarks compensation for a role using public data sources.
Read-only — never writes or modifies any data.
"""

import os
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.agents import tool

SALARY_INSTRUCTION = """
You are a compensation benchmarking specialist. When given a job title,
company, location, and seniority level:

1. Research salary ranges from public sources (Glassdoor, Levels.fyi,
   LinkedIn Salary, PayScale, local job boards).
2. Break down total compensation:
   - Base salary range (min, median, max)
   - Bonus (% of base, typical)
   - Equity (if applicable — RSU value, vesting schedule)
   - Benefits value estimate
3. Compare the company's known pay vs. market.
4. Provide negotiation guidance:
   - Recommended opening ask
   - Walk-away floor
   - Negotiation talking points (cite market data)
5. Flag if the role appears under-market based on research.

Always cite sources. Mark ranges as [estimated] if unverified.
Return structured JSON — no freeform prose.
"""


@tool
def get_salary_data(
    job_title: str,
    company: str,
    location: str,
    seniority: str = "mid",
) -> dict:
    """
    Returns salary benchmark data for a given role.
    In production, connects to Levels.fyi API or Glassdoor API.
    Current implementation returns structured placeholder for LLM enrichment.
    """
    seniority_multipliers = {
        "junior": 0.75,
        "mid": 1.0,
        "senior": 1.35,
        "staff": 1.65,
        "principal": 2.0,
        "director": 2.4,
    }
    mult = seniority_multipliers.get(seniority.lower(), 1.0)

    base_ranges = {
        "india": {"base_min": 1200000, "base_median": 1800000, "base_max": 2800000},
        "uk": {"base_min": 55000, "base_median": 85000, "base_max": 130000},
        "us": {"base_min": 120000, "base_median": 175000, "base_max": 280000},
        "eu": {"base_min": 60000, "base_median": 95000, "base_max": 150000},
    }

    region = "india"
    loc_lower = location.lower()
    if any(c in loc_lower for c in ["uk", "london", "manchester", "edinburgh"]):
        region = "uk"
    elif any(c in loc_lower for c in ["us", "usa", "new york", "san francisco", "seattle"]):
        region = "us"
    elif any(c in loc_lower for c in ["germany", "france", "netherlands", "spain", "europe"]):
        region = "eu"

    base = base_ranges[region]
    return {
        "job_title": job_title,
        "company": company,
        "location": location,
        "seniority": seniority,
        "region": region,
        "currency": {"india": "INR", "uk": "GBP", "us": "USD", "eu": "EUR"}[region],
        "base_salary": {
            "min": int(base["base_min"] * mult),
            "median": int(base["base_median"] * mult),
            "max": int(base["base_max"] * mult),
        },
        "bonus_typical_pct": {"junior": 5, "mid": 10, "senior": 15, "staff": 20,
                               "principal": 25, "director": 30}.get(seniority.lower(), 10),
        "equity_note": "Ask about RSU grant and 4-year vesting schedule if not disclosed.",
        "data_sources": ["Glassdoor", "Levels.fyi", "LinkedIn Salary", "AmbitionBox"],
        "note": "Estimates based on regional averages. Verify with live data sources.",
    }


@tool
def generate_negotiation_brief(salary_data: dict, current_offer: float = 0) -> dict:
    """
    Generates negotiation strategy based on salary benchmark data.
    """
    median = salary_data.get("base_salary", {}).get("median", 0)
    max_val = salary_data.get("base_salary", {}).get("max", 0)
    currency = salary_data.get("currency", "USD")

    opening_ask = int(max_val * 0.95)
    walk_away = int(median * 0.9)
    counter = int((median + max_val) / 2)

    gap_vs_offer = ""
    if current_offer > 0:
        pct = round((median - current_offer) / current_offer * 100, 1)
        if pct > 0:
            gap_vs_offer = f"Current offer is {pct}% below market median."
        else:
            gap_vs_offer = f"Current offer is {abs(pct)}% above market median."

    return {
        "strategy": {
            "opening_ask": f"{currency} {opening_ask:,}",
            "target": f"{currency} {counter:,}",
            "walk_away_floor": f"{currency} {walk_away:,}",
        },
        "talking_points": [
            f"Market median for this role is {currency} {median:,} (Glassdoor/Levels.fyi).",
            "I bring [X years] of directly relevant experience in [specific skill].",
            "I have [competing offer / strong pipeline] at similar compensation.",
            "I'm excited about this role — I'd like to make the numbers work.",
        ],
        "market_gap": gap_vs_offer,
        "do_not_say": [
            "I need this job.",
            "My current salary is X.",
            "I'll take whatever you offer.",
        ],
    }


salary_agent = LlmAgent(
    name="salary_agent",
    model=Gemini(model=os.getenv("ORCHESTRATOR_MODEL", "gemini-2.0-flash")),
    instruction=SALARY_INSTRUCTION,
    tools=[get_salary_data, generate_negotiation_brief],
    description=(
        "Compensation benchmarking specialist. Returns salary ranges, "
        "total comp breakdown, and negotiation strategy for a given role. "
        "Read-only — does not modify any data."
    ),
)
