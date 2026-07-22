"""Deterministic DFM rule engine. Pure function over already-measured facts — never touches
NX itself. Backed by data/knowledge/01_dfm_rules_general.md; keep the two in sync.
"""
from __future__ import annotations

# rule-of-thumb minimum wall thickness by rough process/material class, in mm. Conservative
# defaults for common machined-and-cast metals; see data/knowledge/01_dfm_rules_general.md
# for the reasoning and citations.
MIN_WALL_THICKNESS_MM = {
    "machined_aluminum": 0.8,
    "machined_steel": 0.5,
    "sheet_metal": 1.0,
    "default": 1.0,
}
MIN_HOLE_EDGE_DISTANCE_FACTOR = 1.5  # x hole diameter, rule-of-thumb minimum edge distance
MAX_HOLE_DEPTH_TO_DIAMETER_RATIO = 8.0  # beyond this, drilling/tolerance risk rises sharply


def _material_class(material: str | None) -> str:
    if not material:
        return "default"
    m = material.lower()
    if "aluminum" in m or "6061" in m:
        return "machined_aluminum"
    if "steel" in m or "4140" in m:
        return "machined_steel"
    return "default"


def run(params: dict) -> dict:
    measured = params.get("measured", {})
    material_class = _material_class(params.get("material"))
    findings: list[dict] = []

    min_wall = MIN_WALL_THICKNESS_MM[material_class]
    wall_thickness = measured.get("min_wall_thickness_mm")
    if wall_thickness is not None and wall_thickness < min_wall:
        findings.append(
            {
                "rule": "min_wall_thickness",
                "severity": "violation",
                "detail": f"measured min wall {wall_thickness}mm < {min_wall}mm minimum for {material_class}",
            }
        )

    for hole in measured.get("holes", []):
        diameter = hole.get("diameter_mm")
        edge_distance = hole.get("edge_distance_mm")
        depth = hole.get("depth_mm")
        if diameter and edge_distance is not None:
            min_edge = diameter * MIN_HOLE_EDGE_DISTANCE_FACTOR
            if edge_distance < min_edge:
                findings.append(
                    {
                        "rule": "min_hole_edge_distance",
                        "severity": "violation",
                        "detail": f"hole {hole.get('name', '?')}: edge distance {edge_distance}mm < {min_edge}mm (1.5x diameter {diameter}mm)",
                    }
                )
        if diameter and depth and (depth / diameter) > MAX_HOLE_DEPTH_TO_DIAMETER_RATIO:
            findings.append(
                {
                    "rule": "hole_depth_to_diameter_ratio",
                    "severity": "warning",
                    "detail": f"hole {hole.get('name', '?')}: depth/diameter ratio {depth / diameter:.1f} exceeds {MAX_HOLE_DEPTH_TO_DIAMETER_RATIO}",
                }
            )

    if not findings:
        findings.append({"rule": "dfm_summary", "severity": "info", "detail": "no rule violations found"})

    return {"findings": findings}
