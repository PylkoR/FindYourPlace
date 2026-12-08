# Starts backend (FastAPI, :8000) and frontend (Vite, :5173) in two new PowerShell windows.
# Usage (from repo root):  powershell -ExecutionPolicy Bypass -File scripts/dev.ps1
$root = Split-Path -Parent $PSScriptRoot

Start-Process powershell -ArgumentList '-NoExit', '-Command', "Set-Location '$root/backend'; uv sync; uv run uvicorn app.main:app --reload --port 8000"
Start-Process powershell -ArgumentList '-NoExit', '-Command', "Set-Location '$root/frontend'; if (-not (Test-Path node_modules)) { npm install }; npm run dev"

Start-Sleep -Seconds 6
Start-Process 'http://localhost:5173'
