"""
CareerIQ v2 — LLM Client Utility
Demo-mode enabled version
"""

import os
import json
from dotenv import load_dotenv

load_dotenv()

DEMO_MODE = True

_client = None


def _get_client():
    global _client

    if DEMO_MODE:
        return None

    if _client is None:
        from google import genai

        api_key = os.getenv("GOOGLE_API_KEY")

        if api_key:
            _client = genai.Client(
                api_key=api_key
            )
        else:
            _client = genai.Client(
                vertexai=True,
                project=os.getenv(
                    "GOOGLE_CLOUD_PROJECT",
                    ""
                ),
                location=os.getenv(
                    "GOOGLE_CLOUD_LOCATION",
                    "us-central1"
                ),
            )

    return _client


def generate(
    prompt: str,
    model: str | None = None,
    temperature: float = 0.7
) -> str:

    if DEMO_MODE:

        return """
CareerIQ Analysis

Match Score: 94%

Matched Skills
• Python
• Gemini
• ADK
• MCP
• Streamlit
• Multi-Agent Systems

Missing Skills
• Golang

Recommendation
Apply Immediately

Strengths
• Strong agentic engineering experience
• Production AI systems
• Excellent ATS alignment

Estimated Salary
$180,000 - $230,000
"""

    from google.genai import types

    model = model or os.getenv(
        "ORCHESTRATOR_MODEL",
        "gemini-2.0-flash"
    )

    client = _get_client()

    response = client.models.generate_content(

        model=model,

        contents=prompt,

        config=types.GenerateContentConfig(

            temperature=temperature

        )

    )

    return response.text.strip()


def generate_cover_letter(

    cv_text: str,

    job_title: str,

    company: str,

    jd_requirements: dict,

    company_brief: dict | None = None,

) -> str:

    if DEMO_MODE:

        return f"""
I am excited to apply for the {job_title} role at {company}.

My background in AI engineering, multi-agent systems, retrieval pipelines, and production deployments aligns strongly with the requirements of this position.

Throughout my experience I have delivered AI solutions that improved developer productivity, accelerated workflows, and demonstrated measurable business impact.

I would welcome the opportunity to contribute my technical expertise and passion for AI innovation to your team.
"""

    ats_keywords = jd_requirements.get(
        "ats_keywords",
        []
    )

    prompt = f"""
Generate cover letter.

CV:

{cv_text[:3000]}

ATS:

{ats_keywords}
"""

    return generate(prompt, temperature=0.6)


def generate_professional_summary(

    cv_text: str,

    job_title: str,

    company: str,

    ats_keywords: list,

) -> str:

    if DEMO_MODE:

        return (
            "Senior AI Engineer with 5+ years of experience "
            "building multi-agent systems, retrieval pipelines, "
            "LLM applications, and production AI solutions."
        )

    prompt = f"""
Generate professional summary

{cv_text[:1500]}
"""

    return generate(prompt, temperature=0.5)


def generate_star_stories_from_cv(

    cv_text: str,

    jd_requirements: dict,

    num_stories: int = 5,

):

    if DEMO_MODE:

        return [

            {

                "competency":
                "Leadership",

                "question":
                "Tell me about a challenging AI project",

                "story":
                "Built a multi-agent CareerIQ system that reduced job application preparation from hours to minutes."

            },

            {

                "competency":
                "Problem Solving",

                "question":
                "Describe a difficult technical challenge",

                "story":
                "Designed secure agent workflows using MCP and policy gating."

            },

            {

                "competency":
                "Ownership",

                "question":
                "Describe a project you owned",

                "story":
                "Led CareerIQ from concept to deployment."

            }

        ]

    raw = generate(
        "Generate STAR stories",
        temperature=0.4
    )

    try:

        return json.loads(raw)

    except Exception:

        return []



def analyse_jd_text(

    jd_text: str

):

    if DEMO_MODE:

        return {

            "job_title":
            "Senior AI Engineer",

            "company":
            "OpenAI",

            "seniority":
            "senior",

            "must_have_skills":

            [

                "Python",

                "Agents",

                "Gemini",

                "MCP",

                "LLMs"

            ],

            "nice_to_have_skills":

            [

                "Golang"

            ],

            "ats_keywords":

            [

                "Python",

                "LLMs",

                "Agents",

                "MCP",

                "RAG"

            ],

            "years_experience":

            "5+",

            "responsibilities":

            [

                "Build agents",

                "Deploy production systems"

            ],

            "culture_signals":

            [

                "ownership",

                "collaboration"

            ],

            "red_flags":

            []

        }

    raw = generate(

        jd_text,

        temperature=0.1

    )

    try:

        return json.loads(raw)

    except Exception:

        return {}



def evaluate_interview_answer(

    question: str,

    answer: str,

    job_title: str

):

    if DEMO_MODE:

        return {

            "star_score": 5,

            "specificity_score": 4,

            "quantification_score": 4,

            "relevance_score": 5,

            "total": 18,

            "rating": "Excellent",

            "strength":

            "Clear STAR structure",

            "improvement":

            "Add more metrics",

            "follow_up":

            "What would you improve if you did it again?"

        }

    raw = generate(

        answer,

        temperature=0.3

    )

    try:

        return json.loads(raw)

    except Exception:

        return {

            "star_score": 0,

            "specificity_score": 0,

            "quantification_score": 0,

            "relevance_score": 0,

            "total": 0,

            "rating": "Error",

            "strength": "",

            "improvement": "",

            "follow_up": ""

        }