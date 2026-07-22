# NX Open Python API / NX_MCP conventions and gotchas

Living document — append to this as the `nx-modeler` and `nx-qa` subagents discover real NX
behavior on the Windows box. Empty sections below are placeholders for the first real-NX
session (see `docs/roadmap.md` "first real-NX smoke test"), not guesses.

## Units

NX_MCP tool calls (`nx_extrude`, `nx_sketch_line`, etc.) take plain numbers with **no explicit
unit tag** — the unit is whatever the part file was created with (`nx_create_part`'s `units`
param, default likely millimeters; confirm on first real session). All skill scripts in this
repo assume **millimeters** throughout; if a part is opened/created in inches, convert before
calling any tool, don't silently pass inch values into an mm-expecting call.

## Coordinate system / sketch planes

`nx_create_sketch`'s `plane` parameter takes `"XY"`, `"XZ"`, or `"YZ"` (the three principal
datum planes). Sketch-local `x1/y1/x2/y2` coordinates in `nx_sketch_line` /
`nx_sketch_rectangle` / `nx_sketch_arc` are 2D coordinates **within that sketch's plane**, not
3D model-space coordinates — confirm the plane's origin/orientation convention against a real
NX session before assuming a sketch-plane rectangle at (0,0)-(L,W) lands where a script expects.

## Known gap: edge selection for `nx_blend` / `nx_chamfer`

The vendored NX_MCP's `nx_blend`/`nx_chamfer` tools take an `edges` array of raw name strings
passed directly to `builder.AddEdge(edge_name)` — **there is no resolver behind this** (verified
by reading `src/nx_mcp/tools/modeling.py` and `src/nx_mcp/utils/selection.py`: the selection
resolver only matches Features/Bodies/Curves by name, not individual edges). Until we add a
proper edge-selection tool to our NX_MCP fork (e.g. "vertical edges of body X", "edges adjacent
to face Y"), fillet/chamfer steps in skill build plans are best-effort — a build script should
treat their failure as non-fatal (log it, don't abort the whole build) since fillets/chamfers
don't change the bounding box, hole count, or volume that `nx-qa`'s core checks rely on.

## First real-NX session findings

_(populate after `scripts/smoke_test.py` runs against a live NX instance on the Windows box —
document unit defaults, sketch-plane origin behavior, drawing-tool sheet-size options, and any
tool signature surprises here, the same way fusion360-agent's skill scripts document
Fusion-specific workarounds inline.)_

## Hard rules for the agent

- **Never assume a tool behaves like its Fusion 360 equivalent.** NX_MCP's tool surface is
  fine-grained (discrete sketch/modeling calls), not an arbitrary-code-execution bridge — read
  this file and `agent/tools/mcp_nx.py`'s tool list before assuming a capability exists.
