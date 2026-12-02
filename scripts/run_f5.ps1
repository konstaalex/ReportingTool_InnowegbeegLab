# F5: one complete CPU-only report of the stage-1 winner (E2, seed 42) on this laptop.
# Pass (pre-registered, hypotheses-and-thresholds.md): no failed sections, peak model memory <= 9.6 GiB.
#
#   Desktop icon "Start F5-meting", or:
#   powershell -ExecutionPolicy Bypass -File run_f5.ps1 [-DataDir "D:\...\Perspectieven Oss"]
#   powershell -ExecutionPolicy Bypass -File run_f5.ps1 -Partial          # two themes only (fallback)
#
# Code: the frozen checkout f5\ (freeze-2, 44def27) of the offline install; in the repo, the repo itself.
# Work folder: f5-workspace\ next to it, ingested by the frozen code (so nothing the app changed, such as
# theme overrides, reaches the measurement). The Wijkscan-tool reads the finished report from there.
# Without -DataDir, the data already in the work folder is used; if there is none, a folder picker opens.
# Everything stays on this laptop: no internet, no hosted model. The log and the run record contain
# numbers and ids; the drafts stay in the work folder.
param(
    [string]$DataDir = "",
    [string]$Workspace = "",
    [switch]$Partial,
    [string]$Tag = "",
    [double]$MinFreeGB = 9.0
)
# Cmdlet errors stop the script; python and git are checked by exit code (in Windows PowerShell 5.1
# "Stop" would turn their normal stderr output into a fatal error).
$ErrorActionPreference = "Continue"
$PSDefaultParameterValues['*:ErrorAction'] = 'Stop'
$Root = $PSScriptRoot
if (Test-Path (Join-Path $Root "f5\src")) { $Code = Join-Path $Root "f5"; $Installed = $true }
else { $Code = (Resolve-Path (Join-Path $Root "..")).Path; $Installed = $false }
Set-Location $Code
if (-not $Workspace) { $Workspace = if ($Installed) { Join-Path $Root "f5-workspace" } else { Join-Path $Code "workspace" } }
$Py = if (Test-Path (Join-Path $Root ".venv\Scripts\python.exe")) { Join-Path $Root ".venv\Scripts\python.exe" } else { Join-Path $Code ".venv\Scripts\python.exe" }
$env:PYTHONPATH = "src"; $env:PYTHONUTF8 = "1"
$Freeze = "44def27"
$Case = "euterpepark-oss"
New-Item -ItemType Directory -Force $Workspace | Out-Null
$Log = Join-Path $Workspace ("f5-" + (Get-Date -Format "yyyyMMdd-HHmm") + ".log")
function Say($m) { $l = (Get-Date -Format "HH:mm") + " " + $m; Write-Host $l; Add-Content -Encoding utf8 $Log $l }
function FreeGB { [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1) }
function OnMains { $b = Get-CimInstance Win32_Battery; (-not $b) -or ($b.BatteryStatus -eq 2) }

# Ollama on PATH (a fresh install may not have it yet in this window)
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { $env:Path += ";$env:LOCALAPPDATA\Programs\Ollama" }

Say "== F5 on this laptop: E2, seed 42, --cold --cpu-only$(if ($Partial) { ', PARTIAL (Sporten, Actieve mobiliteit)' })$(if ($Tag) { ", tag $Tag" })"
Say "   Leave this window open (you may minimise it). The run takes about 1.5 to 2 hours."
$cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1)
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
$os = (Get-CimInstance Win32_OperatingSystem)
Say ("machine: {0}, {1} cores / {2} threads, {3} GiB RAM, {4} {5}" -f $cpu.Name.Trim(), $cpu.NumberOfCores, $cpu.NumberOfLogicalProcessors, $ram, $os.Caption, $os.BuildNumber)
Say ("power plan: " + ((powercfg /getactivescheme) -replace '.*\(|\).*', ''))

# 1. code: the freeze commit, without changes in the paths that matter for a run
$head = (git rev-parse --short HEAD).Trim()
$dirty = git status --porcelain -- src prompts config requirements.txt
if ($head -ne $Freeze -or $dirty) { Say "STOP: $Code is at $head (dirty: $([bool]$dirty)); expected $Freeze, clean"; exit 1 }
Say "code: $Code at $head (freeze-2), clean"

# 2. data: ingest once with the frozen code (the original report is kept out of the drafting inputs)
$known = & $Py -c "import sys; from app.services import Workspace; w = Workspace(sys.argv[1]); print(bool(w.has_data() and '$Case' in w.cases()))" $Workspace
if ($known.Trim() -ne "True") {
    if (-not $DataDir) {
        Add-Type -AssemblyName System.Windows.Forms
        $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
        $dlg.Description = "F5: choose the Oss data folder (the folder with the perspective subfolders)"
        if ($dlg.ShowDialog() -eq "OK") { $DataDir = $dlg.SelectedPath }
    }
    if (-not $DataDir -or -not (Test-Path -LiteralPath $DataDir)) { Say "STOP: no data folder chosen"; exit 1 }
    Say "ingesting the Oss data with the frozen code"
    & $Py -m ingestion.cli ingest-wijkscan $DataDir --out $Workspace --case-id $Case --label "Euterpepark Oss" *>> $Log
    if ($LASTEXITCODE) { Say "STOP: ingestion failed (see log)"; exit 1 }
}
Say "data: $Case in $Workspace"

# 3. images: exactly the image step of the stage-1 runs, whether or not a vision model is installed.
# Stage 1 had the deterministic map measurements only (13 images, 54 measurements, no model readings:
# the infographics and the symbol map were "needs a vision model"). Redone every time, so a reading made
# in this folder earlier cannot reach the measurement; then checked.
& $Py -m imaging.cli analyse --workspace $Workspace --case $Case *>> $Log
if ($LASTEXITCODE) { Say "STOP: map measurement failed (see log)"; exit 1 }
$img = (& $Py -c @"
import sys, collections
from app.services import Workspace
c = collections.Counter(r.extra.get('record_kind') for r in Workspace(sys.argv[1]).store().all() if r.case_id == sys.argv[2])
print(c['image'], c['image_measurement'], c['image_reading'] + c['image_observation'])
"@ $Workspace $Case).Trim()
if ($img -ne "13 54 0") { Say "STOP: image inputs differ from stage 1 (images, measurements, model readings = $img; expected 13 54 0)"; exit 1 }
Say "images: 13 images, 54 map measurements, no model readings (as in stage 1)"

# The lock: while it exists and this process lives, the Wijkscan-tool runs no model (app/jobs.py f5_lock).
# Removed in "finally", also when the run fails or is stopped with Ctrl+C. If the window is closed with X,
# the file stays, but the app ignores it because this PID is gone.
$Lock = Join-Path $Workspace "f5.lock"
if (Test-Path $Lock) {
    $old = $null; try { $old = Get-Content -Raw -Encoding utf8 $Lock | ConvertFrom-Json } catch {}
    if ($old -and $old.pid -and (Get-Process -Id $old.pid -ErrorAction SilentlyContinue)) {
        Say "STOP: another F5 measurement is running (PID $($old.pid))"; exit 1
    }
}
Set-Content -Encoding utf8 $Lock (@{ pid = $PID; started = (Get-Date).ToString("o"); what = "F5" } | ConvertTo-Json -Compress)
$code = 1
try {
    # 3. conditions: no report running in the app, mains power, enough free memory, no sleep
    $appJobs = @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'app\.jobs run' })
    if ($appJobs.Count) { Say "STOP: the Wijkscan-tool is making a report. Start F5 when it is done (tab 2 shows progress)."; return }
    if (-not (OnMains)) { Say "STOP: on battery. Plug in the charger and start again."; return }
    & ollama stop qwen2.5:7b 2>$null | Out-Null
    Start-Sleep -Seconds 10
    if ((FreeGB) -lt $MinFreeGB) {
        Say "STOP: free memory $(FreeGB) GB < $MinFreeGB GB. Close these (largest first), then start again:"
        Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 6 |
            ForEach-Object { Say ("   {0}  {1:N0} MB" -f $_.Name, ($_.WorkingSet64 / 1MB)) }
        return
    }
    Add-Type -Namespace F5 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
    [F5.Power]::SetThreadExecutionState([uint32]"0x80000001") | Out-Null      # no sleep while this window runs
    Say "start: free memory $(FreeGB) GB, on mains"

    # 4. the run
    $args_ = @("-m", "experiments.cli", "run", "E2", "--workspace", $Workspace, "--case", $Case, "--seed", "42", "--cold", "--cpu-only")
    if ($Partial) { $args_ += @("--section", "Sporten", "--section", "Actieve mobiliteit") }
    $t = if ($Tag) { $Tag } elseif ($Partial) { "f5-partial" } else { "" }
    if ($t) { $args_ += @("--tag", $t) }
    $t0 = Get-Date
    & $Py @args_ *>> $Log
    $code = $LASTEXITCODE
    Say ("run finished: exit $code after {0:N1} min" -f ((Get-Date) - $t0).TotalMinutes)

    # 5. the verdict, numbers only
    $check = @'
import json, sys
from pathlib import Path
ws, partial = Path(sys.argv[1]), sys.argv[2] == "1"
recs = [json.loads(p.read_text(encoding="utf-8")) for p in (ws / "runs").glob("*.json")]
recs = [r for r in recs if r["experiment"]["id"] == "E2"]
if not recs:
    print("no E2 run record found"); sys.exit(0)
r = max(recs, key=lambda r: r["run_id"])
res = r["results"][0]
t = res["totals"]
peak = (t.get("model_peak_mb") or 0) / 1024
failed = len(res.get("failed_sections") or [])
rt = r.get("runtime", {})
print(f"record {r['run_id']}: code {r['code_version']}, cpu_only {rt.get('cpu_only')}, cold {rt.get('cold_start')}, "
      f"{(t.get('wall_s') or 0) / 60:.1f} min, failed sections {failed}, peak model memory {peak:.1f} GiB")
ok = failed == 0 and peak <= 9.6 and rt.get("cpu_only") and r["code_version"] == "44def27" and res.get("report_run_id")
print(("F5 PARTIAL (two themes): " if partial else "F5: ") + ("PASS" if ok else "NOT MET"))
'@
    $tmp = Join-Path $Workspace "f5_check.py"
    Set-Content -Encoding utf8 $tmp $check
    & $Py $tmp $Workspace $(if ($Partial) { "1" } else { "0" }) | ForEach-Object { Say $_ }
    Remove-Item $tmp
    if ($code -eq 0) {
        Say "The report is ready for review: Wijkscan-tool > 3 Beoordelen > Startpunt (marked F5-meting)."
    } else {
        Say "F5 DID NOT FINISH (exit $code): there is no new report. Take a photo of this window, start F5 again with"
        Say "   the icon, and log the stop as an infrastructure fault (crash, power, sleep)."
    }
} finally {
    Remove-Item -Force -ErrorAction SilentlyContinue $Lock
    Say "log: $Log"
}
exit $code
