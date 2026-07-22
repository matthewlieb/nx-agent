"""Deterministic skill-script execution.

NX_MCP has no Fusion-style "execute arbitrary code" tool — it exposes fine-grained
sketch/modeling tools instead. To keep the same "never let the LLM freehand geometry math"
guarantee fusion360-agent gets from its skill scripts, this tool restricts execution to
vetted, bundled scripts under .claude/skills/*/scripts/ (never arbitrary code), and returns
either:

  - a build PLAN: an ordered list of {"tool": <nx_mcp tool name>, "args": {...}} dicts, which
    the calling subagent then executes tool-by-tool via its normal NX_MCP tools, or
  - for dfm-check: a findings list, computed directly from measurements already gathered by
    the nx-qa subagent.

Each skill script must expose a module-level `run(params: dict) -> dict` function. This tool
imports the module by path and calls it — no `eval`/`exec` of caller-supplied code.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from langchain_core.tools import tool

SKILLS_DIR = (Path(__file__).resolve().parents[2] / ".claude" / "skills").resolve()


def _load_run_fn(script_path: str):
    resolved = (SKILLS_DIR / script_path).resolve()
    if SKILLS_DIR not in resolved.parents:
        raise ValueError(f"script_path must be under {SKILLS_DIR}, got {resolved}")
    if not resolved.exists():
        raise FileNotFoundError(f"no such skill script: {resolved}")
    spec = importlib.util.spec_from_file_location(resolved.stem, resolved)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    if not hasattr(module, "run"):
        raise AttributeError(f"{resolved} has no module-level run(params: dict) -> dict")
    return module.run


@tool
def run_skill_script(script_path: str, params: dict) -> str:
    """Run a bundled, deterministic skill script (e.g.
    'parametric-bracket/scripts/build_bracket.py') with the given parameters and return its
    JSON result — either a build plan (ordered NX_MCP tool calls to execute yourself) or,
    for dfm-check, a findings list. NEVER pass a path outside .claude/skills/; this tool
    refuses to run arbitrary code, only the bundled scripts referenced by each SKILL.md.
    """
    run_fn = _load_run_fn(script_path)
    result = run_fn(params)
    return json.dumps(result, indent=2)
