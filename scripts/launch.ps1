<#
.SYNOPSIS
  Start, inspect or stop the local WAVE TWIN application (Windows PowerShell 5.1+).

.DESCRIPTION
  Evidence mode (default): GET-only evidence server on 8017 + production UI preview on 4173.
  Simulation mode: normal API on 8010 (jobs run in leased GPU worker processes) + dev UI on 5174.

  Safety rules:
  - Never stops a process it did not start (verified by recorded PID AND command line).
  - Never changes the PowerShell execution policy.
  - Refuses a port held by another program and reuses a matching WAVE TWIN server already on it.
  - Simulation mode refuses to start while a CLI supervisor or another normal API runs, or while
    any recorded run/experiment is nonterminal (API startup recovery would rewrite it).

.EXAMPLE
  .\scripts\launch.ps1
  .\scripts\launch.ps1 -Mode Simulation -Open
  .\scripts\launch.ps1 -Status
  .\scripts\launch.ps1 -Stop
#>
[CmdletBinding()]
param(
    [ValidateSet('Evidence', 'Simulation')][string]$Mode = 'Evidence',
    [switch]$Status,
    [switch]$Stop,
    [switch]$Open,
    [switch]$Build
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$RunDir = Join-Path $Root '.wave-twin'
$StateFile = Join-Path $RunDir 'launch.json'
$LogDir = Join-Path $RunDir 'logs'
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$Vite = Join-Path $Root 'node_modules\vite\bin\vite.js'
$Frontend = Join-Path $Root 'frontend'

function Get-ProcessInfo([int]$ProcessId) {
    Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
}

function Get-Listener([int]$Port) {
    $c = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -eq $c) { return $null }
    return Get-ProcessInfo $c.OwningProcess
}

function Get-Descendants([int]$ProcessId) {
    $children = @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$ProcessId" -ErrorAction SilentlyContinue)
    foreach ($c in $children) { $c; Get-Descendants $c.ProcessId }
}

function Show-Status {
    Write-Host "WAVE TWIN local servers"
    foreach ($entry in @(@(8017, 'evidence API'), @(4173, 'UI preview'), @(8010, 'simulation API'), @(5174, 'dev UI'))) {
        $p = Get-Listener $entry[0]
        if ($null -eq $p) { Write-Host ("  {0,-5} {1,-15} free" -f $entry[0], $entry[1]) }
        else { Write-Host ("  {0,-5} {1,-15} PID {2} {3}" -f $entry[0], $entry[1], $p.ProcessId, $p.CommandLine) }
    }
    if (Test-Path $StateFile) {
        $state = Get-Content $StateFile -Raw | ConvertFrom-Json
        Write-Host "Started by this launcher ($($state.mode), $($state.started_at)):"
        foreach ($s in $state.processes) {
            $p = Get-ProcessInfo $s.pid
            $alive = ($null -ne $p) -and ($p.CommandLine -like "*$($s.pattern)*")
            $label = 'not running'
            if ($alive) { $label = 'running' }
            Write-Host ("  {0,-12} PID {1,-6} port {2,-5} {3}  log {4}" -f $s.role, $s.pid, $s.port, $label, $s.log)
        }
    }
}

function Stop-Launched {
    if (-not (Test-Path $StateFile)) { Write-Host 'Nothing recorded as started by this launcher.'; return }
    $state = Get-Content $StateFile -Raw | ConvertFrom-Json
    foreach ($s in $state.processes) {
        $p = Get-ProcessInfo $s.pid
        if ($null -eq $p) { Write-Host "$($s.role): PID $($s.pid) already exited."; continue }
        if ($p.CommandLine -notlike "*$($s.pattern)*") {
            Write-Warning "$($s.role): PID $($s.pid) is now a different program; not stopping it."
            continue
        }
        # The venv python launcher starts the interpreter as a child: stop verified descendants first.
        foreach ($d in @(Get-Descendants $s.pid)) {
            if ($d.CommandLine -like "*$($s.pattern)*") { Stop-Process -Id $d.ProcessId -Force -ErrorAction SilentlyContinue }
        }
        Stop-Process -Id $s.pid -Force -ErrorAction SilentlyContinue
        Write-Host "$($s.role): stopped PID $($s.pid)."
    }
    Remove-Item $StateFile -Confirm:$false
}

function Find-Supervisors {
    # Python processes that may own recording roots or the GPU lease.
    Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue | Where-Object {
        $cl = [string]$_.CommandLine
        ($cl -match 'wave_twin' -or $cl -match 'scripts[\\/]phase\d+_') -and
        ($cl -notmatch 'phase8_readonly_server') -and ($cl -notmatch 'phase10_preflight')
    }
}

function Wait-Url([string]$Url, [int]$Seconds) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $r = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
            if ($r.StatusCode -eq 200) { return $true }
        } catch { }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Start-Server([string]$Role, [int]$Port, [string]$Pattern, [string]$Exe, [string[]]$Arguments, [string]$Cwd, [hashtable]$Env) {
    $existing = Get-Listener $Port
    if ($null -ne $existing) {
        if ($existing.CommandLine -like "*$Pattern*") {
            Write-Host "${Role}: already running on port $Port (PID $($existing.ProcessId)); reusing it."
            return $null
        }
        throw "Port $Port is used by PID $($existing.ProcessId) ($($existing.Name)). It is not a WAVE TWIN $Role and will not be stopped. Free the port and retry."
    }
    New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
    $stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
    $log = Join-Path $LogDir "$Role-$stamp.log"
    $saved = @{}
    foreach ($k in $Env.Keys) { $saved[$k] = [Environment]::GetEnvironmentVariable($k); [Environment]::SetEnvironmentVariable($k, $Env[$k]) }
    try {
        $proc = Start-Process -FilePath $Exe -ArgumentList $Arguments -WorkingDirectory $Cwd -WindowStyle Hidden -PassThru `
            -RedirectStandardOutput $log -RedirectStandardError "$log.err"
    } finally {
        foreach ($k in $saved.Keys) { [Environment]::SetEnvironmentVariable($k, $saved[$k]) }
    }
    Write-Host "${Role}: started PID $($proc.Id) on port $Port (log $log)."
    return [pscustomobject]@{ role = $Role; pid = $proc.Id; port = $Port; pattern = $Pattern; log = $log }
}

if ($Status) { Show-Status; exit 0 }
if ($Stop) { Stop-Launched; exit 0 }

if (-not (Test-Path $Python)) { throw "Python environment not found at $Python (see README: create .venv)." }
if (-not (Test-Path $Vite)) { throw "Frontend dependencies not installed (run 'npm install' in $Root)." }
if (Test-Path $StateFile) {
    Write-Warning 'A previous launch is recorded; use -Status to inspect or -Stop to stop it. Existing servers are reused.'
}

$started = @()
if ($Mode -eq 'Simulation') {
    $apiPort = 8010; $uiPort = 5174
    $listener = Get-Listener $apiPort
    $ownApi = ($null -ne $listener) -and ($listener.CommandLine -like '*wave_twin serve*')
    if (-not $ownApi) {
        $others = @(Find-Supervisors)
        if ($others.Count -gt 0) {
            Write-Host 'Refusing to start the normal API: these processes may own recording roots or the GPU lease:'
            $others | ForEach-Object { Write-Host "  PID $($_.ProcessId): $($_.CommandLine)" }
            Write-Host 'Wait for them to finish (or use Evidence mode, which is read-only).'
            exit 3
        }
        & $Python (Join-Path $Root 'scripts\phase10_preflight.py') | Out-Host
        if ($LASTEXITCODE -ne 0) {
            Write-Host 'Refusing to start the normal API: nonterminal runs or experiments were found (listed above). Startup recovery would rewrite them.'
            exit 2
        }
    }
    $s = Start-Server 'api' $apiPort 'wave_twin serve' $Python @('-m', 'wave_twin', 'serve', '--port', "$apiPort") $Root @{}
    if ($s) { $started += $s }
    if (-not (Wait-Url "http://127.0.0.1:$apiPort/api/health" 60)) { Write-Warning "API did not report healthy within 60 s; see its log." }
    $s = Start-Server 'ui' $uiPort "--host 127.0.0.1 --port $uiPort --strictPort" 'node' @("`"$Vite`"", '--host', '127.0.0.1', '--port', "$uiPort", '--strictPort') $Frontend @{ WAVE_TWIN_API = "http://127.0.0.1:$apiPort" }
    if ($s) { $started += $s }
} else {
    $apiPort = 8017; $uiPort = 4173
    if ($Build -or -not (Test-Path (Join-Path $Frontend 'dist\index.html'))) {
        Write-Host 'Building the frontend (npm run build)...'
        Push-Location $Root
        try { & npm.cmd run build --workspace frontend | Out-Host; if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' } } finally { Pop-Location }
    }
    $s = Start-Server 'evidence-api' $apiPort 'phase8_readonly_server.py' $Python @('scripts\phase8_readonly_server.py') $Root @{}
    if ($s) { $started += $s }
    if (-not (Wait-Url "http://127.0.0.1:$apiPort/api/health" 60)) { Write-Warning "Evidence server did not report healthy within 60 s; see its log." }
    $s = Start-Server 'ui' $uiPort "preview --host 127.0.0.1 --port $uiPort" 'node' @("`"$Vite`"", 'preview', '--host', '127.0.0.1', '--port', "$uiPort", '--strictPort') $Frontend @{ WAVE_TWIN_API = "http://127.0.0.1:$apiPort" }
    if ($s) { $started += $s }
}

if ($started.Count -gt 0) {
    New-Item -ItemType Directory -Force -Path $RunDir | Out-Null
    $previous = @()
    if (Test-Path $StateFile) { $previous = @((Get-Content $StateFile -Raw | ConvertFrom-Json).processes) }
    [pscustomobject]@{ mode = $Mode; started_at = (Get-Date).ToUniversalTime().ToString('o'); processes = @($previous + $started) } |
        ConvertTo-Json -Depth 4 | Set-Content -Path $StateFile -Encoding utf8
}
$url = "http://127.0.0.1:$uiPort/"
if (Wait-Url $url 60) { Write-Host "WAVE TWIN ($Mode) is available at $url" } else { Write-Warning "UI did not respond within 60 s; see its log." }
if ($Open) { Start-Process $url }
