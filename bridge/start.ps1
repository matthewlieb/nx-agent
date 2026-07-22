# Start the Windows-side NX_MCP network bridge: supergateway (stdio->HTTP) + auth_proxy
# (bearer-secret gate) + a Cloudflare quick tunnel (public HTTPS, no domain needed).
#
# Prereqs: NX running, $env:UGII_BASE_DIR set, $env:NX_GATEWAY_SECRET set, Node 20+,
# cloudflared.exe on PATH (see bridge/README.md to install).
#
# Usage (PowerShell, from repo root):
#   $env:NX_GATEWAY_SECRET = "<your-secret>"; .\bridge\start.ps1

if (-not $env:UGII_BASE_DIR) { throw "set `$env:UGII_BASE_DIR to your NX install dir first" }
if (-not $env:NX_GATEWAY_SECRET) { throw "set `$env:NX_GATEWAY_SECRET first (e.g. a random hex string)" }

$RepoRoot = Split-Path -Parent $PSScriptRoot
$NxMcpPath = if ($env:NX_MCP_PATH) { $env:NX_MCP_PATH } else { Join-Path $RepoRoot "vendor\NX_MCP" }

Write-Host "==> starting supergateway (NX_MCP stdio -> streamable HTTP :8765)"
$gateway = Start-Process -PassThru -WorkingDirectory $NxMcpPath -NoNewWindow `
  npx -ArgumentList "-y supergateway --stdio ""python -m nx_mcp.server"" --outputTransport streamableHttp --port 8765"

Write-Host "==> starting auth proxy (:8766, bearer-secret gate -> :8765)"
$proxy = Start-Process -PassThru -WorkingDirectory $RepoRoot -NoNewWindow `
  "$RepoRoot\.venv\Scripts\uvicorn.exe" -ArgumentList "bridge.auth_proxy:app --host 127.0.0.1 --port 8766"

Start-Sleep -Seconds 2
Write-Host "==> starting cloudflared quick tunnel (:8766 -> public HTTPS)"
Write-Host "    NOTE: this URL is ephemeral -- changes every time this script restarts."
Write-Host "    Copy it into Railway's NX_MCP_URL env var (see docs/architecture.md 'deployment')."
$tunnel = Start-Process -PassThru -NoNewWindow cloudflared -ArgumentList "tunnel --url http://127.0.0.1:8766"

try {
    Wait-Process -Id $tunnel.Id
} finally {
    Stop-Process -Id $gateway.Id, $proxy.Id, $tunnel.Id -ErrorAction SilentlyContinue
}
