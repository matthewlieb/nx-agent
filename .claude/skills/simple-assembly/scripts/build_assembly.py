"""Deterministic mate-plan builder for the simple-assembly skill.

Turns intent.json's `assembly_components` list into an ordered list of NX_MCP assembly tool
calls. Component add-order and mate application order are decided here (dependency-safe:
never mate a component to one that hasn't been added yet), not left to the LLM.
"""
from __future__ import annotations

VALID_MATE_TYPES = {"coincident", "concentric", "distance", "parallel", "none"}


def run(params: dict) -> dict:
    components = params["components"]
    if not components:
        raise ValueError("assembly_components is empty — nothing to assemble")

    added_names: set[str] = set()
    plan: list[dict] = []

    for comp in components:
        name = comp["name"]
        part_path = comp.get("part_path") or comp.get("source_skill_output")
        if not part_path:
            raise ValueError(
                f"component '{name}' has no part_path — build its source skill and nx_save_as "
                "it first, per SKILL.md step 1"
            )
        plan.append({"tool": "nx_add_component", "args": {"part_path": part_path, "name": name}})
        added_names.add(name)

        mate_type = comp.get("mate_type", "none")
        if mate_type not in VALID_MATE_TYPES:
            raise ValueError(f"unknown mate_type '{mate_type}' for component '{name}'")
        if mate_type == "none":
            continue

        reference = comp.get("mate_reference")
        if not reference:
            raise ValueError(f"component '{name}' has mate_type={mate_type} but no mate_reference")
        # dependency check: the referenced component must already be in the assembly
        ref_component = reference.split(".", 1)[0]
        if ref_component not in added_names:
            raise ValueError(
                f"component '{name}' mates against '{ref_component}', which hasn't been added "
                "yet — reorder assembly_components so references come first"
            )

        plan.append(
            {
                "tool": "nx_mate_component",
                "args": {
                    "component": name,
                    "mate_type": mate_type,
                    "references": [reference],
                    "offset": comp.get("mate_offset", 0.0),
                },
            }
        )

    return {"plan": plan, "expected_component_count": len(components)}
