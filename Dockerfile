# Railway deployment image for the FastAPI backend (ui/backend/app.py). This container never
# runs NX itself — NX_MCP_TRANSPORT=http here, reaching the real NX_MCP process over the
# bridge/ tunnel from the Windows box (see docs/architecture.md "deployment").
FROM python:3.11-slim

WORKDIR /app

# Mount the Railway volume at /app/data (see railway.json / Railway dashboard "Volumes") so
# design specs, screenshots, drawings, and the Chroma index survive redeploys without any
# path changes in the app code — it already reads/writes relative to REPO_ROOT/data.

# bridge/ is intentionally NOT copied here — it runs on the Windows box, wrapping NX_MCP; the
# Railway container only ever speaks to it over the tunnel URL (NX_MCP_URL), never imports it.
COPY pyproject.toml ./
COPY agent ./agent
COPY ui/backend ./ui/backend
COPY ui/__init__.py ./ui/__init__.py
COPY data/knowledge ./data/knowledge
COPY .claude ./.claude

RUN pip install --no-cache-dir -e .

EXPOSE 8000
CMD ["sh", "-c", "uvicorn ui.backend.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
