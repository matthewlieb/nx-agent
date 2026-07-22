"""Thin, self-owned auth gate in front of supergateway's NX_MCP HTTP endpoint.

supergateway (supercorp-ai/supergateway) wraps NX_MCP's stdio process as a streamable-HTTP
server on localhost:8765 (see bridge/start.sh). Its own inbound-auth support isn't confirmed
from its docs — rather than trust an unverified third-party flag, this ~30-line proxy is the
one thing standing between the public Cloudflare tunnel URL and a channel that can drive a
real NX session, so it's small enough to read in one sitting.

Checks `Authorization: Bearer <NX_GATEWAY_SECRET>` on every request, then forwards everything
(path, method, body, streaming response) to supergateway. Constant-time secret comparison to
avoid a timing side-channel on the one thing gating access.
"""
from __future__ import annotations

import hmac
import os

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import Response, StreamingResponse

UPSTREAM = os.environ.get("SUPERGATEWAY_URL", "http://127.0.0.1:8765")
SECRET = os.environ["NX_GATEWAY_SECRET"]

app = FastAPI(title="nx-agent bridge auth proxy")
_client = httpx.AsyncClient(base_url=UPSTREAM, timeout=None)


def _authorized(request: Request) -> bool:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return False
    token = header[len("bearer "):]
    return hmac.compare_digest(token, SECRET)


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy(path: str, request: Request):
    if not _authorized(request):
        return Response(status_code=401, content="unauthorized")

    upstream_req = _client.build_request(
        request.method,
        f"/{path}",
        params=request.query_params,
        content=await request.body(),
        headers={k: v for k, v in request.headers.items() if k.lower() != "host"},
    )
    upstream_resp = await _client.send(upstream_req, stream=True)
    return StreamingResponse(
        upstream_resp.aiter_raw(),
        status_code=upstream_resp.status_code,
        headers=dict(upstream_resp.headers),
        background=upstream_resp.aclose,
    )
