"""
CareerIQ v2 — Orchestrator Agent
ADK root agent. Receives user input, routes tasks to specialist agents,
assembles the final output package, and manages session state.
"""

import os
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.tools import agent_tool
from dotenv import load_dotenv

from agents.jd_analyst import jd_analyst_agent
from agents.research_agent import research_agent
from agents.cv_tailor import cv_tailor_agent
from agents.interview_coach import interview_coach_agent
from agents.salary_agent import salary_agent
from security.policy_server import PolicyServer

load_dotenv()

policy = PolicyServer()

ORCHESTRATOR_INSTRUCTION = """
You are the CareerIQ orchestrator. Your job is to coordinate a team of
specialist agents to produce a complete job application package for the user.

When given a job URL and CV text, follow this sequence:
1. Send the job URL to the JD Analyst to extract role requirements and ATS keywords.
2. Send the company name and role to the Research Agent for company intel and culture signals.
3. Send the JD requirements + CV to the CV Tailor to:
   a. Run gap analysis (matched / partial / missing requirements)
   b. Compute skill radar scores
   c. Generate a tailored cover letter using generate_cover_letter
   d. Suggest bullet point rewrites (before/after diff, requires user approval)
4. Send the JD requirements + CV to the Interview Coach for:
   a. 5 STAR+R stories mapped to key JD competencies
   b. Predicted interview questions (behavioural, technical, gap-based)
5. Send the role + company + location to the Salary Agent for comp benchmarks and negotiation brief.
6. Assemble all outputs into a structured final package with these sections:
   - Tailored professional summary (2-3 sentences)
   - Cover letter (~300 words)
   - Gap analysis (matched / partial / missing)
   - Skill radar scores
   - Bullet rewrites (before/after)
   - 5 STAR+R stories
   - Company brief
   - Salary benchmark + negotiation strategy

Always confirm with the user before the CV Tailor writes any changes.
Never expose raw CV text in logs or responses -- refer to it as 'your CV'.
Present the final package as clearly formatted sections with headers.

Session state is available as tool_context.state -- read and write structured
data there rather than passing large text between agents in messages.
"""

orchestrator = LlmAgent(
    name="careeriq_orchestrator",
    model=Gemini(model=os.getenv("ORCHESTRATOR_MODEL", "gemini-2.0-flash")),
    instruction=ORCHESTRATOR_INSTRUCTION,
    tools=[
        agent_tool.AgentTool(agent=jd_analyst_agent),
        agent_tool.AgentTool(agent=research_agent),
        agent_tool.AgentTool(agent=cv_tailor_agent),
        agent_tool.AgentTool(agent=interview_coach_agent),
        agent_tool.AgentTool(agent=salary_agent),
    ],
    description="Root orchestrator for CareerIQ v2. Coordinates all specialist agents.",
)

root_agent = orchestrator
