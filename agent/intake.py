"""Multimodal intake: sketches / photos / drawings / NL -> validated design-intent JSON.

This is deliberately a **plain, non-agentic** function — one (or a few, on schema-validation
retry) direct Anthropic API calls — not a deepagents tool or subagent. Subagents in deepagents
are stateless one-shot calls; they can't be "corrected mid-task" the way a plain retryable
function can. Keeping intake outside the graph also gives a free human-in-the-loop checkpoint:
a person can open and edit the written intent.json before the modeler subagent ever runs.

Exposes:
    parse_design_intent(image_paths, nl_prompt) -> dict   - validated design-intent dict
    write_job(job_id, intent, image_paths) -> Path         - persists intent.json + images
    new_job_id() -> str
"""
from __future__ import annotations

import base64
import json
import mimetypes
import os
import shutil
import uuid
from pathlib import Path

import anthropic
import jsonschema

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REPO_ROOT / "agent" / "schemas" / "design_intent.schema.json"
DESIGN_SPECS_DIR = REPO_ROOT / "data" / "design_specs"
MAX_SCHEMA_RETRIES = 3

_SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

_SYSTEM_PROMPT = """You are a mechanical-design intake parser. Given natural language and \
optional sketches/photos/blueprints, extract a structured design-intent specification.

Respond with ONLY a single JSON object matching this JSON Schema — no prose, no markdown \
fences, no commentary:

{schema}

Rules:
- If a dimension isn't stated or shown, omit it from `dimensions` rather than guessing a value.
- `base_shape` is "custom_profile" only when the geometry genuinely can't be described as a \
  rectangular block or cylinder with features on top (e.g. a hyperbolic magnet pole profile) \
  — in that case say so in `summary` and list what's missing in `constraints`.
- Never invent tolerances or materials that weren't stated or clearly shown (e.g. a title block).
- `kind` is "assembly" only if more than one distinct component/part is described.
""".format(schema=json.dumps(_SCHEMA, indent=2))


def new_job_id() -> str:
    return uuid.uuid4().hex[:12]


def _image_block(path: Path) -> dict:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/png"
    data = base64.standard_b64encode(path.read_bytes()).decode("ascii")
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": mime, "data": data},
    }


def parse_design_intent(image_paths: list[Path], nl_prompt: str) -> dict:
    """Call the vision model once (retrying on schema-validation failure) and return a dict
    that validates against agent/schemas/design_intent.schema.json.
    """
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    model = os.environ.get("INTAKE_MODEL", "claude-sonnet-4-6")

    content: list[dict] = [_image_block(p) for p in image_paths]
    content.append({"type": "text", "text": nl_prompt or "(no additional text provided)"})

    last_error: Exception | None = None
    for attempt in range(1, MAX_SCHEMA_RETRIES + 1):
        messages = [{"role": "user", "content": content}]
        if last_error is not None:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"Your previous response failed schema validation: {last_error}\n"
                        "Return ONLY the corrected JSON object."
                    ),
                }
            )
        resp = client.messages.create(
            model=model,
            max_tokens=2048,
            system=_SYSTEM_PROMPT,
            messages=messages,
        )
        raw_text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")
        try:
            candidate = json.loads(raw_text)
            jsonschema.validate(candidate, _SCHEMA)
            return candidate
        except (json.JSONDecodeError, jsonschema.ValidationError) as e:
            last_error = e
            continue

    raise RuntimeError(
        f"design intent did not validate after {MAX_SCHEMA_RETRIES} attempts: {last_error}"
    )


def write_job(job_id: str, intent: dict, image_paths: list[Path]) -> Path:
    """Persist intent.json + copies of the source images under data/design_specs/<job_id>/."""
    job_dir = DESIGN_SPECS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    source_images = []
    for p in image_paths:
        dest = job_dir / p.name
        shutil.copyfile(p, dest)
        source_images.append(p.name)
    intent = {**intent, "source_images": source_images}

    (job_dir / "intent.json").write_text(json.dumps(intent, indent=2), encoding="utf-8")
    (job_dir / "status.json").write_text(
        json.dumps({"needs_human_review": False, "attempts": 0, "history": []}, indent=2),
        encoding="utf-8",
    )
    return job_dir
