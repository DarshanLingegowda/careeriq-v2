"""
CareerIQ v2 — CV Store MCP Server
Exposes the user's CV data as an MCP server so all agents
can read it via a standard protocol without receiving raw text in prompts.
"""

import json
import os
from pathlib import Path
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

server = Server("careeriq-cv-store")
CV_STORE_PATH = Path(os.getenv("CV_STORE_PATH", "./data/cv_store.json"))


def load_cv_store() -> dict:
    if CV_STORE_PATH.exists():
        with open(CV_STORE_PATH) as f:
            return json.load(f)
    return {}


def save_cv_store(data: dict):
    CV_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CV_STORE_PATH, "w") as f:
        json.dump(data, f, indent=2)


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_cv_sections",
            description="Returns the user's CV broken into sections (summary, experience, skills, education).",
            inputSchema={
                "type": "object",
                "properties": {
                    "section": {
                        "type": "string",
                        "enum": ["all", "summary", "experience", "skills", "education", "projects"],
                        "description": "Which CV section to retrieve. Use 'all' for the full CV.",
                    }
                },
                "required": ["section"],
            },
        ),
        Tool(
            name="store_cv",
            description="Stores or updates the user's CV. Requires user approval before calling.",
            inputSchema={
                "type": "object",
                "properties": {
                    "cv_text": {"type": "string", "description": "Full CV text to store."},
                    "user_approved": {"type": "boolean", "description": "Must be true."},
                },
                "required": ["cv_text", "user_approved"],
            },
        ),
        Tool(
            name="get_cv_metadata",
            description="Returns CV metadata (word count, sections present, last updated) without exposing full content.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        Tool(
            name="get_tailored_section",
            description="Returns a previously tailored CV section for a specific role.",
            inputSchema={
                "type": "object",
                "properties": {
                    "role_id": {"type": "string", "description": "Unique identifier for the tailored role."},
                    "section": {"type": "string", "description": "Which tailored section to retrieve."},
                },
                "required": ["role_id", "section"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    store = load_cv_store()

    if name == "get_cv_sections":
        section = arguments.get("section", "all")
        cv_data = store.get("cv", {})
        if not cv_data:
            return [TextContent(type="text", text="No CV stored. Please upload your CV first.")]
        if section == "all":
            result = cv_data
        else:
            result = {section: cv_data.get(section, f"Section '{section}' not found.")}
        return [TextContent(type="text", text=json.dumps(result, indent=2))]

    elif name == "store_cv":
        if not arguments.get("user_approved"):
            return [TextContent(type="text", text="Error: user_approved must be true. Request user confirmation first.")]
        cv_text = arguments["cv_text"]
        sections = _parse_cv_sections(cv_text)
        store["cv"] = sections
        store["metadata"] = {
            "word_count": len(cv_text.split()),
            "char_count": len(cv_text),
            "sections_detected": list(sections.keys()),
            "last_updated": str(Path(CV_STORE_PATH).stat().st_mtime if CV_STORE_PATH.exists() else "now"),
        }
        save_cv_store(store)
        return [TextContent(type="text", text=f"CV stored successfully. Sections: {list(sections.keys())}")]

    elif name == "get_cv_metadata":
        metadata = store.get("metadata", {})
        if not metadata:
            return [TextContent(type="text", text="No CV stored yet.")]
        safe_meta = {
            "word_count": metadata.get("word_count", 0),
            "sections_detected": metadata.get("sections_detected", []),
            "last_updated": metadata.get("last_updated", "unknown"),
        }
        return [TextContent(type="text", text=json.dumps(safe_meta, indent=2))]

    elif name == "get_tailored_section":
        role_id = arguments.get("role_id", "")
        section = arguments.get("section", "")
        tailored = store.get("tailored", {}).get(role_id, {})
        result = tailored.get(section, f"No tailored section '{section}' for role '{role_id}'.")
        return [TextContent(type="text", text=str(result))]

    return [TextContent(type="text", text=f"Unknown tool: {name}")]


def _parse_cv_sections(cv_text: str) -> dict:
    """Basic section parser — splits CV by common headers."""
    sections = {"raw": cv_text}
    section_headers = {
        "summary": ["summary", "profile", "about", "objective"],
        "experience": ["experience", "work history", "employment", "career"],
        "skills": ["skills", "technical skills", "competencies", "expertise"],
        "education": ["education", "qualifications", "academic"],
        "projects": ["projects", "portfolio", "achievements"],
    }
    lines = cv_text.split("\n")
    current_section = "header"
    section_content: dict = {"header": []}

    for line in lines:
        line_lower = line.strip().lower()
        matched = False
        for section, keywords in section_headers.items():
            if any(kw in line_lower for kw in keywords) and len(line.strip()) < 40:
                current_section = section
                section_content[section] = []
                matched = True
                break
        if not matched:
            section_content.setdefault(current_section, []).append(line)

    for k, v in section_content.items():
        sections[k] = "\n".join(v).strip()

    return sections


async def main():
    async with stdio_server() as (read, write):
        init_options = server.create_initialization_options()
        await server.run(read, write, init_options)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
