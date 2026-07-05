"""
CareerIQ v2 -- ADK Entry Point
Boots the orchestrator for use with `adk web`, `adk run`, or `agy`.

Usage:
    adk web                    # Interactive web UI via ADK
    adk run agents/orchestrator.py  # CLI runner
    python run.py              # Direct Python boot (starts MCP + prints info)

The MCP cv-store server must be running before the orchestrator starts.
This script handles that automatically when run directly.
"""

import os
import sys
import subprocess
import time
import signal
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent
MCP_SERVER = ROOT / "mcp" / "cv_store_server.py"
DATA_DIR = ROOT / "data"

_mcp_proc: subprocess.Popen | None = None


def start_mcp_server() -> subprocess.Popen:
    """Starts the cv-store MCP server as a background subprocess."""
    DATA_DIR.mkdir(exist_ok=True)
    proc = subprocess.Popen(
        [sys.executable, str(MCP_SERVER)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    time.sleep(1.0)  # Give the server a moment to bind
    if proc.poll() is not None:
        stderr = proc.stderr.read().decode() if proc.stderr else ""
        raise RuntimeError(f"MCP server failed to start: {stderr}")
    print(f"[CareerIQ] cv-store MCP server started (pid={proc.pid})")
    return proc


def shutdown(signum, frame):
    global _mcp_proc
    if _mcp_proc and _mcp_proc.poll() is None:
        _mcp_proc.terminate()
        print("[CareerIQ] MCP server stopped.")
    sys.exit(0)


# Register the root_agent for ADK discovery.
# `adk web` and `agy` look for `root_agent` in this module or in agents/orchestrator.py.
from agents.orchestrator import root_agent  # noqa: E402 -- must come after path setup


if __name__ == "__main__":
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print("=" * 60)
    print("  CareerIQ v2 -- Multi-Agent Job Application Intelligence")
    print("=" * 60)
    print(f"  Root agent : {root_agent.name}")
    print(f"  MCP server : {MCP_SERVER}")
    print(f"  Data dir   : {DATA_DIR}")
    print()
    print("  Starting MCP cv-store server...")

    try:
        _mcp_proc = start_mcp_server()
    except RuntimeError as e:
        print(f"  WARNING: {e}")
        print("  Continuing without MCP server (CV storage will be unavailable)")

    print()
    print("  Options:")
    print("    adk web          -- Launch ADK web interface")
    print("    adk run run.py   -- Run in CLI mode")
    print("    streamlit run ui/app.py  -- Launch Streamlit UI")
    print()
    print("  Press Ctrl+C to stop.")
    print("=" * 60)

    # Keep process alive so MCP server stays running
    try:
        while True:
            time.sleep(1)
            if _mcp_proc and _mcp_proc.poll() is not None:
                print("[CareerIQ] MCP server exited unexpectedly. Restarting...")
                _mcp_proc = start_mcp_server()
    except KeyboardInterrupt:
        shutdown(None, None)
