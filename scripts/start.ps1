# 一键启动平台（Windows PowerShell）
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (!(Test-Path ".venv")) {
  Write-Host "创建虚拟环境..." -ForegroundColor Cyan
  python -m venv .venv
}

Write-Host "安装依赖..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pip install -q -r requirements.txt

Write-Host "启动平台：http://127.0.0.1:8080" -ForegroundColor Green
.\.venv\Scripts\python.exe run.py --port 8080
