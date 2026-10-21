# Start the CampusEye React/Vite frontend on Windows.
# Run from any directory with: .\frontend\start.ps1

$ErrorActionPreference = "Stop"
$frontendRoot = $PSScriptRoot

if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    throw "Node.js is not installed or is not on PATH. Install Node.js 22.12+ (or 20.19+) and reopen PowerShell."
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "npm is not installed or is not on PATH. Reinstall Node.js with npm and reopen PowerShell."
}

Push-Location $frontendRoot
try {
    if (-not (Test-Path (Join-Path $frontendRoot "node_modules"))) {
        Write-Host "Installing frontend dependencies from package-lock.json..." -ForegroundColor Cyan
        npm ci
        if ($LASTEXITCODE -ne 0) {
            throw "npm ci failed with exit code $LASTEXITCODE."
        }
    }

    Write-Host ""
    Write-Host "Starting CampusEye frontend..." -ForegroundColor Green
    Write-Host "When Vite is ready, open http://localhost:5173" -ForegroundColor Green
    Write-Host "Keep this window open. Press Ctrl+C to stop the frontend." -ForegroundColor Yellow
    npm run dev
    if ($LASTEXITCODE -ne 0) {
        throw "The Vite development server exited with code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
