# Roadmap

## Flagship part — deferred (decide after the generic pipeline works)

v1 deliberately ships only generic skills (`parametric-bracket`, `simple-assembly`,
`manufacturing-drawing`, `dfm-check`) and a general mechanical-design RAG corpus. A
domain-specific flagship demo part is an open decision, not yet made. The selection criteria:

- **Fully specified.** Public, non-confidential dimensions and a documented build sequence.
- **Strong QA ground truth.** Features the read-only QA agent can measure directly, such as a
  bore radius, a hole pattern or an N-fold symmetry.
- **Comparable across CAD backends.** Ideally the same part family fusion360-agent builds, for
  an apples-to-apples comparison.

Revisit once `parametric-bracket` → `simple-assembly` → the QA/repair loop are proven end-to-end
against real NX on the Windows box.

## v2 candidates

- **True blocking human-approval gate mid-loop.** v1's escalation after 3 failed repairs is a
  soft status-file flag + a plain chat message. A real `interrupt_on` + checkpointer-backed
  pause (e.g. "wait for a human to approve before repair attempt 2") is a natural v2 — the
  checkpointer is already wired in `agent/main.py` for exactly this.
- **Durable checkpointer.** `MemorySaver` (dev-only, in-process) should become something that
  survives a backend restart mid-job once this moves past a single-operator demo.
- **pgvector backend** for the RAG corpus, mirroring fusion360-agent's roadmap adapter
  (`agent/tools/rag.py::PgVectorStore`) — not needed at this corpus's size.
- **Extend NX_MCP** (our fork, `vendor/NX_MCP`) with:
  - A proper edge-selection tool for `nx_blend`/`nx_chamfer` (see
    `data/knowledge/05_nx_modeling_conventions.md` "known gap" — the upstream tool has no
    resolver behind its `edges` string array).
  - Interference/clearance checks for `simple-assembly` beyond what basic bounding-box/mate
    checks give `nx-qa` today.
  - Parametric expression editing beyond `nx_edit_feature`'s current surface, if repair
    attempts need finer control than delete-and-rebuild.
  - Upstream anything broadly useful back to `DreamEnding/NX_MCP` as a PR.
- **Network transport for NX_MCP**, only if the orchestrator ever needs to run somewhere other
  than the same Windows box as NX itself (not needed today — see `README.md` "Windows setup").

## Explicitly out of scope for now

- No code path actuates physical hardware — this is a CAD-generation tool, full stop.
- No confidential, proprietary, ITAR, or export-controlled content in `data/knowledge/` (see
  its `manifest.md`).
