$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$nodeCommand = Get-Command node -ErrorAction SilentlyContinue
$chatterbox = $null
$bridgeUtils = Join-Path $root "bridge\launcher-utils.ps1"

if (Test-Path -LiteralPath $bridgeUtils -PathType Leaf) {
    . $bridgeUtils
} else {
    throw "Airi's Chatterbox launcher utilities are missing."
}

# Load only Chatterbox launcher settings from the app's local .env. Node loads
# the full file itself; keeping this allowlist avoids importing unrelated keys.
$envFile = Join-Path $root ".env"
Import-ChatterboxSettings -EnvFile $envFile

if ($nodeCommand) {
    $node = $nodeCommand.Source
} else {
    Write-Host "Airi needs Node.js 20 or newer." -ForegroundColor Red
    Write-Host "Install Node.js, then run this launcher again."
    Read-Host "Press Enter to close"
    exit 1
}

$autoStartChatterbox = $env:CHATTERBOX_AUTO_START -notin @("0", "false", "no", "off")
if ($autoStartChatterbox) {
    try {
        $chatterboxEndpoint = Get-ChatterboxEndpoint
    } catch {
        Write-Warning "$($_.Exception.Message) Airi will continue without auto-starting Turbo voice."
        $chatterboxEndpoint = $null
    }

    if ($chatterboxEndpoint -and -not (Test-ChatterboxBridge -HealthUrl $chatterboxEndpoint.HealthUrl)) {
        $chatterboxPython = Find-ChatterboxPython
        $bridgeRoot = Join-Path $root "bridge"

        if ($chatterboxPython) {
            $logRoot = Join-Path $bridgeRoot "data\logs"
            New-Item -ItemType Directory -Force -Path $logRoot | Out-Null
            $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
            $stdoutLog = Join-Path $logRoot "chatterbox-$stamp.out.log"
            $stderrLog = Join-Path $logRoot "chatterbox-$stamp.err.log"
            $bridgeArguments = "-m uvicorn app:app --app-dir `"$bridgeRoot`" --host $($chatterboxEndpoint.BindHost) --port $($chatterboxEndpoint.Port)"
            $chatterbox = Start-Process -FilePath $chatterboxPython -ArgumentList $bridgeArguments -WorkingDirectory $bridgeRoot -WindowStyle Hidden -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog -PassThru
            Start-Sleep -Milliseconds 800
            $chatterbox.Refresh()
            if ($chatterbox.HasExited) {
                Write-Warning "Chatterbox Turbo could not start. Airi will continue without local Turbo voice. Details: $stderrLog"
                $chatterbox = $null
            } else {
                Write-Host "Chatterbox Turbo is loading, pre-caching voices, and warming the GPU." -ForegroundColor Cyan
            }
        } else {
            Write-Warning "No usable Chatterbox Python environment was found. Set CHATTERBOX_PYTHON or repair the installed environment. Airi will continue without Turbo voice."
        }
    }
}

$server = Start-Process -FilePath $node -ArgumentList "server.mjs" -WorkingDirectory $root -WindowStyle Hidden -PassThru

try {
    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:4173/api/health" -TimeoutSec 1
            if ($health.ok) {
                $ready = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 200
        }
    }

    if (-not $ready) {
        throw "The local Airi gateway did not become ready."
    }

    Start-Process "http://127.0.0.1:4173"
    Write-Host ""
    Write-Host "Airi is running at http://127.0.0.1:4173" -ForegroundColor Magenta
    Write-Host "Keep this window open while you use the app."
    Read-Host "Press Enter when you want to stop Airi"
} finally {
    if ($server -and -not $server.HasExited) {
        Stop-Process -Id $server.Id -ErrorAction SilentlyContinue
    }
    if ($chatterbox -and -not $chatterbox.HasExited) {
        Stop-Process -Id $chatterbox.Id -ErrorAction SilentlyContinue
    }
}
