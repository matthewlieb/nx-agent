---
name: simple-assembly
description: Assemble two or more existing NX parts (e.g. a generated bracket plus a mating plate or generic fasteners) using NX's assembly tools — add components, apply mates, reposition. Use this whenever the user's request implies more than one distinct component going together, e.g. "bolt this bracket to a mounting plate" or "assemble the bracket with 4 bolts". This is the direct answer to "simple assemblies" — nothing else in this repo covers multi-component assembly.
---

# simple-assembly skill

Snap two or more component `.prt` files together using NX's four assembly tools
(`nx_add_component`, `nx_mate_component`, `nx_list_components`, `nx_reposition_component`),
driven by `scripts/build_assembly.py`'s deterministic mate plan — never guess mate offsets
or component order yourself.

## When to use

- `intent.json`'s `kind` is `"assembly"` and `assembly_components` lists 2+ components.
- Each `assembly_components[i].source_skill` names another skill (e.g. `parametric-bracket`)
  that must run FIRST to produce that component's `.prt` file, or is a stock part already on
  disk.

## How to use

1. Confirm every component this assembly needs already exists as a `.prt` file. If an entry's
   `source_skill` hasn't been built yet, invoke that skill first (e.g. `parametric-bracket`),
   `nx_save_as` its result to a path under `data/design_specs/<job_id>/parts/<name>.prt`, then
   come back to this skill.
2. Call `run_skill_script` with `script_path="simple-assembly/scripts/build_assembly.py"` and
   `params={"components": intent["assembly_components"]}`. This returns an ordered plan of
   `{"tool": "nx_add_component"|"nx_mate_component"|"nx_reposition_component", "args": {...}}`
   steps — mate offsets and add-order are computed here, not by you.
3. Execute the plan in order.
4. Call `nx_list_components` yourself afterward and confirm the count matches
   `len(assembly_components)` before reporting success.
5. Screenshot (`nx_set_view(orientation="isometric")` → `nx_fit_view` → `nx_screenshot`).

## Hard rules

- **Never** invent a mate offset or component add-order — always use the plan from
  `build_assembly.py`.
- If `mate_type` for a component is `"none"`, still add it via `nx_add_component` but skip
  the mate step for that one (e.g. loose fasteners staged nearby, not yet constrained).
