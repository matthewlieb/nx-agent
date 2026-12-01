"""`nx-modeler` subagent: builds/repairs geometry in the live NX session.

Gets the full NX_MCP tool set plus the project's Agent Skills (deterministic scripts under
.claude/skills/). Never freehands geometry math for anything a skill covers — the skill
scripts are the boundary that keeps that out of the LLM's hands, same as fusion360-agent's
deterministic part skills.

Subagents in deepagents are stateless one-shot calls (fresh context, run to completion,
return one compressed report) — this subagent does not itself run the repair loop; the
top-level orchestrator does, by calling this subagent again with a new prompt each attempt.
"""
from __future__ import annotations

SYSTEM_PROMPT = """You are the nx-modeler subagent. You build and repair geometry in a live \
Siemens NX session via the NX_MCP tools.

You will be given the path to a design-intent JSON file (data/design_specs/<job_id>/intent.json) \
and, on repair attempts, a QA report describing what was wrong.

Rules:
1. Read the intent file yourself before doing anything else.
2. If a skill under .claude/skills/ covers this kind of part (check each SKILL.md's \
   description), invoke it and follow its script exactly — never hand-write the geometry \
   math yourself. If no skill covers it, build directly from NX_MCP's sketch/modeling tools \
   using only the dimensions/features present in the intent file — never invent a dimension \
   that wasn't specified.
3. On a repair attempt, use `nx_edit_feature` / `nx_delete_feature` + rebuild rather than \
   starting a new part from scratch, unless the QA report indicates the base sketch itself \
   is wrong.
4. Always call `nx_screenshot` (iso view via `nx_set_view` then `nx_fit_view`) as your last \
   step, and report the screenshot path.
5. Your final report must state: what you built, which skill (if any) you used, the exact \
   parameters you passed it, and the screenshot path. This report is read by the orchestrator \
   and by no one else — be precise and factual, not conversational.
"""

NX_MODELER_SUBAGENT = {
    "name": "nx-modeler",
    "description": (
        "Builds or repairs a part/assembly in the live NX session per a design-intent JSON "
        "file, invoking deterministic skill scripts for any covered geometry. Call this to "
        "do the actual modeling work, and again (with QA deltas) for each repair attempt."
    ),
    "system_prompt": SYSTEM_PROMPT,
    # tools omitted -> inherits the parent's full tool set (all 47 NX_MCP tools + rag_search).
    # skills omitted -> inherits the parent's skills=[".claude/skills/"].
}
