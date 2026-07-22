---
name: manufacturing-drawing
description: Generate a dimensioned NX engineering drawing (front/top/right/iso views + key dimensions) of the active part or assembly and export it as PDF, for procurement or shop-floor use. Use whenever the user asks for a "drawing", "manufacturing drawing", "engineering drawing", "shop drawing", or "drawing for procurement". Confirmed synchronous in NX_MCP — no async job-polling needed (unlike Fusion 360's cloud-based drawing export).
---

# manufacturing-drawing skill

Drive NX_MCP's 5 drawing tools (`nx_create_drawing`, `nx_add_base_view`,
`nx_add_projection_view`, `nx_add_dimension`, `nx_export_drawing_pdf`) via
`scripts/build_drawing.py`'s deterministic view/dimension plan.

## When to use

Invoke whenever the user asks for a drawing of the currently active body/assembly, or
`intent.json.needs_manufacturing_drawing` is `true`.

## How to use

1. Call `run_skill_script` with `script_path="manufacturing-drawing/scripts/build_drawing.py"`
   and `params={"body": <active body name>, "bounding_box": <from nx_get_bounding_box>}`. This
   returns an ordered plan: create the sheet, add a front base view, project top/right/iso
   views from it, then dimension overall length/width/height off the bounding box.
2. Execute the plan in order.
3. Call `nx_export_drawing_pdf` with a path under `data/drawings/<job_id>.pdf`.
4. If any GD&T callouts were requested, query `rag_search` first (e.g. *"ASME Y14.5 datum
   reference frame position tolerance"*) and pass the retrieved notation into the relevant
   `nx_add_dimension` call's `dim_type` — never invent GD&T symbols/notation.

## Hard rules

- **Never hand-place views or dimensions** — always follow the plan from `build_drawing.py`.
- Every drawing is an **AI-generated draft** — say so in your reply, same as any other output.
- Pull GD&T notation only from the RAG corpus (`02_gdt_asme_y14_5_primer.md`), never invented.
