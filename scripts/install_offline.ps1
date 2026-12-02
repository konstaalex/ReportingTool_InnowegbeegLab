# Offline install of the reporting tool (InnoBeweegLab). No internet needed; no research data in the package.
#
#   Right-click > "Run with PowerShell", or:
#   powershell -ExecutionPolicy Bypass -File install_offline.ps1 [-Root "$env:USERPROFILE\InnoBeweegLab"] [-Vision yes|no]
#
# Installs what is missing (Python 3.11.9 for this user, Git 2.56.0 - asks for admin approval once,
# Ollama 0.40.18 for this user), copies the qwen2.5:7b model and the vision model qwen2.5vl:7b
# (asked; default yes; needs 21 GB free disk, 15 without it), and checks out two folders from ONE git bundle:
#   app\   tag demo-1    the Wijkscan-tool (desktop icon "Wijkscan-tool")
#   f5\    tag freeze-2  the frozen code (44def27) for the F5 measurement (desktop icon "Start F5-meting")
# Both use one Python environment (.venv), the same Ollama and the same model. Then it runs the tests of
# both folders and one model smoke test, and makes the two desktop icons. Safe to run again.
param(
    [string]$Root = "$env:USERPROFILE\InnoBeweegLab",
    [ValidateSet("ask", "yes", "no")][string]$Vision = "ask",
    [switch]$SkipSmoke,
    [switch]$NoShortcuts,
    [switch]$NoPause
)
# Cmdlet errors stop the script; native programs (git, python) are checked by exit code, because in
# Windows PowerShell 5.1 "Stop" would also turn their normal stderr output into a fatal error.
$ErrorActionPreference = "Continue"
$PSDefaultParameterValues['*:ErrorAction'] = 'Stop'
$P = $PSScriptRoot
$Freeze = "44def27"
$Bundle = Join-Path $P "repo\reporting-tool.bundle"
$Log = Join-Path $P ("install-" + (Get-Date -Format "yyyyMMdd-HHmm") + ".log")
$T0 = Get-Date
function Say($m) { $l = (Get-Date -Format "HH:mm:ss") + " " + $m; Write-Host $l; Add-Content -Encoding utf8 $Log $l }
function Fail($m) {
    Say "FAILED: $m"; Say "Log: $Log"
    try { if (-not $NoPause) { Read-Host "Press Enter to close" | Out-Null } } catch {}
    exit 1
}
function RefreshPath { $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User") }
function Install($exe, $argList) {
    Say "   installing $(Split-Path $exe -Leaf)"
    $p = Start-Process -FilePath $exe -ArgumentList $argList -Wait -PassThru
    if ($p.ExitCode -ne 0) { Fail "$(Split-Path $exe -Leaf) exit code $($p.ExitCode)" }
}
# Copy one Ollama model (blobs + manifest) from the package and check every blob by its sha256 name.
function CopyModel($dir, $rel) {
    $models = if ($env:OLLAMA_MODELS) { $env:OLLAMA_MODELS } else { "$env:USERPROFILE\.ollama\models" }
    New-Item -ItemType Directory -Force "$models\blobs", (Split-Path "$models\$rel") | Out-Null
    foreach ($b in Get-ChildItem "$dir\blobs" -File) {
        $dst = "$models\blobs\$($b.Name)"
        if (-not ((Test-Path $dst) -and (Get-Item $dst).Length -eq $b.Length)) { Copy-Item $b.FullName $dst }
        $want = $b.Name -replace '^sha256-', ''
        if ((Get-FileHash $dst -Algorithm SHA256).Hash.ToLower() -ne $want) { Fail "model file damaged: $($b.Name)" }
    }
    Copy-Item "$dir\$rel" "$models\$rel" -Force
}
# A detached checkout of one tag from the bundle, CRLF like the laptop the counted runs came from
# (the run fingerprints hash the file bytes).
function Checkout($dir, $tag) {
    if (-not (Test-Path "$dir\.git")) {
        git -c core.autocrlf=true clone --quiet --no-checkout $Bundle $dir
        if ($LASTEXITCODE) { Fail "git clone into $dir" }
        git -C $dir config core.autocrlf true
    } else {
        git -C $dir fetch --quiet --tags $Bundle
        if ($LASTEXITCODE) { Fail "git fetch into $dir" }
    }
    git -C $dir -c advice.detachedHead=false checkout --quiet --detach $tag
    if ($LASTEXITCODE) { Fail "git checkout $tag in $dir" }
    if (git -C $dir status --porcelain -- src prompts config requirements.txt) { Fail "src/, prompts/ or config/ changed in $dir" }
    Say "   $dir at $tag ($((git -C $dir rev-parse --short HEAD).Trim())), clean"
}

Say "== 0. Checks"
# Files from a download link carry the "from the internet" mark (Zone.Identifier); the installers would then
# show pop-ups or stop silently. Remove that mark from everything in the package first.
$blocked = @(Get-ChildItem -Recurse -File $P | Where-Object { Get-Item -LiteralPath $_.FullName -Stream Zone.Identifier -ErrorAction SilentlyContinue })
Get-ChildItem -Recurse -File $P | Unblock-File
Say "   files unblocked: $($blocked.Count) carried the 'from the internet' mark"
if (-not [Environment]::Is64BitOperatingSystem) { Fail "needs 64-bit Windows" }
foreach ($f in "installers\python-3.11.9-amd64.exe", "installers\Git-2.56.0.4-64-bit.exe", "installers\OllamaSetup-0.40.18.exe",
               "repo\reporting-tool.bundle", "wheels\requirements-lock.txt", "model\blobs") {
    if (-not (Test-Path (Join-Path $P $f))) { Fail "missing in the package: $f" }
}
$hasVisionFiles = Test-Path (Join-Path $P "model-vision\blobs")
if ($Vision -eq "ask") {
    if ($hasVisionFiles) {
        $a = Read-Host "Also install the vision model qwen2.5vl:7b (about 6 GB; reads infographics and symbol maps)? [Y/n]"
        $Vision = if ($a -match '^(n|no|nee)$') { "no" } else { "yes" }
    } else { Say "   note: this package has no vision model (folder model-vision); installing without it"; $Vision = "no" }
}
if ($Vision -eq "yes" -and -not $hasVisionFiles) { Fail "the vision model is not in this package (folder model-vision)" }
$need = if ($Vision -eq "yes") { 21 } else { 15 }
New-Item -ItemType Directory -Force $Root | Out-Null
$free = [math]::Round((Get-PSDrive ($Root.Substring(0, 1))).Free / 1GB, 1)
if ($free -lt $need) { Fail "needs about $need GB free disk space, found $free GB" }
Say ("   disk free {0} GB (needs about {1}), RAM {2} GiB, vision model: {3}" -f $free, $need,
     [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1), $Vision)

Say "== 1. Python 3.11"
$py311 = "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"
if (-not (Test-Path $py311)) {
    Install "$P\installers\python-3.11.9-amd64.exe" "/quiet InstallAllUsers=0 PrependPath=0 Include_launcher=1 Include_test=0 Shortcuts=0"
}
if (-not (Test-Path $py311)) { Fail "Python 3.11 not found after install" }
Say "   $(& $py311 --version)"

Say "== 2. Git"
RefreshPath
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Say "   Windows asks for admin approval for Git: click Yes"
    Install "$P\installers\Git-2.56.0.4-64-bit.exe" "/VERYSILENT /NORESTART /SUPPRESSMSGBOXES /SP- /NOCANCEL"
    RefreshPath
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { $env:Path += ";C:\Program Files\Git\cmd" }
Say "   $(git --version)"

Say "== 3. Ollama"
$ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Test-Path $ollama)) {
    Install "$P\installers\OllamaSetup-0.40.18.exe" "/VERYSILENT /NORESTART /SUPPRESSMSGBOXES"
}
if (-not (Test-Path $ollama)) { Fail "Ollama not found after install" }
$env:Path += ";$(Split-Path $ollama)"
Say "   $(& $ollama --version 2>&1 | Select-Object -Last 1)"

Say "== 4. Models (copied from the package, checked by sha256)"
CopyModel "$P\model" "manifests\registry.ollama.ai\library\qwen2.5\7b"
if ($Vision -eq "yes") { CopyModel "$P\model-vision" "manifests\registry.ollama.ai\library\qwen2.5vl\7b" }
$up = $false
try { Invoke-RestMethod http://127.0.0.1:11434/api/version -TimeoutSec 3 | Out-Null; $up = $true } catch {}
if (-not $up) { Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden; Start-Sleep -Seconds 6 }
$list = & $ollama list
if (-not ($list -match "qwen2.5:7b")) { Fail "Ollama does not list qwen2.5:7b" }
if ($Vision -eq "yes" -and -not ($list -match "qwen2.5vl:7b")) { Fail "Ollama does not list qwen2.5vl:7b" }
Say "   qwen2.5:7b ready$(if ($Vision -eq 'yes') { ', qwen2.5vl:7b ready' } else { '; no vision model: infographics and symbol maps stay not checked' })"

Say "== 5. Code: app\ (demo-1) and f5\ (freeze-2) from one git bundle"
Checkout (Join-Path $Root "app") "demo-1"
Checkout (Join-Path $Root "f5") "freeze-2"
$head = (git -C (Join-Path $Root "f5") rev-parse --short HEAD).Trim()
if ($head -ne $Freeze) { Fail "f5\ is at $head, expected $Freeze" }

Say "== 6. Python packages (offline, from the wheels, one environment for both folders)"
$Py = "$Root\.venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { & $py311 -m venv "$Root\.venv" }
& $Py -m pip install --quiet --no-index --find-links "$P\wheels" --upgrade pip *>> $Log
& $Py -m pip install --quiet --no-index --find-links "$P\wheels" -r "$P\wheels\requirements-lock.txt" *>> $Log
if ($LASTEXITCODE) { Fail "pip install from the wheels (see log)" }
Say "   $((& $Py -m pip list --format freeze | Measure-Object).Count) packages"

Say "== 7. Helper scripts and work folders"
foreach ($f in "run_f5.ps1", "start_app.bat", "stop_app.bat", "DEMO.md") { Copy-Item (Join-Path $P $f) (Join-Path $Root $f) -Force }
New-Item -ItemType Directory -Force "$Root\workspace", "$Root\f5-workspace" | Out-Null

Say "== 8. Tests (synthetic data only)"
$env:PYTHONPATH = "src"; $env:PYTHONUTF8 = "1"
foreach ($d in "app", "f5") {
    Push-Location (Join-Path $Root $d)
    $t = & $Py -m pytest -q -p no:cacheprovider 2>&1
    $code = $LASTEXITCODE
    Pop-Location
    $t | Add-Content -Encoding utf8 $Log
    Say "   ${d}: $($t | Select-Object -Last 1)"
    if ($code) { Fail "tests in $d (see log)" }
}

if (-not $SkipSmoke) {
    Say "== 9. Model smoke test (one short call, local)"
    Push-Location (Join-Path $Root "app")
    & $Py -m llm.cli check *>> $Log
    $s = & $Py -m llm.cli smoke local_qwen7b 2>&1
    $code = $LASTEXITCODE
    Pop-Location
    $s | Add-Content -Encoding utf8 $Log
    if ($code) { Fail "model smoke test (see log)" }
    Say "   smoke test OK"
    & $ollama stop qwen2.5:7b 2>$null | Out-Null
}

if (-not $NoShortcuts) {
    Say "== 10. Desktop icons"
    $sh = New-Object -ComObject WScript.Shell
    $desk = [Environment]::GetFolderPath("Desktop")
    $l = $sh.CreateShortcut((Join-Path $desk "Wijkscan-tool.lnk"))
    $l.TargetPath = Join-Path $Root "start_app.bat"; $l.WorkingDirectory = $Root
    $l.IconLocation = "$env:SystemRoot\System32\imageres.dll,1"; $l.Description = "Wijkscan-tool (InnoBeweegLab)"
    $l.WindowStyle = 7; $l.Save()
    $l = $sh.CreateShortcut((Join-Path $desk "Start F5-meting.lnk"))
    $l.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $l.Arguments = "-NoExit -NoProfile -ExecutionPolicy Bypass -File `"$Root\run_f5.ps1`""
    $l.WorkingDirectory = $Root; $l.IconLocation = "$env:SystemRoot\System32\imageres.dll,144"
    $l.Description = "F5-meting: E2, seed 42, CPU-only (freeze-2)"; $l.Save()
    Say "   Wijkscan-tool, Start F5-meting"
}
Say ("== Done in {0:N0} min. Installed in $Root" -f ((Get-Date) - $T0).TotalMinutes)
Say "   Wijkscan-tool: desktop icon (or $Root\start_app.bat); stop with $Root\stop_app.bat"
Say "   F5: desktop icon 'Start F5-meting'. See $Root\DEMO.md"
Say "   Log: $Log"
