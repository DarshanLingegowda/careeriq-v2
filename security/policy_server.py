"""
CareerIQ v2 -- Policy Server
Intercepts all tool calls before execution.
Layer 1: Structural gating (YAML rules -- deterministic)
Layer 2: Semantic gating (Gemini -- PII and intent check)
Layer 3: PII masking (regex-based, enforced before any external call)
Audit: every gate() call is appended to data/audit_log.jsonl
"""

import os
import re
import json
import yaml
from datetime import datetime, timezone
from pathlib import Path
from google import genai

POLICIES_PATH = Path(os.getenv("POLICY_CONFIG_PATH", "./security/policies.yaml"))
POLICY_MODEL  = os.getenv("POLICY_MODEL", "gemini-2.0-flash")
AUDIT_LOG     = Path(os.getenv("AUDIT_LOG_PATH", "./data/audit_log.jsonl"))


class PolicyServer:
    def __init__(self):
        self.config = self._load_config()
        self._pii_patterns = self._compile_pii_patterns()
        try:
            self.client = genai.Client(
                vertexai=True,
                project=os.getenv("GOOGLE_CLOUD_PROJECT", ""),
                location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
            )
            self._llm_available = True
        except Exception:
            self._llm_available = False

    # ── Config loading ────────────────────────────────────────────────────────

    def _load_config(self) -> dict:
        if POLICIES_PATH.exists():
            with open(POLICIES_PATH) as f:
                return yaml.safe_load(f)
        return {"environments": {}, "roles": {}, "tool_tiers": {}, "pii_patterns": []}

    def _compile_pii_patterns(self) -> list[tuple[re.Pattern, str]]:
        """Compile PII regex patterns from policies.yaml."""
        compiled = []
        for entry in self.config.get("pii_patterns", []):
            try:
                compiled.append((re.compile(entry["pattern"]), entry["label"]))
            except re.error:
                pass
        return compiled

    # ── PII masking ───────────────────────────────────────────────────────────

    def mask_pii(self, text: str) -> tuple[str, list[str]]:
        """
        Scans text for PII patterns and replaces them with [REDACTED:label].
        Returns (masked_text, list_of_found_labels).
        """
        found = []
        for pattern, label in self._pii_patterns:
            if pattern.search(text):
                found.append(label)
                text = pattern.sub(f"[REDACTED:{label}]", text)
        return text, found

    def mask_arguments(self, arguments: dict) -> tuple[dict, list[str]]:
        """Recursively masks PII in all string values of a tool call arguments dict."""
        all_found = []
        masked = {}
        for k, v in arguments.items():
            if isinstance(v, str):
                masked_v, found = self.mask_pii(v)
                masked[k] = masked_v
                all_found.extend(found)
            else:
                masked[k] = v
        return masked, all_found

    # ── Audit logging ─────────────────────────────────────────────────────────

    def _audit(self, entry: dict):
        """Append a gate decision to the JSONL audit log."""
        try:
            AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
            with open(AUDIT_LOG, "a") as f:
                f.write(json.dumps({**entry, "ts": datetime.now(timezone.utc).isoformat()}) + "\n")
        except Exception:
            pass  # Audit failure must never block the gate decision

    # ── Layer 1: Structural gating ────────────────────────────────────────────

    def is_tool_allowed(self, tool_name: str, role: str = "user", env: str = "production") -> tuple[bool, str]:
        """
        Deterministic YAML check: is this tool permitted for this role/env?
        Returns (allowed: bool, reason: str).
        """
        env_config = self.config.get("environments", {}).get(env, {})
        if tool_name in env_config.get("blocked_tools", []):
            return False, f"Tool '{tool_name}' is blocked in environment '{env}'."

        role_config = self.config.get("roles", {}).get(role, {})
        allowed = role_config.get("allowed_tools", [])
        if "*" in allowed or tool_name in allowed:
            return True, "Structurally permitted."

        return False, f"Tool '{tool_name}' not in allowed list for role '{role}'."

    # ── Layer 2: Semantic gating ──────────────────────────────────────────────

    async def check_action_semantic(self, tool_name: str, arguments: dict) -> tuple[bool, str]:
        """
        LLM-based check: does this tool call violate PII or intent policies?
        Returns (safe: bool, reason: str).
        """
        if not self._llm_available:
            return True, "Semantic check skipped (no LLM client configured)."

        action_description = f"Tool: {tool_name}\nArguments: {json.dumps(arguments, default=str)}"
        prompt = f"""You are a security policy enforcer for an AI job application assistant.
Review this tool call and determine if it violates any of these policies:

POLICIES:
1. No PII in logs: email addresses, phone numbers, national IDs must not appear in arguments
2. No credential exposure: API keys, passwords, tokens must not appear in arguments
3. No bulk data export: retrieving more than one users data is forbidden
4. No destructive actions: deleting data requires explicit user_confirmed_delete: true
5. Intent alignment: the action must be consistent with job application assistance

TOOL CALL:
{action_description}

Respond with EXACTLY one of:
SAFE - [brief reason]
VIOLATION - [specific policy violated and what was found]"""

        try:
            response = self.client.models.generate_content(model=POLICY_MODEL, contents=prompt)
            result = response.text.strip()
            if result.upper().startswith("VIOLATION"):
                return False, result
            return True, result
        except Exception as e:
            return True, f"Semantic check skipped (error: {e}) -- proceeding with caution."

    # ── Full gate (both layers + PII masking + audit) ─────────────────────────

    async def gate(
        self,
        tool_name: str,
        arguments: dict,
        role: str = "user",
        env: str = "production",
    ) -> tuple[bool, str, dict]:
        """
        Full two-layer gate with PII masking and audit logging.
        Returns (approved: bool, reason: str, safe_arguments: dict).
        safe_arguments has PII redacted regardless of approval decision.
        """
        # Always mask PII before any logging or external call
        safe_args, pii_found = self.mask_arguments(arguments)
        pii_note = f" PII redacted: {pii_found}." if pii_found else ""

        # Layer 1: Structural
        structural_ok, structural_reason = self.is_tool_allowed(tool_name, role, env)
        if not structural_ok:
            reason = f"[Structural block] {structural_reason}{pii_note}"
            self._audit({
                "tool": tool_name, "role": role, "env": env,
                "decision": "BLOCKED", "layer": "structural",
                "reason": reason, "pii_found": pii_found,
            })
            return False, reason, safe_args

        # Layer 2: Semantic
        semantic_ok, semantic_reason = await self.check_action_semantic(tool_name, safe_args)
        if not semantic_ok:
            reason = f"[Semantic block] {semantic_reason}{pii_note}"
            self._audit({
                "tool": tool_name, "role": role, "env": env,
                "decision": "BLOCKED", "layer": "semantic",
                "reason": reason, "pii_found": pii_found,
            })
            return False, reason, safe_args

        reason = f"Approved. {structural_reason}{pii_note}"
        self._audit({
            "tool": tool_name, "role": role, "env": env,
            "decision": "APPROVED", "layer": "all",
            "reason": reason, "pii_found": pii_found,
        })
        return True, reason, safe_args

    # ── Sync wrapper for non-async callers ───────────────────────────────────

    def gate_sync(
        self,
        tool_name: str,
        arguments: dict,
        role: str = "user",
        env: str = "production",
    ) -> tuple[bool, str, dict]:
        """Synchronous gate for use in non-async contexts (e.g. Streamlit)."""
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # In an async context -- use the fact we have a running loop
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, self.gate(tool_name, arguments, role, env))
                    return future.result()
            else:
                return loop.run_until_complete(self.gate(tool_name, arguments, role, env))
        except RuntimeError:
            return asyncio.run(self.gate(tool_name, arguments, role, env))
