# Starts the backend and frontend in separate PowerShell windows.
# Usage:  .\dev.ps1

$root = $PSScriptRoot

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$root\backend'; Write-Host 'DrawCheck API -> http://127.0.0.1:8000/docs' -ForegroundColor Cyan; .\myenv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
)

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "cd '$root\frontend'; Write-Host 'DrawCheck UI -> http://localhost:5173' -ForegroundColor Cyan; npm run dev"
)

Write-Host "Launched backend and frontend." -ForegroundColor Green
