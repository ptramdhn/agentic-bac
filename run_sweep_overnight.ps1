<#
run_sweep_overnight.ps1 — one command: run the 4-hour temperature sweep, then auto-build
the morning report. Leave it overnight; check MORNING_REPORT.md when you wake up.

WHAT IT DOES
  1. Checks the LLM gateway (9router) and the target (Juice Shop) are reachable.
  2. Runs temperature_sweep.py with the standard thesis settings (5 temps x 5 runs,
     shuffled so temperature is not confounded with run order), logging everything.
  3. When the sweep finishes, runs analyze_sweep.py to write <outdir>\MORNING_REPORT.md.

USAGE (from the project folder)
  powershell -ExecutionPolicy Bypass -File .\run_sweep_overnight.ps1
  # custom: quick 1-run-per-temp pass
  powershell -ExecutionPolicy Bypass -File .\run_sweep_overnight.ps1 -Runs 1 -OutDir data\quick_sweep

NOTE: start 9router AND Juice Shop first (the skill/README explains how).
#>
param(
  [string]$Url        = "http://localhost:3000",
  [string]$Preset     = "juice",
  [int]   $MaxSteps   = 25,
  [int]   $Runs       = 5,
  [double[]]$Temps    = @(0.0, 0.2, 0.5, 0.7, 1.0),
  [switch]$NoShuffle,                       # default = shuffled (de-confounded)
  [int]   $Seed       = 20261127,
  [string]$OutDir     = "data\temperature_sweep_shuffled",
  [string]$RestartCmd = ".\restart_target.bat",
  [string]$RouterUrl  = "http://localhost:20128/v1/models"
)

$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
Set-Location -Path $PSScriptRoot

# Resolve the project's venv python; fall back to whatever `python` is on PATH.
$Py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }

function Test-Up([string]$u) {
  try { Invoke-WebRequest -Uri $u -TimeoutSec 5 -UseBasicParsing | Out-Null; return $true }
  catch { return $false }
}

Write-Host "=== Pre-flight check ===" -ForegroundColor Cyan
$routerOk = Test-Up $RouterUrl
$targetOk = Test-Up $Url
Write-Host ("  9router  ({0}) : {1}" -f $RouterUrl, $(if ($routerOk) {"UP"} else {"DOWN"}))
Write-Host ("  target   ({0}) : {1}" -f $Url,       $(if ($targetOk) {"UP"} else {"DOWN"}))

if (-not $routerOk) {
  Write-Host "`n[STOP] 9router mati. Nyalakan 9router dulu (LLM gateway wajib)." -ForegroundColor Red
  exit 1
}
if (-not $targetOk) {
  Write-Host "`n[WARN] Juice Shop belum nyala. Script restart akan coba menyalakannya tiap run." -ForegroundColor Yellow
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$log   = Join-Path $OutDir ("sweep_{0}.log" -f $stamp)
$tempsArg = ($Temps | ForEach-Object { "$_" })

Write-Host "`n=== Mulai sweep (log: $log) ===" -ForegroundColor Cyan
Write-Host "    Mulai : $(Get-Date -Format 'HH:mm:ss')  | perkiraan ~4 jam untuk 25 run"

$sweepArgs = @(
  "temperature_sweep.py",
  "--url", $Url, "--preset", $Preset,
  "--max-steps", "$MaxSteps", "--runs", "$Runs",
  "--temps") + $tempsArg + @(
  "--outdir", $OutDir,
  "--restart-cmd", $RestartCmd,
  "--seed", "$Seed"
)
if (-not $NoShuffle) { $sweepArgs += "--shuffle" }

# Run the sweep, mirroring output to both console and the log file.
& $Py @sweepArgs 2>&1 | Tee-Object -FilePath $log
$sweepExit = $LASTEXITCODE

Write-Host "`n=== Sweep selesai (exit $sweepExit) @ $(Get-Date -Format 'HH:mm:ss') ===" -ForegroundColor Cyan

# Build the morning report regardless — even a partial sweep is worth summarising.
Write-Host "=== Membuat MORNING_REPORT.md ===" -ForegroundColor Cyan
& $Py -I analyze_sweep.py --indir $OutDir
$report = Join-Path $OutDir "MORNING_REPORT.md"

Write-Host "`n============================================================" -ForegroundColor Green
Write-Host " SELESAI. Buka laporan pagi di:" -ForegroundColor Green
Write-Host "   $report" -ForegroundColor Green
Write-Host " Log lengkap: $log" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
