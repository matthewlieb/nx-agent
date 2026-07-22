# Common engineering materials — general primer

Quick-reference for the modeler/QA subagents when a user names a material (or when a default
needs grounding) — not a substitute for a real materials engineer's sign-off.

| Material | Class | Approx. yield strength | Machinability | Common use |
| --- | --- | --- | --- | --- |
| 6061-T6 aluminum | Aluminum alloy | ~276 MPa | Excellent — the default "just aluminum" choice | General brackets, housings, non-critical structural parts |
| 7075-T6 aluminum | Aluminum alloy | ~503 MPa | Good, more tool wear than 6061 | Higher-strength structural parts, aerospace-adjacent |
| 1018 steel | Low-carbon steel | ~370 MPa | Excellent (a "free-machining" reference grade) | General-purpose steel parts, not heat-treated |
| 4140 steel | Alloy steel | ~655 MPa (annealed; much higher heat-treated) | Good, harder than 1018 | Shafts, fasteners, higher-strength structural parts |
| 304 stainless | Austenitic stainless | ~215 MPa | Fair — gummy, work-hardens, needs sharp tools/coolant | Corrosion resistance, food/medical/chemical exposure |
| 316 stainless | Austenitic stainless | ~205 MPa | Fair, similar to 304 | Higher corrosion resistance (chloride/marine environments) than 304 |
| ABS (plastic) | Thermoplastic | ~40 MPa | N/A (molded/printed, not machined) | Prototypes, low-load housings, 3D-printed parts |
| Delrin / Acetal (POM) | Thermoplastic | ~70 MPa | Good — machines cleanly, low friction | Bushings, gears, low-friction wear parts |

## Notes for the agent

- **6061-T6 aluminum is the reasonable default** when a user says "aluminum" without a specific
  alloy/temper, and when nothing else in `intent.json` implies a higher-strength requirement.
- **Do not infer a heat-treat condition** (e.g. "T6") that wasn't stated — if unclear, note the
  base alloy only and flag the temper as unspecified in `constraints`.
- Strength values above are **rough references for sanity-checking, not certified material
  properties** — never present them as a substitute for a real materials datasheet in an
  actual procurement document.

> Provenance: widely published, non-proprietary engineering material reference values
> (aggregated from standard materials-engineering references, not a single copyrighted source).
