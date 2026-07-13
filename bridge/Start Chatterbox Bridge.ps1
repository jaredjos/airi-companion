$ErrorActionPreference = "Stop"

$bridgeRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$appRoot = Split-Path -Parent $bridgeRoot
$utils = Join-Path $bridgeRoot "launcher-utils.ps1"
. $utils
Import-ChatterboxSettings -EnvFile (Join-Path $appRoot ".env")

try {
    $endpoint = Get-ChatterboxEndpoint
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    Read-Host "Press Enter to close"
    exit 1
}
if (Test-ChatterboxBridge -HealthUrl $endpoint.HealthUrl) {
    Write-Host "Airi's Chatterbox Turbo engine is already ready at $($endpoint.BaseUrl)." -ForegroundColor Green
    Read-Host "Press Enter to close"
    exit 0
}

$python = Find-ChatterboxPython
if (-not $python) {
    Write-Host "No usable Chatterbox Python environment was found." -ForegroundColor Red
    Write-Host "Set CHATTERBOX_PYTHON in the private .env file or create bridge\.venv."
    Read-Host "Press Enter to close"
    exit 1
}

Write-Host "Starting Airi's Chatterbox Turbo voice engine..." -ForegroundColor Magenta
Write-Host "The model will load once, pre-cache every voice, then optionally warm the GPU."
Write-Host "Keep this window open while using local Turbo voice."
& $python -m uvicorn app:app --app-dir $bridgeRoot --host $endpoint.BindHost --port $endpoint.Port
if ($LASTEXITCODE -ne 0) {
    Write-Host "Chatterbox exited with code $LASTEXITCODE." -ForegroundColor Red
    Write-Host "Verify that the configured Python 3.11 environment contains FastAPI, Uvicorn, Torch, Torchaudio, Librosa, and Chatterbox Turbo."
    Read-Host "Press Enter to close"
    exit $LASTEXITCODE
}
