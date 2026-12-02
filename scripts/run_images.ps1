# Descriptive image step for the visit: the vision model (qwen2.5vl:7b) reads the infographics and describes
# the symbol maps of one case, next to the deterministic map measurements. Measures time per image, peak
# memory and how many readings the checks flag. NOT part of F5: F5 runs in f5-workspace\ with the map
# measurements only (as in stage 1); this script refuses that folder. Vision as an input is tested later,
# in the final configuration (new freeze).
#
#   powershell -ExecutionPolicy Bypass -File run_images.ps1 [-Workspace <work folder>] [-Case euterpepark-oss]
#
# Runs only when no writing model is loaded in Ollama, no F5 measurement runs and no app report is being made.
# Every reading starts "unconfirmed": the researcher confirms or corrects it in tab 1b. The log and the
# summary file hold numbers and ids only.
param(
    [string]$Workspace = "",
    [string]$Case = "euterpepark-oss",
    [string]$Model = "vision_qwen25vl",
    [int]$Samples = 1,                 # images go at 896 px (app default): 6.5 min per infographic on CPU, 2 Dec
    [double]$MinFreeGB = 9.0
)
$ErrorActionPreference = "Continue"
$PSDefaultParameterValues['*:ErrorAction'] = 'Stop'
$Root = $PSScriptRoot
if (Test-Path (Join-Path $Root "app\src")) { $Code = Join-Path $Root "app"; $Installed = $true }
else { $Code = (Resolve-Path (Join-Path $Root "..")).Path; $Installed = $false }
Set-Location $Code
if (-not $Workspace) { $Workspace = if ($env:INNO_WORKSPACE) { $env:INNO_WORKSPACE } elseif ($Installed) { Join-Path $Root "workspace" } else { Join-Path $Code "workspace" } }
$Workspace = (Resolve-Path $Workspace).Path
$Py = if ($env:INNO_PYTHON) { $env:INNO_PYTHON } elseif (Test-Path (Join-Path $Root ".venv\Scripts\python.exe")) { Join-Path $Root ".venv\Scripts\python.exe" } else { Join-Path $Code ".venv\Scripts\python.exe" }
$env:PYTHONPATH = "src"; $env:PYTHONUTF8 = "1"
$Stamp = Get-Date -Format "yyyyMMdd-HHmm"
$Log = Join-Path $Workspace "images-$Stamp.log"
function Say($m) { $l = (Get-Date -Format "HH:mm:ss") + " " + $m; Write-Host $l; Add-Content -Encoding utf8 $Log $l }
function FreeGB { [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1) }
# Ollama 0.40.19 runs the model in a separate "llama-server" process; count it with the Ollama processes.
function OllamaGiB { [math]::Round(((Get-Process -Name "ollama*", "llama-server", "ollama_llama_server" -ErrorAction SilentlyContinue | Measure-Object WorkingSet64 -Sum).Sum) / 1GB, 2) }
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { $env:Path += ";$env:LOCALAPPDATA\Programs\Ollama" }

Say "== image reading (descriptive, not F5): case $Case, model $Model, $Samples samples, work folder $Workspace"

# 1. never the F5 folder, never next to F5, an app report or a loaded writing model
$f5dirs = @((Join-Path $Root "f5-workspace"), $env:INNO_F5_WORKSPACE) | Where-Object { $_ }
foreach ($d in $f5dirs) {
    if ((Test-Path $d) -and ((Resolve-Path $d).Path -eq $Workspace)) { Say "STOP: $Workspace is the F5 work folder; vision readings never go there"; exit 1 }
}
foreach ($d in @($Workspace) + $f5dirs) {
    $lock = Join-Path $d "f5.lock"
    if (Test-Path $lock) {
        $info = $null; try { $info = Get-Content -Raw -Encoding utf8 $lock | ConvertFrom-Json } catch {}
        if ($info -and $info.pid -and (Get-Process -Id $info.pid -ErrorAction SilentlyContinue)) {
            Say "STOP: the F5 measurement is running (PID $($info.pid)): wait until it is done"; exit 1
        }
    }
}
$jobs = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'app\.jobs\s+run' }
if ($jobs) { Say "STOP: the Wijkscan-tool is making a report (PID $($jobs.ProcessId -join ', ')): wait until it is done"; exit 1 }
$vision = (& $Py -c "import sys; from app.services import Workspace; print(Workspace(sys.argv[1]).models()[sys.argv[2]]['model'])" $Workspace $Model).Trim()
if ($LASTEXITCODE -or -not $vision) { Say "STOP: unknown model $Model (config/models.toml)"; exit 1 }
if (-not ((ollama list) -match [regex]::Escape($vision))) { Say "STOP: $vision is not installed in Ollama"; exit 1 }
$loaded = @(ollama ps | Select-Object -Skip 1 | ForEach-Object { ($_ -split '\s+')[0] } | Where-Object { $_ })
$writing = @($loaded | Where-Object { $_ -ne $vision })
if ($writing.Count) { Say "STOP: a writing model is loaded ($($writing -join ', ')). Wait a few minutes until Ollama unloads it, or run: ollama stop $($writing[0])"; exit 1 }
if ($loaded -contains $vision) { ollama stop $vision | Out-Null; Start-Sleep 3 }       # cold start, like the model runs
$free = FreeGB
Say "checks: no F5, no app report, no model loaded; free memory $free GB"
if ($free -lt $MinFreeGB) {
    Say "STOP: free memory $free GB, below $MinFreeGB GB. Close the browser, Teams, Outlook and start again. Largest programs:"
    Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 8 | ForEach-Object { Say ("   {0,-28} {1,6:N2} GB" -f $_.ProcessName, ($_.WorkingSet64 / 1GB)) }
    exit 1
}
$known = (& $Py -c "import sys; from app.services import Workspace; w = Workspace(sys.argv[1]); print(bool(w.has_data() and sys.argv[2] in w.cases()))" $Workspace $Case).Trim()
if ($known -ne "True") { Say "STOP: case $Case is not in ${Workspace}: import the data in tab 1 first"; exit 1 }

# 2. the run, with memory sampled every 2 s (sum of the Ollama processes, as for F1; and the whole system)
$total = (Get-CimInstance Win32_OperatingSystem).TotalVisibleMemorySize / 1MB
$args_ = @("-m", "imaging.cli", "analyse", "--workspace", "`"$Workspace`"", "--case", $Case, "--vision-model", $Model, "--samples", "$Samples")
$out = Join-Path $Workspace "images-$Stamp.out"
$t0 = Get-Date
$p = Start-Process -FilePath $Py -ArgumentList $args_ -NoNewWindow -PassThru -RedirectStandardOutput $out -RedirectStandardError "$out.err"
$null = $p.Handle        # keep the process handle, or Windows PowerShell 5.1 reports no exit code afterwards
$peakOllama = 0.0; $peakSys = 0.0
while (-not $p.HasExited) {
    $o = OllamaGiB; if ($o -gt $peakOllama) { $peakOllama = $o }
    $s = [math]::Round($total - (FreeGB), 2); if ($s -gt $peakSys) { $peakSys = $s }
    Start-Sleep -Seconds 2
}
$p.WaitForExit(); $code = $p.ExitCode
$min = [math]::Round(((Get-Date) - $t0).TotalMinutes, 1)
Say ("analyse exit $code after $min min; peak memory: Ollama processes {0} GiB, system {1} of {2:N1} GiB" -f $peakOllama, $peakSys, $total)
if ($null -eq $code -or $code -ne 0) { Say "STOP: image analysis failed, exit code '$code' (see $out.err)"; exit 1 }

# 3. per image: seconds, values read, values the checks flag, values the samples disagree on (numbers only)
$summary = Join-Path $Workspace "images-$Stamp.json"
# The Python goes through a file: Windows PowerShell 5.1 strips the double quotes from "python -c" code.
$sumPy = Join-Path $env:TEMP "run_images_summary.py"
Set-Content -Encoding utf8 -Path $sumPy -Value @"
import json, sys
from pathlib import Path
from app.services import Workspace
ws, case, minutes, peak_o, peak_s, out = Workspace(sys.argv[1]), sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
d = ws.images_dir(case)
s = json.loads((d / 'summary.json').read_text(encoding='utf-8'))
rows = []
for img, item in s['images'].items():
    row = {'image': img, 'kind': item.get('kind')}
    r, m = d / f'{img}_reading.json', d / f'{img}_description.json'
    if r.exists():
        x = json.loads(r.read_text(encoding='utf-8'))
        rd = x.get('readings', [])
        row.update(seconds=round(x.get('latency_s', 0), 1), values=len(rd),
                   flagged=sum(1 for v in rd if v.get('checks')),
                   samples_disagree=sum(1 for v in rd if (v.get('agreement') or 0) < 1),
                   errors=len(x.get('errors') or []))
    elif m.exists():
        x = json.loads(m.read_text(encoding='utf-8'))
        row.update(seconds=round(x.get('latency_s') or 0, 1), observations=len(x.get('observations') or []),
                   errors=int(bool(x.get('error'))))
    elif str(item.get('status', '')).startswith('failed'):
        row.update(failed=str(item['status'])[8:60])            # e.g. a call that timed out
    else:
        continue
    rows.append(row)
res = {'case': case, 'model': sys.argv[7], 'minutes': minutes, 'peak_ollama_gib': peak_o, 'peak_system_gib': peak_s,
       'records_added': s.get('records_added'), 'images': rows}
Path(out).write_text(json.dumps(res, indent=2), encoding='utf-8')
for r in rows:
    print('   ' + ', '.join(f'{k} {v}' for k, v in r.items()))
print(f"   read: {sum(r.get('values', 0) for r in rows)} values, flagged by the checks: {sum(r.get('flagged', 0) for r in rows)}, "
      f"samples disagree: {sum(r.get('samples_disagree', 0) for r in rows)}, map observations: {sum(r.get('observations', 0) for r in rows)}, "
      f"images failed: {sum(1 for r in rows if 'failed' in r)}")
"@
& $Py $sumPy $Workspace $Case $min $peakOllama $peakSys $summary $Model 2>&1 | ForEach-Object { Say "$_" }
if ($LASTEXITCODE) { Say "WARNING: the summary failed (exit $LASTEXITCODE); the readings themselves are stored" }
Say "summary: $summary"
Say "Next: tab 1b > confirm or correct each reading (unconfirmed readings are flagged in every claim that uses them)."
ollama stop $vision | Out-Null
exit 0
