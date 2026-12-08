"""Tab 1 "Kies map…": the Windows folder picker in a short PowerShell subprocess, and a preview of the folder.

The picker is the FolderBrowserDialog that scripts/run_f5.ps1 also uses, shown with a TopMost owner form so it
opens on top of the browser. It runs on this laptop only (the app listens on 127.0.0.1). Nothing is read from
the chosen folder except file and folder names, to count them.
"""
from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

FALLBACK = "Plak het pad in het vak"
TIMEOUT_S = 600          # the researcher may take a while to find the folder

# The initial folder comes in through an environment variable, so no path is ever quoted into the script.
PS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Windows.Forms
$owner = New-Object System.Windows.Forms.Form -Property @{ TopMost = $true; ShowInTaskbar = $false }
$dlg = New-Object System.Windows.Forms.FolderBrowserDialog
$dlg.Description = 'Kies de map met bronbestanden (bij een Wijkscan: de map met de submappen per perspectief)'
$dlg.ShowNewFolderButton = $false
if ($env:INNO_PICK_START -and (Test-Path -LiteralPath $env:INNO_PICK_START)) { $dlg.SelectedPath = $env:INNO_PICK_START }
$r = $dlg.ShowDialog($owner)
$owner.Dispose()
if ($r -eq [System.Windows.Forms.DialogResult]::OK) { [Console]::Out.Write($dlg.SelectedPath) }
"""


@dataclass
class PickResult:
    status: str                      # "chosen", "cancelled" or "unavailable"
    path: str = ""
    reason: str = ""                 # for the log only; the screen shows FALLBACK


def pick_folder(start: str = "", runner: Callable = subprocess.run, platform: str = sys.platform) -> PickResult:
    """Open the picker and wait for it. Cancel gives "cancelled"; any failure gives "unavailable" (never raises)."""
    if not platform.startswith("win"):
        return PickResult("unavailable", reason="not Windows")
    env = {**os.environ, "INNO_PICK_START": start or ""}
    try:
        p = runner(["powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass", "-Command", PS_SCRIPT],
                   capture_output=True, timeout=TIMEOUT_S, env=env,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError) as exc:
        return PickResult("unavailable", reason=type(exc).__name__)
    if p.returncode != 0:
        return PickResult("unavailable", reason=f"exit {p.returncode}")
    out = p.stdout.decode("utf-8", errors="replace") if isinstance(p.stdout, bytes) else (p.stdout or "")
    out = out.strip().lstrip("﻿")
    return PickResult("chosen", out) if out else PickResult("cancelled")


@dataclass
class FolderPreview:
    name: str
    exists: bool
    wijkscan: bool = False
    groups: list[tuple[str, int]] = field(default_factory=list)   # (subfolder, files in it, recursively)
    loose_files: int = 0                                          # files directly in the folder

    @property
    def total(self) -> int:
        return self.loose_files + sum(n for _, n in self.groups)


def _visible(p: Path) -> bool:
    return not p.name.startswith((".", "~$")) and p.name.lower() not in ("desktop.ini", "thumbs.db")


def folder_preview(path: str) -> FolderPreview:
    """Folder name and the number of files per subfolder (a Wijkscan has one subfolder per perspective)."""
    p = Path(path.strip().strip('"')) if path else Path()
    if not path or not p.is_dir():
        return FolderPreview(p.name or path, False)
    try:
        subdirs = sorted((d for d in p.iterdir() if d.is_dir() and _visible(d)), key=lambda d: d.name.lower())
        groups = [(d.name, sum(1 for f in d.rglob("*") if f.is_file() and _visible(f))) for d in subdirs]
        loose = sum(1 for f in p.iterdir() if f.is_file() and _visible(f))
    except OSError:
        return FolderPreview(p.name, False)
    return FolderPreview(p.name, True, any("perspectief" in d.lower() for d, _ in groups), groups, loose)


def preview_lines(pv: FolderPreview) -> list[str]:
    """Short Dutch lines for the screen."""
    if not pv.exists:
        return [f"Map niet gevonden: {pv.name or '(leeg)'}"]
    kind = "Wijkscan-map (submappen per perspectief)" if pv.wijkscan else "Buurtscan-map (bestanden naast elkaar)"
    lines = [f"📁 **{pv.name}** · {kind} · {pv.total} bestanden"]
    lines += [f"- {name}: {n} bestand{'en' if n != 1 else ''}" for name, n in pv.groups]
    if pv.loose_files and pv.groups:
        lines.append(f"- (los in de map): {pv.loose_files} bestand{'en' if pv.loose_files != 1 else ''}")
    if pv.total == 0:
        lines.append("Deze map is leeg.")
    return lines
