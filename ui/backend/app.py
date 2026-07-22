"""FastAPI backend.

Routes:
    GET  /api/health          - env + NX_MCP submodule + NX connectivity check
    POST /api/intake          - multimodal intake: image(s) + NL -> validated intent.json, job_id
    POST /api/chat            - run a prompt through the deepagents graph; stream SSE events

The UI (React panel) uploads images/text to /api/intake, gets a job_id, then calls /api/chat
with a prompt pointing at that job's intent.json. Each SSE event is a small JSON object
describing one transition (assistant_text, tool_use, tool_result, done) — same event-format
convention as fusion360-agent's backend, so the frontend panel needs minimal changes.
"""
from __future__ import annotations

import asyncio
import hmac
import json
import os
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv

# Load .env before agent.main is imported so ANTHROPIC_API_KEY etc. are available to
# anything that reads from os.environ at import time.
load_dotenv()

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import StreamingResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from agent.intake import new_job_id, parse_design_intent, write_job  # noqa: E402
from agent.main import stream_events  # noqa: E402
from agent.tools.mcp_nx import load_nx_tools, nx_mcp_path  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]

app = FastAPI(title="nx-agent backend", version="0.1.0")
_allowed_origins = [
    o.strip() for o in os.environ.get(
        "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",") if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- auth gate for the two internet-reachable routes below -----------------------------
# Once deployed to Railway, /api/chat and /api/intake are publicly reachable — this is a
# shared-secret gate (proportionate for a small-team internal tool), not real user auth.
# See docs/architecture.md "deployment" for the hardening path (Cloudflare Access etc.).
_API_KEY = os.environ.get("NX_AGENT_API_KEY")


def require_api_key(request: Request) -> None:
    if not _API_KEY:
        return  # unset -> local dev, no gate (matches pre-deployment behavior)
    provided = request.headers.get("x-nx-agent-key", "")
    if not hmac.compare_digest(provided, _API_KEY):
        raise HTTPException(status_code=401, detail="missing or invalid X-NX-Agent-Key")

SCREENSHOT_DIR = REPO_ROOT / "data" / "screenshots"
DRAWINGS_DIR = REPO_ROOT / "data" / "drawings"
DESIGN_SPECS_DIR = REPO_ROOT / "data" / "design_specs"
for d in (SCREENSHOT_DIR, DRAWINGS_DIR, DESIGN_SPECS_DIR):
    d.mkdir(parents=True, exist_ok=True)
app.mount("/api/screenshots", StaticFiles(directory=str(SCREENSHOT_DIR)), name="screenshots")
app.mount("/api/drawings", StaticFiles(directory=str(DRAWINGS_DIR)), name="drawings")


# Cached remote-NX_MCP reachability check — actually calling load_nx_tools() (a network round
# trip through the tunnel + auth proxy + supergateway) on every health-check hit would hammer
# the bridge, so cache the result briefly.
_remote_check_cache: dict = {"ok": None, "error": None, "checked_at": 0.0}
_REMOTE_CHECK_TTL_S = 30.0


async def _check_nx_mcp_remote() -> tuple[bool, str | None]:
    now = time.monotonic()
    if now - _remote_check_cache["checked_at"] < _REMOTE_CHECK_TTL_S:
        return _remote_check_cache["ok"], _remote_check_cache["error"]
    try:
        tools = await asyncio.wait_for(load_nx_tools(), timeout=10.0)
        _remote_check_cache.update(ok=True, error=None, checked_at=now)
        return True, f"{len(tools)} tools reachable"
    except Exception as e:  # noqa: BLE001 - health check, report any failure mode
        _remote_check_cache.update(ok=False, error=repr(e), checked_at=now)
        return False, repr(e)


@app.get("/api/health")
async def health() -> dict:
    transport = os.environ.get("NX_MCP_TRANSPORT", "stdio")
    if transport == "http":
        nx_mcp_ok, nx_mcp_error = await _check_nx_mcp_remote()
    else:
        try:
            nx_mcp_ok = nx_mcp_path().exists()
            nx_mcp_error = None
        except FileNotFoundError as e:
            nx_mcp_ok = False
            nx_mcp_error = str(e)
    return {
        "ok": True,
        "anthropic_key_set": bool(os.environ.get("ANTHROPIC_API_KEY", "").startswith("sk-")),
        "model": os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6"),
        "nx_mcp_transport": transport,
        "ugii_base_dir_set": bool(os.environ.get("UGII_BASE_DIR")),
        "nx_mcp_reachable": nx_mcp_ok,
        "nx_mcp_error": nx_mcp_error,
        "rag_backend": os.environ.get("RAG_BACKEND", "chroma"),
    }


@app.post("/api/intake", dependencies=[Depends(require_api_key)])
async def intake(text: str = Form(""), images: list[UploadFile] = File(default=[])) -> dict:
    """Accept image(s) + NL text, run the one-shot vision intake call, persist intent.json,
    and return the job_id the frontend then points /api/chat at."""
    tmp_paths: list[Path] = []
    try:
        for upload in images:
            suffix = Path(upload.filename or "image.png").suffix or ".png"
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(await upload.read())
                tmp_paths.append(Path(tmp.name))

        intent = parse_design_intent(tmp_paths, text)
        job_id = new_job_id()
        job_dir = write_job(job_id, intent, tmp_paths)
        return {"job_id": job_id, "intent": intent, "job_dir": str(job_dir.relative_to(REPO_ROOT))}
    finally:
        for p in tmp_paths:
            p.unlink(missing_ok=True)


class ChatRequest(BaseModel):
    prompt: str
    thread_id: str = "default"


def _sse(event: dict) -> str:
    return f"data: {json.dumps(event, default=str)}\n\n"


@app.post("/api/chat", dependencies=[Depends(require_api_key)])
async def chat(req: ChatRequest) -> StreamingResponse:
    async def gen():
        try:
            async for event_type, payload in stream_events(req.prompt, thread_id=req.thread_id):
                yield _sse({"type": event_type, **payload})
        except Exception as e:
            yield _sse({"type": "error", "error": repr(e)})

    return StreamingResponse(gen(), media_type="text/event-stream")
