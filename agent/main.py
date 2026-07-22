"""Agent graph entry point.

Wires together:

    * NX_MCP (external stdio MCP server, vendor/NX_MCP) -> all 47 NX tools, loaded once
    * nx-modeler / nx-qa subagents, each scoped to a disjoint tool subset (agent/subagents/)
    * rag_search (in-process LangChain tool over Chroma, agent/tools/rag.py)
    * Agent Skills loaded from .claude/skills/
    * a local-disk filesystem backend so design specs / QA reports / screenshots / drawings
      are real, inspectable files, not graph state
    * the orchestrator system prompt from agent/prompts/system.md

Exposes:

    build_agent()             - async; constructs and returns the compiled deepagents graph
    run_once(prompt) -> str    - convenience: run a single prompt, return final text
    stream_events(prompt)      - async generator of (event_type, payload) for the UI
    main()                     - CLI entry: read prompts from stdin in a loop

NOTE: exact deepagents/langgraph API surface (create_deep_agent kwargs, backend classes,
astream_events shape) was verified against docs.langchain.com and the library's own graph.py
as of this writing (see docs/architecture.md "API verification" note) — deepagents evolves
quickly, so if imports fail here first, check that against the installed version's own
`examples/` directory before assuming this file is wrong.
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[1]
SYSTEM_PROMPT = (REPO_ROOT / "agent" / "prompts" / "system.md").read_text(encoding="utf-8")
SKILLS_DIR = REPO_ROOT / ".claude" / "skills"

_agent = None  # cached compiled graph; built once per process


async def build_agent():
    """Construct the deepagents graph. Async because loading NX_MCP's tools is an async
    subprocess round trip — do this once at process startup, not per request."""
    from deepagents import create_deep_agent
    from deepagents.backends import CompositeBackend, FilesystemBackend, StateBackend
    from langgraph.checkpoint.memory import MemorySaver

    from agent.subagents.nx_modeler import NX_MODELER_SUBAGENT
    from agent.subagents.nx_qa import NX_QA_SUBAGENT_TEMPLATE
    from agent.tools.mcp_nx import READ_ONLY_TOOLS, load_nx_tools, split_tools
    from agent.tools.rag import rag_search
    from agent.tools.skills_exec import run_skill_script

    load_dotenv()

    nx_tools = await load_nx_tools()
    # run_skill_script is safe for nx-qa too: it only ever runs bundled, vetted scripts
    # (e.g. dfm-check's rule engine) — never arbitrary code — so it doesn't compromise the
    # read-only guarantee the way a real code-execution tool would.
    qa_tools = split_tools(nx_tools, READ_ONLY_TOOLS) + [rag_search, run_skill_script]
    nx_qa_subagent = {**NX_QA_SUBAGENT_TEMPLATE, "tools": qa_tools}

    # Real files (design specs, QA reports, screenshots, drawings) live on actual disk so a
    # human can inspect/edit them mid-job and FastAPI can serve them as static files; only
    # deepagents' own internal offload (large tool results, conversation history) stays in
    # ephemeral graph state.
    backend = CompositeBackend(
        default=StateBackend(),
        routes={
            "/design_specs/": FilesystemBackend(root_dir=str(REPO_ROOT / "data" / "design_specs")),
            "/screenshots/": FilesystemBackend(root_dir=str(REPO_ROOT / "data" / "screenshots")),
            "/drawings/": FilesystemBackend(root_dir=str(REPO_ROOT / "data" / "drawings")),
        },
    )

    return create_deep_agent(
        model=f"anthropic:{os.environ.get('CLAUDE_MODEL', 'claude-sonnet-4-6')}",
        tools=nx_tools + [rag_search, run_skill_script],
        system_prompt=SYSTEM_PROMPT,
        subagents=[NX_MODELER_SUBAGENT, nx_qa_subagent],
        skills=[str(SKILLS_DIR)],
        backend=backend,
        checkpointer=MemorySaver(),
    )


async def get_agent():
    global _agent
    if _agent is None:
        _agent = await build_agent()
    return _agent


async def stream_events(prompt: str, thread_id: str = "default"):
    """Yield (event_type, payload) tuples so the UI can render text/tool-call/tool-result
    transitions. Built on `astream_events` (stable LangChain/LangGraph API) rather than any
    deepagents-internal message shape, since that surface is less likely to shift under us.
    """
    agent = await get_agent()
    config = {"configurable": {"thread_id": thread_id}}
    async for event in agent.astream_events(
        {"messages": [{"role": "user", "content": prompt}]}, config=config, version="v2"
    ):
        kind = event["event"]
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            text = getattr(chunk, "content", "")
            if text:
                yield ("assistant_text", {"text": text if isinstance(text, str) else str(text)})
        elif kind == "on_tool_start":
            yield (
                "tool_use",
                {"name": event["name"], "input": event["data"].get("input"), "id": event.get("run_id")},
            )
        elif kind == "on_tool_end":
            output = event["data"].get("output")
            text = str(getattr(output, "content", output))
            if len(text) > 4000:
                text = text[:4000] + "…(truncated)"
            yield ("tool_result", {"tool_use_id": event.get("run_id"), "text": text})
    yield ("done", {})


async def run_once(prompt: str) -> str:
    """Run a single prompt to completion, return concatenated final assistant text."""
    parts: list[str] = []
    async for event_type, payload in stream_events(prompt):
        if event_type == "assistant_text":
            parts.append(payload["text"])
        elif event_type == "tool_use":
            print(f"[tool] {payload['name']} {payload.get('input')}", file=sys.stderr)
    return "".join(parts).strip()


async def repl():
    print("nx-agent. Ctrl-D / Ctrl-C to exit.\n")
    while True:
        try:
            prompt = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not prompt:
            continue
        async for event_type, payload in stream_events(prompt):
            if event_type == "assistant_text":
                sys.stdout.write(payload["text"])
                sys.stdout.flush()
            elif event_type == "tool_use":
                print(f"\n  [tool: {payload['name']}] {payload.get('input')}", file=sys.stderr)
            elif event_type == "done":
                print()


def main() -> None:
    asyncio.run(repl())


if __name__ == "__main__":
    main()
