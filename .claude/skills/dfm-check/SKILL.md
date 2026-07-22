---
name: dfm-check
description: Run deterministic design-for-manufacturing rule checks (minimum wall thickness, hole-edge distance, aspect-ratio limits) against measured geometry facts. Used ONLY by the nx-qa subagent as part of its verification pass — never invoked by nx-modeler. Never let the LLM freehand DFM judgment calls; this skill's rule engine is the deterministic source of truth.
---

# dfm-check skill

`nx-qa` calls this after gathering measurements (bounding box, feature list, distances) from
the live NX session — it is a pure rule-check over numbers already measured, not a tool that
touches NX itself.

## When to use

Every QA pass, right after `nx-qa` has independently measured the model, and before writing
`qa_report_<n>.json`.

## How to use

1. Gather the facts `dfm_rules.py` needs from your own read-only measurements: bounding box
   (`nx_get_bounding_box`), feature list (`nx_list_features`), and any specific
   distances/volumes relevant to `intent.json`'s `constraints`.
2. Call `run_skill_script` with `script_path="dfm-check/scripts/dfm_rules.py"` and
   `params={"measured": {...your facts...}, "material": intent.get("material")}`.
3. It returns `{"findings": [{"rule": ..., "severity": "info"|"warning"|"violation", "detail": ...}]}`.
   Fold every `"violation"` into your `qa_report_<n>.json`'s `dfm_findings` and treat any
   violation as a reason for overall `verdict: "FAIL"`, even if the intent-spec comparison
   alone would have passed. `"warning"`s go in the report but don't force a FAIL on their own.
4. If a rule needs a threshold not in `dfm_rules.py`'s built-in table (e.g. an unusual
   material), call `rag_search` (e.g. *"minimum wall thickness aluminum machining"*) first and
   pass the retrieved value into `params` rather than letting `dfm_rules.py` silently default.

## Hard rules

- **Never** render a DFM verdict yourself in prose — always run the rule engine and report
  exactly what it returns. If you disagree with a rule, that's a reason to flag it back to a
  human, not to override it.
