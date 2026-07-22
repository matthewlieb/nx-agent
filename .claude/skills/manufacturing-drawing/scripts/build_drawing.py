"""Deterministic view/dimension plan for the manufacturing-drawing skill.

NX_MCP's drawing tools are confirmed synchronous (no cloud-job polling, unlike Fusion 360's
drawing export) — so this plan is a single straight-line sequence, not a start/poll/fetch loop.
"""
from __future__ import annotations

DEFAULT_SHEET_SIZE = "A3"
DEFAULT_SCALE = 1.0


def run(params: dict) -> dict:
    body = params["body"]
    bbox = params.get("bounding_box") or {}

    plan: list[dict] = [
        {"tool": "nx_create_drawing", "args": {"name": f"{body}_DWG", "size": DEFAULT_SHEET_SIZE, "scale": DEFAULT_SCALE}},
        {"tool": "nx_add_base_view", "args": {"drawing": f"{body}_DWG", "body": body, "view": "front"}},
        {"tool": "nx_add_projection_view", "args": {"base_view": "front", "direction": "top"}},
        {"tool": "nx_add_projection_view", "args": {"base_view": "front", "direction": "right"}},
        {"tool": "nx_add_projection_view", "args": {"base_view": "front", "direction": "isometric"}},
    ]

    if "x" in bbox:
        plan.append({"tool": "nx_add_dimension", "args": {"view": "front", "object1": f"{body}:left_edge", "object2": f"{body}:right_edge", "dim_type": "linear_horizontal"}})
    if "y" in bbox:
        plan.append({"tool": "nx_add_dimension", "args": {"view": "front", "object1": f"{body}:bottom_edge", "object2": f"{body}:top_edge", "dim_type": "linear_vertical"}})
    if "z" in bbox:
        plan.append({"tool": "nx_add_dimension", "args": {"view": "right", "object1": f"{body}:front_edge", "object2": f"{body}:back_edge", "dim_type": "linear_horizontal"}})

    return {"plan": plan, "sheet_name": f"{body}_DWG"}
