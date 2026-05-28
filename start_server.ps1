# Report Agent Backend Startup Script (PowerShell)
# Usage: .\start_server.ps1 [-MockMode] [-Port 8000]

param(
    [switch]$MockMode,
    [int]$Port = 8000
)

$env:PYTHONPATH = "src"
if ($MockMode) {
    $env:MOCK_MODE = "true"
    Write-Host "[INFO] Mock mode enabled" -ForegroundColor Yellow
}

Write-Host "[INFO] Starting Report Agent API on port $Port..." -ForegroundColor Green
python -m uvicorn report_agent.api.server:app --host 0.0.0.0 --port $Port --reload
