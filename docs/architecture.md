# Architecture

## The three layers (concept → deepagents mechanism → file)

| Concept layer | deepagents mechanism | In this repo |
| --- | --- | --- |
| **Knowledge** (RAG) | plain LangChain `@tool` over Chroma | `agent/tools/rag.py` |
| **Skills** (deterministic generators) | `SKILL.md` + bundled `scripts/`, loaded via `skills=[".claude/skills/"]`, run via the `run_skill_script` tool | `.claude/skills/*/` |
| **Execution** (CAD) | NX_MCP loaded via `langchain-mcp-adapters`, split into two disjoint tool sets for two subagents | `agent/tools/mcp_nx.py`, `agent/subagents/` |

## Diagram

```mermaid
flowchart TD
    subgraph UI[FastAPI + React control panel]
        A[NL prompt + image upload]
    end
    subgraph INTAKE["Multimodal intake (agent/intake.py) — plain, non-agentic"]
        B[Vision call -> design_intent.schema.json -> intent.json]
    end
    subgraph ORCH["Orchestrator (deepagents / LangGraph)"]
        C[create_deep_agent: system prompt, write_todos, checkpointer]
    end
    subgraph KNOW["Knowledge — rag_search"]
        D[(Chroma: DFM, GD&T, tolerancing, materials, NX conventions)]
    end
    subgraph SKILL["Skills — run_skill_script"]
        E[parametric-bracket, simple-assembly, manufacturing-drawing, dfm-check]
    end
    subgraph MODELER["nx-modeler subagent"]
        F[full NX_MCP tool set: file/sketch/modeling/assembly/drawing/utility]
    end
    subgraph QA["nx-qa subagent — read-only"]
        G[feature-tree, measure, screenshot ONLY]
    end
    subgraph NX["Siemens NX (Windows box, via NX Open API)"]
        H[(live NX session)]
    end
    A --> B --> C
    C --> D
    C -->|task| F
    C -->|task| G
    F --> E
    G --> E
    F --> H
    G --> H
```

## What's live vs. deferred in v1

- **Live:** UI → intake → orchestrator → nx-modeler (build) ⇄ nx-qa (verify) repair loop
  (capped at 3 attempts) → NX_MCP → NX. `parametric-bracket`, `simple-assembly`,
  `manufacturing-drawing`, `dfm-check` skills. General mechanical-design RAG corpus.
- **Deferred:** a domain-specific flagship part (see `roadmap.md`), a true blocking
  `interrupt_on` human-approval gate (v1 uses a soft status-file escalation instead), pgvector
  backend for RAG.

## Why this split is real, not aspirational

- **RAG** is a real LangChain tool (`agent/tools/rag.py`) the orchestrator decides when to
  call — not a hand-rolled context-injection hack.
- **Skills** are deterministic Python (`run(params) -> dict`, returning either a build plan of
  exact NX_MCP tool calls, or DFM findings) run via `run_skill_script`
  (`agent/tools/skills_exec.py`), which only ever imports vetted, bundled scripts under
  `.claude/skills/` — never arbitrary code. This is nx-agent's equivalent of fusion360-agent's
  "geometry is never freehanded by the LLM" guarantee, adapted to NX_MCP's fine-grained
  tool-call architecture (it has no Fusion-style "execute arbitrary code" bridge — see
  `data/knowledge/05_nx_modeling_conventions.md`).
- **The QA/repair loop is the new thing fusion360-agent doesn't have.** `nx-qa` gets an
  explicit, disjoint, read-only tool subset (`agent/tools/mcp_nx.py::READ_ONLY_TOOLS`) — no
  modeling/file-write tools, no `nx_run_journal` (arbitrary NX Open script execution). Its
  verdict is independent of `nx-modeler`'s self-report because it re-derives every fact from
  the live session itself.

## API verification note

deepagents/langgraph/NX_MCP API details in this repo (exact `create_deep_agent` kwargs,
`SubAgent` field names, NX_MCP tool names/signatures) were pulled directly from
`docs.langchain.com`, the deepagents `graph.py` source, and the vendored NX_MCP source
(`src/nx_mcp/tools/*.py`) as of this writing — not guessed. Both libraries move fast; if an
import or call signature here doesn't match your installed version, check that version's own
`examples/`/source before assuming this file is stale in a different way.

## Acceptance criteria

- [ ] `scripts/doctor.py` passes on the Windows box (env, deps, NX_MCP submodule).
- [ ] `scripts/smoke_test.py` builds a plain plate via raw NX_MCP tool calls against real NX —
      first real-NX checkpoint, before trusting anything skill- or QA-loop-related.
- [ ] `parametric-bracket` → `nx-qa` verify → (if needed) repair loop completes end-to-end
      against real NX, converging within 3 attempts on a correctly-specified part.
- [ ] `simple-assembly` snaps a bracket + generic fastener together and `nx_list_components`
      confirms the expected count.
- [ ] `manufacturing-drawing` produces a PDF with 4 views + overall dimensions.
- [ ] No code path can execute anything outside `.claude/skills/*/scripts/` via
      `run_skill_script`, and `nx-qa` never has access to a mutating or arbitrary-script tool.
