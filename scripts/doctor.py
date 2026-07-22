#!/usr/bin/env python3
"""Pre-flight check: env vars, Python deps, NX_MCP submodule, NX Open connectivity, Chroma store.

Run this BEFORE the flagship end-to-end test, and especially the first time on the Windows
box — most failures here are cheaper to catch than a confusing deepagents/NX_MCP stack trace.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

OK = "✓"
WARN = "!"
FAIL = "✗"


def line(symbol: str, label: str, detail: str = "") -> None:
    pad = " " * max(1, 36 - len(label))
    print(f"  {symbol}  {label}{pad}{detail}")


def check_env() -> int:
    load_dotenv(REPO_ROOT / ".env")
    fails = 0
    if os.environ.get("ANTHROPIC_API_KEY", "").startswith("sk-"):
        line(OK, "ANTHROPIC_API_KEY", "set")
    else:
        line(FAIL, "ANTHROPIC_API_KEY", "missing — copy .env.example to .env and fill in")
        fails += 1
    if os.environ.get("UGII_BASE_DIR"):
        line(OK, "UGII_BASE_DIR", os.environ["UGII_BASE_DIR"])
    else:
        line(FAIL, "UGII_BASE_DIR", "not set — required for NX_MCP to connect to NX Open")
        fails += 1
    line(OK, "CLAUDE_MODEL", os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6"))
    line(OK, "RAG_BACKEND", os.environ.get("RAG_BACKEND", "chroma"))
    return fails


def check_python_deps() -> int:
    fails = 0
    for mod in (
        "deepagents",
        "langgraph",
        "langchain_mcp_adapters",
        "langchain_anthropic",
        "chromadb",
        "fastapi",
        "uvicorn",
        "jsonschema",
    ):
        try:
            __import__(mod)
            line(OK, f"import {mod}")
        except ImportError as e:
            line(FAIL, f"import {mod}", str(e))
            fails += 1
    return fails


def check_nx_mcp_submodule() -> int:
    from agent.tools.mcp_nx import nx_mcp_path

    try:
        path = nx_mcp_path()
        line(OK, "NX_MCP submodule", str(path))
        return 0
    except FileNotFoundError as e:
        line(
            FAIL,
            "NX_MCP submodule",
            f"{e} (did you run `git submodule update --init --recursive` / `make nx-mcp`?)",
        )
        return 1


def check_nx_connectivity() -> int:
    """A soft check — actually connecting requires the NX_MCP subprocess + a live NX session,
    which the full `make agent`/`make dev` path exercises. Here we just confirm the pieces
    that would make that connection fail are in place."""
    if sys.platform != "win32":
        line(
            WARN,
            "NX Open connectivity",
            "not on Windows — NX itself only runs there; this machine can develop but not run live NX.",
        )
        return 0
    line(WARN, "NX Open connectivity", "run `make agent` and try a real prompt to confirm end-to-end")
    return 0


def check_chroma() -> int:
    persist_dir = Path(os.environ.get("CHROMA_DIR", "./data/.chroma")).resolve()
    line(OK if persist_dir.exists() else WARN, "Chroma persist dir", str(persist_dir))
    return 0


def main() -> int:
    print("nx-agent — doctor\n")
    fails = 0
    fails += check_env()
    fails += check_python_deps()
    fails += check_nx_mcp_submodule()
    fails += check_nx_connectivity()
    fails += check_chroma()
    print()
    if fails:
        print(f"  {FAIL} {fails} hard check(s) failed.")
        return 1
    print(f"  {OK} all hard checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
