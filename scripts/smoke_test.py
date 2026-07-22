#!/usr/bin/env python3
"""Single-session smoke test for the live agent path, against REAL NX_MCP tools — no skills,
no QA loop. Run this FIRST on the Windows box, before trusting the flagship demo or the
repair loop (NX_MCP's 120 tests are all mocked; this is the first check against a live NX).

Usage:
    .venv/bin/python scripts/smoke_test.py "Create a 60x60x10 mm plate at the origin."
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from agent.main import stream_events  # noqa: E402


def _print(*args, **kwargs):
    print(*args, **kwargs, flush=True)


async def run_prompts(prompts: list[str]) -> int:
    """Run a sequence of prompts in a single thread so modify-style follow-ups work."""
    for i, prompt in enumerate(prompts, start=1):
        _print(f"\n\n========== prompt {i}/{len(prompts)} ==========\n{prompt}\n=================================")
        async for event_type, payload in stream_events(prompt, thread_id="smoke-test"):
            if event_type == "assistant_text":
                _print(f"\n[assistant] {payload['text']}", end="")
            elif event_type == "tool_use":
                inp = str(payload.get("input"))
                if len(inp) > 1200:
                    inp = inp[:1200] + "…(truncated)"
                _print(f"\n[tool_use] {payload['name']}  input={inp}")
            elif event_type == "tool_result":
                text = payload["text"]
                if len(text) > 600:
                    text = text[:600] + "…(truncated)"
                _print(f"\n[tool_result] {text}")
            elif event_type == "done":
                _print(f"\n[done #{i}]")
    _print("\n\n==> all done.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        prompts = sys.argv[1:]
    else:
        # Deliberately bypasses skills/QA — a raw NX_MCP tool-by-tool sequence, so a failure
        # here points at NX_MCP/NX Open connectivity, not agent logic.
        prompts = [
            "Create a new NX part file at ./data/design_specs/_smoke/plate.prt, units mm.",
            "Sketch a 60x60mm rectangle on the XY plane and extrude it 10mm.",
            "Take an isometric screenshot and save it to ./data/screenshots/_smoke.png.",
            "Report the bounding box of the resulting body.",
        ]
    sys.exit(asyncio.run(run_prompts(prompts)))
