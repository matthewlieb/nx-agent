# Tolerancing and fits — general primer

Complements `02_gdt_asme_y14_5_primer.md` (which covers GD&T symbols/datums): this file covers
plain dimensional tolerancing and standard ISO fit classes, for when a part just needs "how
loose/tight should this hole be" answered, not a full feature-control frame.

## ISO fit classes (shaft-and-hole system)

ISO 286 defines fits as a combination of a **hole tolerance class** (upper-case letter, e.g.
`H7`) and a **shaft tolerance class** (lower-case letter, e.g. `g6`). The most common
general-purpose fits:

| Fit | Class | Typical use |
| --- | --- | --- |
| Clearance, sliding | H7/g6 | Sliding/rotating parts that need to move freely with a bit of play — bushings, pins that slide |
| Clearance, close | H7/h6 | Parts that locate but don't need to move — dowel pins, locating bosses |
| Transition | H7/k6 | Light press — needs a mallet, but not a press; keys, some bearing installs |
| Interference, light press | H7/p6 | Press fit; assembled with an arbor press, stays put in service |
| Interference, force | H7/s6 | Permanent assembly; heavy press or heat-shrink installation |

Rule of thumb translation to a plain ± tolerance for a ⌀25 mm hole/shaft (values shrink as
diameter shrinks): H7 ≈ +0.021/0 mm on the hole; g6 ≈ -0.007/-0.020 mm on the shaft.

## General (unstated) tolerance defaults

When a drawing doesn't call out a tolerance for a dimension, ISO 2768 "general tolerances"
apply by convention, keyed to a **tolerance class** (fine/medium/coarse/very coarse) and the
nominal dimension range. Medium (`m`) class is far and away the most common default absent
other context:

| Nominal range (mm) | Medium (m) class ± | Coarse (c) class ± |
| --- | --- | --- |
| 0.5–6 | 0.1 | 0.2 |
| 6–30 | 0.2 | 0.3 |
| 30–120 | 0.3 | 0.5 |
| 120–400 | 0.5 | 0.8 |

## Stack-up basics

When several toleranced dimensions compound (e.g. a bolt pattern spanning 3 separately
toleranced features), the **worst-case stack-up** is the simple sum of individual tolerances;
the **statistical (RSS) stack-up** is the square root of the sum of squares, which is far
tighter but only valid if the individual variations are independent and roughly normally
distributed. Use worst-case for safety-critical or low-volume parts; RSS is appropriate for
high-volume production where statistical process control data backs up the assumption.

## Hard rules for the agent

- **Never invent a specific tolerance value not backed by this table, the GD&T primer, or an
  explicit user statement.** If nothing is specified, apply ISO 2768-m as the default and say
  so explicitly in the design-intent `constraints` field — don't silently assume a tighter or
  looser tolerance.
- Flag any stack-up analysis as worst-case vs. RSS explicitly; don't blend the two silently.

> Provenance: general engineering tolerancing conventions (ISO 286 / ISO 2768 concepts,
> paraphrased, not verbatim standard text — the standards themselves are copyrighted).
