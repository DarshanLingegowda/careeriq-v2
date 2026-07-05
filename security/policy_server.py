
"""
CareerIQ v2 -- Policy Server (Demo Mode)

Offline policy server.
No Gemini calls.
No Vertex AI.
No billing required.
"""

import os
import re
import json
import yaml

from datetime import datetime, timezone
from pathlib import Path


DEMO_MODE = True

POLICIES_PATH = Path(
    os.getenv(
        "POLICY_CONFIG_PATH",
        "./security/policies.yaml"
    )
)

AUDIT_LOG = Path(
    os.getenv(
        "AUDIT_LOG_PATH",
        "./data/audit_log.jsonl"
    )
)


class PolicyServer:

    def __init__(self):

        self.config = self._load_config()

        self._pii_patterns = (

            self._compile_pii_patterns()

        )

        self.client = None

        self._llm_available = False

    ###########################################################

    def _load_config(self):

        if POLICIES_PATH.exists():

            with open(

                POLICIES_PATH,

                encoding="utf-8"

            ) as f:

                return yaml.safe_load(

                    f

                )

        return {

            "environments": {},

            "roles": {},

            "tool_tiers": {},

            "pii_patterns": []

        }

    ###########################################################

    def _compile_pii_patterns(self):

        compiled = []

        for entry in self.config.get(

            "pii_patterns",

            []

        ):

            try:

                compiled.append(

                    (

                        re.compile(

                            entry["pattern"]

                        ),

                        entry["label"]

                    )

                )

            except Exception:

                pass

        return compiled

    ###########################################################

    def mask_pii(

        self,

        text

    ):

        found = []

        for pattern, label in self._pii_patterns:

            if pattern.search(text):

                found.append(label)

                text = pattern.sub(

                    f"[REDACTED:{label}]",

                    text

                )

        return text, found

    ###########################################################

    def mask_arguments(

        self,

        arguments

    ):

        masked = {}

        all_found = []

        for key, value in arguments.items():

            if isinstance(

                value,

                str

            ):

                safe, found = (

                    self.mask_pii(

                        value

                    )

                )

                masked[key] = safe

                all_found.extend(found)

            else:

                masked[key] = value

        return masked, all_found

    ###########################################################

    def _audit(

        self,

        entry

    ):

        try:

            AUDIT_LOG.parent.mkdir(

                parents=True,

                exist_ok=True

            )

            with open(

                AUDIT_LOG,

                "a",

                encoding="utf-8"

            ) as f:

                payload = {

                    **entry,

                    "ts":

                    datetime.now(

                        timezone.utc

                    ).isoformat()

                }

                f.write(

                    json.dumps(

                        payload

                    )

                    + "\n"

                )

        except Exception:

            pass

    ###########################################################

    def is_tool_allowed(

        self,

        tool_name,

        role="user",

        env="production"

    ):

        env_config = (

            self.config

            .get(

                "environments",

                {}

            )

            .get(

                env,

                {}

            )

        )

        if tool_name in env_config.get(

            "blocked_tools",

            []

        ):

            return (

                False,

                f"{tool_name} blocked"

            )

        role_config = (

            self.config

            .get(

                "roles",

                {}

            )

            .get(

                role,

                {}

            )

        )

        allowed = role_config.get(

            "allowed_tools",

            []

        )

        if (

            "*" in allowed

            or tool_name in allowed

        ):

            return (

                True,

                "Allowed"

            )

        return (

            False,

            f"{tool_name} not permitted"

        )

    ###########################################################

    async def check_action_semantic(

        self,

        tool_name,

        arguments

    ):

        return (

            True,

            "Demo Mode enabled"

        )

    ###########################################################

    async def gate(

        self,

        tool_name,

        arguments,

        role="user",

        env="production"

    ):

        safe_args, pii_found = (

            self.mask_arguments(

                arguments

            )

        )

        structural_ok, reason = (

            self.is_tool_allowed(

                tool_name,

                role,

                env

            )

        )

        if not structural_ok:

            self._audit(

                {

                    "tool":

                    tool_name,

                    "role":

                    role,

                    "env":

                    env,

                    "decision":

                    "BLOCKED",

                    "reason":

                    reason,

                    "pii":

                    pii_found

                }

            )

            return (

                False,

                reason,

                safe_args

            )

        semantic_ok, semantic_reason = (

            await self.check_action_semantic(

                tool_name,

                safe_args

            )

        )

        if not semantic_ok:

            self._audit(

                {

                    "tool":

                    tool_name,

                    "decision":

                    "BLOCKED",

                    "reason":

                    semantic_reason

                }

            )

            return (

                False,

                semantic_reason,

                safe_args

            )

        self._audit(

            {

                "tool":

                tool_name,

                "decision":

                "APPROVED",

                "reason":

                semantic_reason

            }

        )

        return (

            True,

            semantic_reason,

            safe_args

        )

    ###########################################################

    def gate_sync(

        self,

        tool_name,

        arguments,

        role="user",

        env="production"

    ):

        import asyncio

        try:

            loop = asyncio.get_event_loop()

            if loop.is_running():

                import concurrent.futures

                with concurrent.futures.ThreadPoolExecutor() as pool:

                    future = pool.submit(

                        asyncio.run,

                        self.gate(

                            tool_name,

                            arguments,

                            role,

                            env

                        )

                    )

                    return future.result()

            return loop.run_until_complete(

                self.gate(

                    tool_name,

                    arguments,

                    role,

                    env

                )

            )

        except RuntimeError:

            return asyncio.run(

                self.gate(

                    tool_name,

                    arguments,

                    role,

                    env

                )

            )

