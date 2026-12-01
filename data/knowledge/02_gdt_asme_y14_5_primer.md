# GD&T — ASME Y14.5 primer (non-confidential summary)

**ASME Y14.5** is the American standard for *Geometric Dimensioning and Tolerancing* (GD&T). It defines the symbols, control frames, and rules engineers use to communicate part geometry, tolerances, and inspection requirements to a manufacturer. For an SSI procurement document, GD&T is the language the supplier expects to see — bare ± dimensions on a drawing leave too much undefined to be inspectable.

## Why GD&T (vs. plain plus/minus tolerances)

- **Functional intent first.** A ±0.1 mm tolerance on a hole position doesn't say whether the part still works if the hole is shifted in X vs. Y. GD&T's position tolerance with datum references says exactly when the part is acceptable.
- **Datum reference frames.** Every controlled feature is referenced to one or more datums (A, B, C), defining the coordinate system the inspector uses. Without datums, two CMM inspectors get different "pass/fail" answers on the same part.
- **Material condition modifiers.** `Ⓜ` (maximum material condition / MMC) lets a position tolerance grow as the feature gets smaller — directly tied to fit-and-function, and almost always cheaper to produce.

## The symbols you'll see most often

| Symbol | Name | Type | Typical use |
|---|---|---|---|
| `⌀` | Diameter | Modifier | Diameter on a cylindrical feature |
| `□` | Square | Modifier | Square cross-section |
| `R` | Radius | Modifier | Fillet or arc radius |
| `▱` (flag) | Flatness | Form | "This surface lies between two parallel planes 0.05 mm apart" |
| `⊙` | Circularity | Form | Round cross-section without datum |
| `Ⓢ` (with line through) | Cylindricity | Form | Round + straight along axis |
| `―` | Straightness | Form | A line element, edge, or axis is straight |
| `⊥` | Perpendicularity | Orientation | At 90° to a datum |
| `∥` | Parallelism | Orientation | Parallel to a datum |
| `∠` | Angularity | Orientation | At a specified angle to a datum |
| `⊕` | Position (true position) | Location | A feature's center lies within a tolerance zone centered on the basic dimension |
| `◎` | Concentricity | Location | Axes coincident (rarely used; "position of a feature of size" is preferred) |
| `⌒` | Profile of a line | Profile | A 2D curve is within a profile zone |
| `⌓` | Profile of a surface | Profile | A 3D surface is within a profile zone |
| `↗` | Circular runout | Runout | Composite of position + form around an axis |
| `↗↗` | Total runout | Runout | Composite over the full surface |

## Material condition modifiers (the right column inside a feature-control frame)

| Modifier | Meaning |
|---|---|
| `Ⓜ` | Maximum material condition (MMC) — tolerance grows as feature shrinks. Use on holes and shafts that fit together. |
| `Ⓛ` | Least material condition (LMC) — tolerance grows as feature grows. Use when wall thickness or stress matters. |
| RFS (default, no modifier) | Regardless of feature size — the tolerance is always the stated value. |

## Datum reference frame (DRF)

A datum reference frame is up to **three mutually perpendicular datum features** (typically labeled A, B, C). They define the coordinate system the inspector uses, and the order matters:

- **Primary datum (A)** — establishes 3 points of contact (a plane). Constrains 3 degrees of freedom.
- **Secondary datum (B)** — establishes 2 points of contact. Constrains 2 more degrees of freedom.
- **Tertiary datum (C)** — 1 point of contact. Constrains the final degree of freedom.

A feature-control frame reads like: `⊕ ⌀0.2 Ⓜ A B Ⓜ C` — "true position, ⌀0.2 mm tolerance zone at MMC, referenced to datum A primary, datum B at MMC, datum C tertiary."

## Common procurement-document patterns

When a buyer specifies a feature in an RFP or drawing, it typically writes:

```
HOLE PATTERN — 16x ⌀6.0±0.05  ⊕ ⌀0.1 Ⓜ A B C
SURFACE FINISH — Ra 0.8 (interior), Ra 1.6 (exterior)
PERPENDICULARITY — Mounting face ⊥ 0.05 A
FLATNESS — Sealing face ▱ 0.02
DATUMS — A: bottom face, B: ⌀ datum (largest cylindrical feature), C: secondary mounting hole
```

That packages: feature, nominal, ±, geometric tolerance, datum order. A supplier with NQA-1 / ISO 9001 QA can inspect against that on a CMM and unambiguously pass/fail.

## Hard rules for the agent

- **Never invent GD&T values.** Tolerances, datum schemes, and material condition modifiers must come from the engineer, the corpus, or the user — not be guessed.
- **Always cite ASME Y14.5** when emitting GD&T notation in an RFP or drawing annotation. The supplier needs to know which revision (Y14.5-2018 is the current standard at time of writing) the document is referenced to.
- **Don't promise inspectability** for tolerances that aren't measurable at supplier scale (e.g., 0.001 mm on a 1 m feature). If a tolerance looks unrealistic, flag it for engineer review rather than including it.

> Provenance: paraphrased from the publicly described scope of ASME Y14.5 and common procurement-document conventions. The standard itself is copyrighted by ASME; only conceptual summary content lives here. No verbatim text from the standard.
