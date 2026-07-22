# bridge/ — Windows→cloud NX_MCP bridge

Lets a cloud-hosted orchestrator (Railway) reach NX_MCP running next to a real, licensed NX
session on your Windows machine — NX Open API has no cloud/Linux equivalent, so NX_MCP itself
never leaves Windows; only its **traffic** gets tunneled out.

```
Railway (agent/main.py, NX_MCP_TRANSPORT=http)
   │  HTTPS + "Authorization: Bearer $NX_GATEWAY_SECRET"
   ▼
Cloudflare quick tunnel (ephemeral https://*.trycloudflare.com)
   ▼
bridge/auth_proxy.py :8766  (checks the bearer secret, else 401)
   ▼
supergateway :8765  (streamable-HTTP <-> stdio)
   ▼
python -m nx_mcp.server  (stdio)  ──NX Open API──▶  NX
```

## One-time setup

1. **Node 20+** (for `npx supergateway`) and **Python 3.10+** — already required for NX_MCP
   itself.
2. **cloudflared**: download from the [cloudflared releases page](https://github.com/cloudflare/cloudflared/releases)
   for Windows, put `cloudflared.exe` on your PATH. No Cloudflare account needed for a quick
   tunnel.
3. Pick a secret: `openssl rand -hex 32` (Git Bash) or any long random string.

## Running it

```bash
# Git Bash
UGII_BASE_DIR="C:\Program Files\Siemens\NX2300" NX_GATEWAY_SECRET=<your-secret> ./bridge/start.sh
```

or PowerShell: `bridge/start.ps1` (set the same two env vars first).

This prints a `https://<random>.trycloudflare.com` URL — that's `NX_MCP_URL` for Railway's env
vars (see `docs/architecture.md`'s deployment section), paired with the same
`NX_GATEWAY_SECRET` value.

## Known limitation: the URL is ephemeral

A Cloudflare **quick tunnel** (`cloudflared tunnel --url ...` with no named tunnel) gets a new
random hostname every time it restarts. That means every restart of `bridge/start.sh` requires
updating `NX_MCP_URL` in Railway and redeploying. Acceptable for getting this working now; not
something to run unattended long-term.

## Upgrade path: a named tunnel (stable hostname)

If a domain becomes available on a Cloudflare account:

1. `cloudflared tunnel login`, `cloudflared tunnel create nx-agent-bridge`
2. Add a DNS route: `cloudflared tunnel route dns nx-agent-bridge nx-mcp.yourdomain.com`
3. A `config.yml` pointing `nx-mcp.yourdomain.com` → `http://127.0.0.1:8766` (still behind
   `auth_proxy.py`), run as a Windows service so it survives reboots without a terminal open.
4. Optionally layer **Cloudflare Access** (a self-hosted application + service token) in front
   of the hostname for edge-level auth, on top of (or instead of) `auth_proxy.py`'s bearer
   check — strictly stronger than a shared secret alone, since Cloudflare's edge rejects
   unauthorized traffic before it ever reaches your machine.

Not built now — this repo ships the quick-tunnel path since it works today with no domain
prerequisite.

## Why a self-written auth proxy instead of trusting supergateway's own flags

supergateway's documented flags (`--header`, `--oauth2Bearer`) are clearly described for
*outbound* header injection when supergateway acts as a client; its behavior for *rejecting*
unauthenticated *inbound* requests to the HTTP server it hosts isn't confirmed from its own
docs. Given this proxy is the only thing standing between the public tunnel URL and a channel
that can drive a real NX session, we own and can verify the ~30 lines in `auth_proxy.py`
ourselves rather than assume a third-party flag does what its name suggests.
