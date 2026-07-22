---
name: parametric-bracket
description: Build a simple rectangular bracket/plate with a hole pattern and edge fillets in NX from a small parameter set (length, width, thickness, hole grid, hole diameter, corner radius). Use this whenever the user asks for a "bracket", "mounting plate", "plate with holes", or similar simple rectangular part — the easiest and best first end-to-end pipeline test since bounding box + hole count + hole diameter are all directly QA-measurable.
---

# parametric-bracket skill

Generate a rectangular bracket/plate: sketch → extrude → hole pattern → fillet/chamfer, entirely
from `scripts/build_bracket.py`'s deterministic geometry — never compute hole positions or
derived dimensions by hand.

## When to use

- "Make a 100x60x5mm bracket with 4 corner holes."
- "I need a mounting plate, 8mm thick, with a 3x2 grid of M6 clearance holes."

If the user hasn't given every parameter, call `rag_search` first (e.g. *"standard M6 clearance
hole diameter"*, *"minimum hole-edge distance sheet metal"*) to ground the defaults, rather than
guessing.

## Parameters (from `data/design_specs/<job_id>/intent.json`)

Required in `dimensions`: `length_mm`, `width_mm`, `thickness_mm`.
Optional (script fills sensible defaults if absent — check `features` for a `hole_pattern` entry):
`hole_diameter_mm`, `hole_rows`, `hole_cols`, `hole_edge_margin_mm`, `corner_radius_mm`.

## How to use

1. Call `run_skill_script` with `script_path="parametric-bracket/scripts/build_bracket.py"`
   and `params` = the relevant fields pulled from `intent.json`. This returns a JSON **build
   plan**: an ordered list of `{"tool": "<nx_mcp tool name>", "args": {...}}` steps — hole
   positions and the corner-radius fillet targets are computed here, not by you.
2. Execute the plan **in order**, one NX_MCP tool call per step, using the exact tool name and
   args given. Do not reorder, skip, or improvise additional steps.
3. After the last step, call `nx_set_view(orientation="isometric")` then `nx_fit_view` then
   `nx_screenshot` with a path under `data/screenshots/`.
4. Report: the plan's step count, the screenshot path, and the final bounding box (call
   `nx_get_bounding_box` yourself to confirm it matches `length_mm × width_mm × thickness_mm`
   before reporting success).

## Hard rules

- **Never** compute hole positions, fillet radii, or the corner-radius trim yourself — always
  get them from the plan returned by `build_bracket.py`.
- If `intent.json` specifies a `base_shape` other than `rectangular_block`, this skill does not
  apply — say so rather than forcing it.
