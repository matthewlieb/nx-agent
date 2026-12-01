# nx-agent — NL / sketch / photo → Siemens NX CAD

An agentic stack that drives Siemens NX to build parts, simple assemblies, and manufacturing
drawings from natural language, sketches, photos, and blueprints — the NX counterpart to the
sibling [fusion360-agent](https://github.com/matthewlieb/fusion360-agent) repo, built on **deepagents** (LangGraph) instead of the Claude
Agent SDK, with an added **QA/repair loop**: a separate, read-only verification agent checks
every build against a structured design-intent spec and DFM rules, and can force up to 3
automatic repair attempts before flagging a model for human review.

> **Status of generated artifacts:** every CAD model this tool produces is an **AI-generated
> draft requiring engineer review**. No code path can actuate physical hardware.

See `docs/architecture.md` for the full diagram and `docs/roadmap.md` for what's deferred
(notably: a domain-specific flagship demo part is an open decision, not yet made).

## Why this runs on Windows

Siemens NX and the NX Open Python API that automates it only run on Windows. If you develop on
a Mac (as this repo was scaffolded), **the entire runtime stack — deepagents orchestrator,
NX_MCP server, and NX itself — has to run on your Windows machine**, not the Mac. There's no
network-transport MCP setup to build for v1: NX_MCP talks to its NX_MCP server over stdio, and
that server has to sit next to a real, running NX session.

**Workflow:** develop and commit on the Mac → push to a git remote → clone/pull on the Windows
box (e.g. via Chrome Remote Desktop into that machine) → run `make dev` there, next to the NX
GUI window.

## Prerequisites

- **Windows machine** with Python **3.10+**, Node **20+**, and **Siemens NX 2300+ (2023+)**
  installed and licensed.
- An **`ANTHROPIC_API_KEY`**.
- Your own **fork of `DreamEnding/NX_MCP`** (see "Vendoring NX_MCP" below) — we extend this
  fork over time (edge-selection, interference checks, etc.), so it's vendored as a git
  submodule pointed at your fork, not a plain clone.

## Quick start (on the Windows box, after cloning this repo)

```bash
# 1. Vendor NX_MCP (one-time; see "Vendoring NX_MCP" below if .gitmodules doesn't exist yet)
make nx-mcp

# 2. Python + frontend deps
make install

# 3. Set your API key + NX install path
cp .env.example .env
# edit .env: ANTHROPIC_API_KEY=..., UGII_BASE_DIR=C:\Program Files\Siemens\NX2300

# 4. Load the RAG corpus
make ingest

# 5. Pre-flight check
make doctor

# 6. Start NX itself, then confirm raw tool calls work before trusting anything else
make smoke-test

# 7. Run the demo
make dev
```

Then open <http://localhost:5173> (on the Windows box, or via Chrome Remote Desktop into it).

## Vendoring NX_MCP

We plan to **add** tools to NX_MCP over time (a proper edge-selection tool, interference
checks, parametric-expression editing — see `docs/roadmap.md`), so it's vendored as a git
submodule pointed at your own fork, not a disposable clone:

```bash
# One-time, from a GitHub account you control:
# 1. Fork https://github.com/DreamEnding/NX_MCP on github.com (web UI — no CLI step needed).
# 2. From this repo's root:
git submodule add https://github.com/<you>/NX_MCP.git vendor/NX_MCP
git commit -m "Vendor NX_MCP as a submodule"
git push
```

After that, `make nx-mcp` (which just runs `git submodule update --init --recursive`) is all
anyone else needs after cloning.

**Windows footgun to know about:** forgetting `git submodule update --init --recursive` after
a fresh clone or pull leaves `vendor/NX_MCP/` empty with no error until something tries to
import from it. `scripts/doctor.py` checks for this explicitly — run `make doctor` after every
pull.

## Repo layout

| Path | Purpose |
| --- | --- |
| `agent/main.py` | Builds the deepagents graph: NX_MCP tools, subagents, filesystem backend, checkpointer |
| `agent/intake.py` | Multimodal intake: sketches/photos/NL → validated `design_intent.schema.json` |
| `agent/subagents/` | `nx-modeler` (full NX_MCP tools) and `nx-qa` (read-only tools only) |
| `agent/tools/` | `mcp_nx.py` (NX_MCP wiring + tool partitions), `rag.py` (Chroma), `skills_exec.py` (vetted-script runner) |
| `agent/prompts/system.md` | Orchestrator system prompt: the build→verify→repair protocol |
| `.claude/skills/` | Deterministic generators: `parametric-bracket`, `simple-assembly`, `manufacturing-drawing`, `dfm-check` |
| `data/knowledge/` | General mechanical-design RAG corpus (DFM, GD&T, tolerancing, materials, NX conventions) |
| `data/design_specs/<job_id>/` | Per-job intent.json, QA reports, status — real files, inspectable/editable mid-job |
| `data/screenshots/`, `data/drawings/` | Served by FastAPI, rendered inline in the UI |
| `vendor/NX_MCP` | Git submodule — your fork of `DreamEnding/NX_MCP` |
| `ui/backend/app.py` | FastAPI: `/api/intake`, `/api/chat` (SSE), `/api/health` |
| `ui/frontend/` | React/Vite control panel |
| `scripts/doctor.py` | Pre-flight check |
| `scripts/smoke_test.py` | First real-NX checkpoint — raw NX_MCP tool calls, no skills/QA |
| `scripts/ingest_knowledge.py` | Loads `data/knowledge/` into Chroma |

## The build → verify → repair loop, in one paragraph

Every job starts from a `data/design_specs/<job_id>/intent.json` (written by `/api/intake`'s
one-shot vision call, or by hand for a text-only prompt). The orchestrator calls `nx-modeler`
to build it, then `nx-qa` — which has **only** read-only NX_MCP tools — to independently
re-measure the live model against that spec and general DFM rules. On FAIL, the orchestrator
re-invokes `nx-modeler` with the deltas; this repeats up to 3 times before the orchestrator
gives up and flags `status.json` with `needs_human_review: true`. See
`docs/architecture.md` and `agent/prompts/system.md` for the full protocol.

## Known limitations (v1)

- NX_MCP's own test suite is fully mocked — `scripts/smoke_test.py` is the first check against
  a real NX Open API session; expect tool-signature surprises there, not in the flagship demo.
- `nx_blend`/`nx_chamfer`'s edge-selection has no verified naming convention upstream (see
  `data/knowledge/05_nx_modeling_conventions.md`) — fillet/chamfer steps in skill build plans
  are best-effort until we extend our NX_MCP fork with a real edge-selection tool.
- The 3-repair-iteration cap (`MAX_REPAIR_ITERATIONS` in `.env`) is a starting guess, not
  derived from anything in deepagents or NX_MCP.
