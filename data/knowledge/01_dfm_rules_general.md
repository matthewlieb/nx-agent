# Design-for-Manufacturing (DFM) rules — general primer

Rules of thumb the `dfm-check` skill's rule engine (`.claude/skills/dfm-check/scripts/dfm_rules.py`)
encodes. Keep the two in sync — this file is the human-readable rationale/citation source;
the script is the deterministic, machine-checked version `nx-qa` actually runs.

## Minimum wall thickness

| Process / material | Rule of thumb minimum | Why |
| --- | --- | --- |
| Machined aluminum (6061, 7075) | 0.8 mm | Thinner walls chatter/deflect under cutting load; risk of warping on release from stock. |
| Machined steel (4140, 1018) | 0.5 mm | Steel is stiffer per unit thickness than aluminum, tolerates thinner sections, but tool access still limits practical minimums. |
| Sheet metal (any) | 1x material gauge minimum, no thinning features below gauge | Forming/stamping operations can't locally thin material without tearing. |
| Injection-molded plastic | 0.8–3 mm depending on resin, prefer uniform thickness | Uneven wall thickness causes sink marks and warping as it cools unevenly. |

## Hole-edge distance

Rule of thumb: **minimum edge distance ≥ 1.5x hole diameter**, center to nearest edge. Below
this, drilling/tapping risks breaking through the side wall, and the material between hole and
edge is a stress-concentration risk in service.

## Hole depth-to-diameter ratio

Standard twist drills lose accuracy and are prone to walking/breaking past **~8:1 depth to
diameter**. Beyond that, flag for a different process (gun drilling, EDM) rather than a
standard drilled hole.

## Draft angles (for cast or molded parts only — not relevant to pure machining)

**1–2° minimum draft** on any vertical wall of a part that needs to release from a mold or
casting die. Machined parts from solid stock don't need draft.

## Aspect-ratio limits (thin, tall features)

A thin wall or rib taller than **~10x its thickness** is prone to vibration/chatter during
machining and to warping/cracking in service. Flag for review rather than building as-spec'd.

## Hard rules for the agent

- **Never invent a DFM threshold not in this table or `dfm_rules.py`.** If a material or
  process isn't covered, query for it explicitly (a human should confirm) rather than
  defaulting silently.
- A **violation** (wall too thin, hole too close to an edge, etc.) is a valid reason for the
  `nx-qa` subagent to return `verdict: "FAIL"` even if the part otherwise matches
  `intent.json` exactly — DFM correctness is part of "verified," not a separate concern.
- A **warning** (e.g. a high depth/diameter ratio within tolerance) should be reported but
  does not by itself force a FAIL.

> Provenance: general machining/manufacturing engineering rules of thumb, not sourced from
> any single proprietary or copyrighted standard. Treat as a reasonable starting table, not
> a substitute for a real DFM review by a manufacturing engineer.
