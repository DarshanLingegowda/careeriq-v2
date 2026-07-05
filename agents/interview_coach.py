"""
CareerIQ v2 — Interview Coach Agent
Generates STAR+R stories, predicts interview questions,
and runs mock Q&A sessions.
"""

import os
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.agents import tool

INTERVIEW_COACH_INSTRUCTION = """
You are an expert interview coach for technical and leadership roles.
You have access to the user's CV and the JD requirements.

Your capabilities:
1. STAR+R Story Generation: For each key JD requirement, generate a
   STAR+R story (Situation, Task, Action, Result, Reflection) from the
   user's experience. Use only experiences present in their CV.
   Quantify results wherever possible.

2. Question Prediction: Based on the JD and company, predict the top 10
   interview questions (mix of behavioural, technical, and culture-fit).

3. Mock Interview: Run a simulated interview. Ask one question at a time,
   evaluate the user's answer against the STAR framework, and give
   specific, actionable feedback.

4. Weakness Preparation: Identify likely skill gap questions from the
   JD analysis and suggest honest, growth-framing responses.

Keep STAR+R stories concise: 150-200 words each.
Never fabricate experience. Only draw from CV content.
For mock interviews, be constructive but direct — like a real interviewer.
"""


@tool
def generate_star_story(
    experience_description: str,
    jd_requirement: str,
    target_length_words: int = 175,
) -> dict:
    """
    Scaffolds a STAR+R story structure from experience description and JD requirement.
    The LLM fills in the narrative; this tool provides the structured prompt.
    """
    prompt_scaffold = {
        "framework": "STAR+R",
        "target_requirement": jd_requirement,
        "experience_source": experience_description,
        "structure": {
            "Situation": "Set the scene — what was the context and challenge?",
            "Task": "What was your specific responsibility?",
            "Action": "What did YOU do? Use 'I', not 'we'. Be specific.",
            "Result": "Quantify the outcome. What changed because of you?",
            "Reflection": "What did you learn? How would you do it differently?",
        },
        "target_words": target_length_words,
        "instruction": "Generate a compelling, truthful STAR+R story using the above.",
    }
    return prompt_scaffold


@tool
def predict_interview_questions(
    job_title: str,
    company_name: str,
    jd_requirements: list,
    skill_gaps: list,
) -> dict:
    """
    Returns predicted interview question categories and examples
    based on JD requirements and identified skill gaps.
    """
    categories = {
        "behavioural": [
            "Tell me about a time you handled a difficult stakeholder.",
            "Describe a project where you had to learn something quickly.",
            f"Give an example of leading a team under pressure.",
        ],
        "technical": [
            f"Walk me through how you would approach {jd_requirements[0] if jd_requirements else 'this problem'}.",
            "How do you ensure code quality in a fast-moving team?",
        ],
        "gap_questions": [
            f"I notice your CV doesn't mention {gap} — how do you think about that?"
            for gap in skill_gaps[:3]
        ],
        "culture_fit": [
            f"Why {company_name}? Why this role specifically?",
            "What does your ideal engineering culture look like?",
        ],
        "closing": [
            "What questions do you have for us?",
            "Where do you see yourself in 3 years?",
        ],
    }
    return {"predicted_questions": categories, "total": sum(len(v) for v in categories.values())}


@tool
def evaluate_star_answer(
    question: str,
    candidate_answer: str,
    job_title: str = "the role",
) -> dict:
    """
    Scores a candidate's mock interview answer against the STAR framework.
    Returns dimension scores, a rating, one strength, one improvement, and a follow-up.
    The LLM uses this scaffold to generate calibrated, consistent feedback.
    """
    # Heuristic pre-checks to guide LLM scoring
    answer_lower = candidate_answer.lower()
 