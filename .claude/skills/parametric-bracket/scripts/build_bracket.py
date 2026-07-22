"""Deterministic geometry for the parametric-bracket skill.

Computes a rectangular bracket's sketch + hole-pattern + fillet plan as an ordered list of
NX_MCP tool calls. This is the ONLY place hole positions / derived dimensions get computed —
the calling subagent just executes the plan tool-by-tool, never freehanding the math.

Invoked via the `run_skill_script` tool (agent/tools/skills_exec.py), which imports this
module and calls `run(params)`.
"""
from __future__ import annotations

DEFAULTS = {
    "hole_diameter_mm": 6.5,  # clearance for an M6 fastener
    "hole_edge_margin_mm": 10.0,
    "corner_radius_mm": 3.0,
    "hole_rows": 2,
    "hole_cols": 2,
}


def _hole_positions(length: float, width: float, rows: int, cols: int, margin: float) -> list[tuple[float, float]]:
    """Evenly space a rows x cols hole grid, `margin` mm in from every edge."""
    if rows < 1 or cols < 1:
        raise ValueError("hole_rows and hole_cols must each be >= 1")
    usable_x = length - 2 * margin
    usable_y = width - 2 * margin
    if usable_x < 0 or usable_y < 0:
        raise ValueError(
            f"hole_edge_margin_mm={margin} leaves no room on a {length}x{width}mm plate"
        )
    xs = [margin] if cols == 1 else [margin + i * (usable_x / (cols - 1)) for i in range(cols)]
    ys = [margin] if rows == 1 else [margin + j * (usable_y / (rows - 1)) for j in range(rows)]
    return [(x, y) for y in ys for x in xs]


def run(params: dict) -> dict:
    length = float(params["length_mm"])
    width = float(params["width_mm"])
    thickness = float(params["thickness_mm"])

    hole_diameter = float(params.get("hole_diameter_mm", DEFAULTS["hole_diameter_mm"]))
    hole_edge_margin = float(params.get("hole_edge_margin_mm", DEFAULTS["hole_edge_margin_mm"]))
    corner_radius = float(params.get("corner_radius_mm", DEFAULTS["corner_radius_mm"]))
    rows = int(params.get("hole_rows", DEFAULTS["hole_rows"]))
    cols = int(params.get("hole_cols", DEFAULTS["hole_cols"]))

    holes = _hole_positions(length, width, rows, cols, hole_edge_margin)

    plan: list[dict] = [
        {"tool": "nx_create_sketch", "args": {"plane": "XY", "name": "bracket_profile"}},
        {"tool": "nx_sketch_rectangle", "args": {"x1": 0, "y1": 0, "x2": length, "y2": width}},
        {"tool": "nx_finish_sketch", "args": {}},
        {"tool": "nx_extrude", "args": {"sketch_name": "bracket_profile", "distance": thickness, "direction": "+Z", "boolean": "none"}},
    ]
    for x, y in holes:
        plan.append(
            {"tool": "nx_hole", "args": {"x": x, "y": y, "z": thickness, "diameter": hole_diameter, "depth": thickness}}
        )
    if corner_radius > 0:
        # KNOWN GAP (see docs/roadmap.md): NX_MCP's nx_blend takes an `edges` array of raw
        # edge-name strings with NO resolver behind it (AddEdge(edge_name) is called
        # directly against whatever string you pass) — there is no verified naming
        # convention for "the 4 vertical corner edges of the body just extruded." Until we
        # add a proper edge-selection tool to our NX_MCP fork, this step is a documented
        # placeholder: the modeler subagent should attempt it, and if nx_blend errors or
        # silently no-ops, skip the fillet, report it in its build summary, and let nx-qa's
        # bounding-box check still pass (fillets don't change the bounding box).
        plan.append(
            {
                "tool": "nx_blend",
                "args": {"edges": ["corner_edge_1", "corner_edge_2", "corner_edge_3", "corner_edge_4"], "radius": corner_radius},
            }
        )

    return {
        "plan": plan,
        "expected_bounding_box_mm": {"x": length, "y": width, "z": thickness},
        "expected_hole_count": len(holes),
        "hole_positions_mm": holes,
    }
