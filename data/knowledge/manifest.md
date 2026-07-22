# Knowledge corpus — manifest

Every source in `data/knowledge/` is general mechanical-design knowledge — no SSI-specific or
confidential material lives here (that's a deliberate v1 scope decision; see
`docs/roadmap.md` "flagship part — deferred"). This manifest is the provenance record.

| File | Source | Type | Provenance | Use |
| --- | --- | --- | --- | --- |
| `01_dfm_rules_general.md` | Aggregated general manufacturing-engineering rules of thumb | summary | not a single copyrighted source | backs the `dfm-check` skill's rule engine |
| `02_gdt_asme_y14_5_primer.md` | Ported from `fusion360-agent/data/knowledge/05_asme_y14_5_gdt_primer.md` (paraphrased summary of ASME Y14.5) | summary | public-domain summary, no verbatim copy of the copyrighted standard | grounds GD&T notation in the `manufacturing-drawing` skill |
| `03_tolerancing_and_fits_primer.md` | Aggregated ISO 286 / ISO 2768 concepts | summary | paraphrased, not verbatim standard text | default tolerance grounding when unspecified |
| `04_materials_primer.md` | Aggregated standard materials-engineering reference values | summary | not a single copyrighted source | material defaults / sanity-checking |
| `05_nx_modeling_conventions.md` | This project's own findings (units, coordinate conventions, known NX_MCP gaps) | living document | original, updated as we learn from real NX sessions | grounds both `nx-modeler` and `nx-qa` in actual NX_MCP behavior |

## Adding a new source

1. Add the markdown file under `data/knowledge/` (`.md` only — no PDFs in git).
2. Append a row above with provenance and a non-confidential confirmation.
3. Re-run `make ingest`.

## Hard rules

- If a source's confidentiality status is unclear, **do not add it**.
- Never paste verbatim from copyrighted material; summarize and cite.
- Anything labelled "internal," "proprietary," "ITAR," "export-controlled," "draft," or "NDA"
  never enters this directory — that includes anything SSI-specific until the flagship-part
  decision (see `docs/roadmap.md`) is made and a deliberate second corpus is set up for it.
