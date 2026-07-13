function Import-ChatterboxSettings {
    param([Parameter(Mandatory = $true)][string]$EnvFile)

    if (-not (Test-Path -LiteralPath $EnvFile -PathType Leaf)) {
        return
    }
    foreach ($rawLine in Get-Content -LiteralPath $EnvFile) {
        if ($rawLine -notmatch '^\s*(CHATTERBOX_[A-Z0-9_]+)\s*=\s*(.*?)\s*$') {
            continue
        }
        $name = $matches[1]
        $value = $matches[2].Trim()
        if (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'"))) {
            $value = $value.Substring(1, $value.Length - 2)
        } else {
            $value = ($value -replace '\s+#.*$', '').Trim()
        }
        if (-not [Environment]::GetEnvironmentVariable($name, "Process")) {
            [Environment]::SetEnvironmentVariable($name, $value, "Process")
        }
    }
}

function Get-ChatterboxEndpoint {
    $configured = if ($env:CHATTERBOX_BASE_URL) {
        $env:CHATTERBOX_BASE_URL
    } else {
        "http://127.0.0.1:4123"
    }
    try {
        $uri = [Uri]$configured
    } catch {
        throw "CHATTERBOX_BASE_URL is not a valid URL: $configured"
    }
    $hostName = $uri.Host.ToLowerInvariant()
    $isLoopback = $hostName -eq "localhost" -or $hostName -eq "::1" -or $hostName.StartsWith("127.")
    if ($uri.Scheme -ne "http" -or -not $isLoopback -or -not [string]::IsNullOrEmpty($uri.UserInfo) -or -not [string]::IsNullOrEmpty($uri.Query) -or -not [string]::IsNullOrEmpty($uri.Fragment)) {
        throw "CHATTERBOX_BASE_URL must be a credential-free, query-free loopback HTTP URL."
    }
    if ($uri.AbsolutePath -ne "/") {
        throw "The auto-started Chatterbox bridge requires CHATTERBOX_BASE_URL to use the root path."
    }
    $bindHost = if ($hostName -eq "::1") { "::1" } else { "127.0.0.1" }
    return [pscustomobject]@{
        BaseUrl = $uri.GetLeftPart([System.UriPartial]::Authority)
        HealthUrl = "$($uri.GetLeftPart([System.UriPartial]::Authority))/health"
        BindHost = $bindHost
        Port = $uri.Port
    }
}

function Test-ChatterboxPythonCandidate {
    param([Parameter(Mandatory = $true)][string]$Candidate)

    if (-not (Test-Path -LiteralPath $Candidate -PathType Leaf)) {
        return $false
    }
    $venvRoot = Split-Path -Parent (Split-Path -Parent $Candidate)
    $venvConfig = Join-Path $venvRoot "pyvenv.cfg"
    if (Test-Path -LiteralPath $venvConfig -PathType Leaf) {
        $baseLine = Get-Content -LiteralPath $venvConfig | Where-Object { $_ -match '^\s*executable\s*=' } | Select-Object -First 1
        if ($baseLine) {
            $baseExecutable = ($baseLine -split '=', 2)[1].Trim()
            if ($baseExecutable -and -not (Test-Path -LiteralPath $baseExecutable -PathType Leaf)) {
                return $false
            }
        }
    }
    try {
        $probe = & $Candidate -c "import importlib.util as u; names=('fastapi','uvicorn','torch','librosa','chatterbox'); print('ok' if all(u.find_spec(n) for n in names) else 'missing')" 2>$null
        return $LASTEXITCODE -eq 0 -and ($probe | Select-Object -Last 1) -eq "ok"
    } catch {
        return $false
    }
}

function Find-ChatterboxPython {
    $candidates = [System.Collections.Generic.List[string]]::new()
    if ($env:CHATTERBOX_PYTHON) {
        $candidates.Add($env:CHATTERBOX_PYTHON)
    }
    $candidates.Add((Join-Path $PSScriptRoot ".venv\Scripts\python.exe"))
    $pathPython = Get-Command python -ErrorAction SilentlyContinue
    if ($pathPython -and $pathPython.Source) {
        $candidates.Add($pathPython.Source)
    }

    $seen = @{}
    foreach ($candidate in $candidates) {
        if (-not $candidate) { continue }
        $key = $candidate.ToLowerInvariant()
        if ($seen.ContainsKey($key)) { continue }
        $seen[$key] = $true
        if (Test-ChatterboxPythonCandidate -Candidate $candidate) {
            return $candidate
        }
    }
    return $null
}

function Test-ChatterboxBridge {
    param([Parameter(Mandatory = $true)][string]$HealthUrl)

    try {
        $health = Invoke-RestMethod -Uri $HealthUrl -TimeoutSec 2
        return [bool]$health.ok -and $health.service -eq "airi-chatterbox-turbo"
    } catch {
        return $false
    }
}
