# 启动独立的 MCP 工具服务（Streamable HTTP，端口 8000）
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (!(Test-Path ".venv")) {
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
}

Write-Host "MCP 服务：http://127.0.0.1:8000/mcp" -ForegroundColor Green
.\.venv\Scripts\python.exe mcp_service\server.py --transport streamable-http --host 0.0.0.0 --port 8000
