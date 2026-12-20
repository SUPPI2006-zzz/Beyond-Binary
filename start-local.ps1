# Local Development Startup Script
# Run this to start both backend and frontend

Write-Host "================================" -ForegroundColor Cyan
Write-Host "Beyond Binary - Local Development" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan

$ErrorActionPreference = "Stop"

# Check if backend is already running
$backend = Get-Process -Name python -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*flask*" }
if ($backend) {
    Write-Host "✓ Backend already running (PID: $($backend.Id))" -ForegroundColor Green
} else {
    Write-Host "`n1. Starting Backend on http://127.0.0.1:5000..." -ForegroundColor Yellow
    Start-Process -FilePath ".venv\Scripts\python.exe" `
        -ArgumentList "-m", "flask", "--app", "backend.app:create_app()", "run", "--host=0.0.0.0", "--port=5000", "--debug" `
        -WorkingDirectory "$PSScriptRoot" `
        -WindowStyle Hidden
    Write-Host "   ✓ Backend started" -ForegroundColor Green
}

# Check if frontend is already running
$frontend = Get-Process -Name node -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -like "*vite*" }
if ($frontend) {
    Write-Host "✓ Frontend already running" -ForegroundColor Green
} else {
    Write-Host "`n2. Starting Frontend on http://localhost:5173..." -ForegroundColor Yellow
    Start-Process -FilePath "npm" `
        -ArgumentList "run", "dev" `
        -WorkingDirectory "$PSScriptRoot\frontend" `
        -WindowStyle Hidden
    Write-Host "   ✓ Frontend started" -ForegroundColor Green
}

Start-Sleep -Seconds 3

Write-Host "`n================================" -ForegroundColor Cyan
Write-Host "✅ Services Started!" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Backend:  http://127.0.0.1:5000" -ForegroundColor White
Write-Host "Frontend: http://localhost:5173" -ForegroundColor White
Write-Host ""
Write-Host "Demo Verification:" -ForegroundColor Yellow
Write-Host "  http://localhost:5173/verify/CRED-83572d87e1127850" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C to stop services" -ForegroundColor Gray
Write-Host ""

# Keep script running
try {
    while ($true) {
        Start-Sleep -Seconds 60
    }
} finally {
    Write-Host "`nStopping services..." -ForegroundColor Yellow
}
