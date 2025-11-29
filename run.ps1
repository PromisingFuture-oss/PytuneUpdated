param(
    [switch]$Recreate,
    [int]$AutoCloseMs
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Write-Host "[PyTune] Run script starting..." -ForegroundColor Cyan

$root = (Get-Location).Path
$inner = "$root\pytune"
$entry = "$inner\main.py"
$reqFile = "$inner\requirements.txt"

if (-not (Test-Path -LiteralPath $entry)) {
    Write-Host "Cannot locate inner project at '$entry'. Run from repo root containing inner 'pytune' folder." -ForegroundColor Red
    exit 1
}

if ($Recreate) {
    Write-Host "Recreating virtual environment (.venv)..." -ForegroundColor Yellow
    if (Test-Path -LiteralPath .venv) { Remove-Item -Recurse -Force .venv }
}

if (-not (Test-Path -LiteralPath .venv)) {
    Write-Host "Creating virtual environment (.venv)..." -ForegroundColor Yellow
    python -m venv .venv
}

$venvPython = "$root\.venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Host "Venv python not found at $venvPython" -ForegroundColor Red
    exit 1
}

# Activation (best-effort; still calling venv python explicitly)
try {
    . .\.venv\Scripts\Activate.ps1
} catch {
    Write-Host "Bypassing execution policy for this session..." -ForegroundColor Yellow
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
    . .\.venv\Scripts\Activate.ps1
}

Write-Host "Using interpreter: $venvPython" -ForegroundColor DarkGray

& $venvPython -m pip install --upgrade pip | Out-Null
if (Test-Path -LiteralPath $reqFile) {
    Write-Host "Installing dependencies from requirements.txt..." -ForegroundColor Cyan
    & $venvPython -m pip install -r $reqFile
} else {
    Write-Host "requirements.txt missing; installing PyQt6 only..." -ForegroundColor Yellow
    & $venvPython -m pip install PyQt6
}

if (-not $Env:QTWEBENGINE_CHROMIUM_FLAGS) { $Env:QTWEBENGINE_CHROMIUM_FLAGS = '--no-sandbox' }

Push-Location $inner

if ($AutoCloseMs -gt 0) {
    $Env:AUTO_CLOSE_MS = $AutoCloseMs
    Write-Host "AUTO_CLOSE_MS set to $AutoCloseMs" -ForegroundColor DarkGray
}

Write-Host "Launching PyTune (main.py)..." -ForegroundColor Green
& $venvPython main.py

Pop-Location
