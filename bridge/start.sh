#!/usr/bin/env bash
# Start the Windows-side NX_MCP network bridge: supergateway (stdio->HTTP) + auth_proxy
# (bearer-secret gate) + a Cloudflare quick tunnel (public HTTPS, no domain needed).
#
# Prereqs: NX running, UGII_BASE_DIR set, NX_GATEWAY_SECRET set (openssl rand -hex 32),
# Node 20+ (for npx/supergateway), cloudflared on PATH (see bridge/README.md to install).
#
# Usage (from repo root, in Git Bash on the Windows box):
#   NX_GATEWAY_SECRET=<your-secret> ./bridge/start.sh
set -euo pipefail

: "${UGII_BASE_DIR:?set UGII_BASE_DIR to your NX install dir first}"
: "${NX_GATEWAY_SECRET:?set NX_GATEWAY_SECRET (e.g. openssl rand -hex 32) first}"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NX_MCP_PATH="${NX_MCP_PATH:-$REPO_ROOT/vendor/NX_MCP}"

echo "==> starting supergateway (NX_MCP stdio -> streamable HTTP :8765)"
(cd "$NX_MCP_PATH" && UGII_BASE_DIR="$UGII_BASE_DIR" \
  npx -y supergateway --stdio "python -m nx_mcp.server" \
    --outputTransport streamableHttp --port 8765) &
GATEWAY_PID=$!

echo "==> starting auth proxy (:8766, bearer-secret gate -> :8765)"
(cd "$REPO_ROOT" && NX_GATEWAY_SECRET="$NX_GATEWAY_SECRET" \
  "$REPO_ROOT/.venv/bin/uvicorn" bridge.auth_proxy:app --host 127.0.0.1 --port 8766) &
PROXY_PID=$!

sleep 2
echo "==> starting cloudflared quick tunnel (:8766 -> public HTTPS)"
echo "    NOTE: this URL is ephemeral — changes every time this script restarts."
echo "    Copy it into Railway's NX_MCP_URL env var (see docs/architecture.md 'deployment')."
cloudflared tunnel --url http://127.0.0.1:8766 &
TUNNEL_PID=$!

trap 'kill $GATEWAY_PID $PROXY_PID $TUNNEL_PID 2>/dev/null' INT TERM EXIT
wait
