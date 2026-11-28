"""Theme choices for survey questions that config/survey_mapping.toml does not map (FR3).

The researcher picks a theme for an unmapped question in tab 1. The choice is stored in the work folder,
never in config/:

    <workspace>/survey_mapping_overrides.toml    one [[question]] per choice, status "proposed by <name>"
    <workspace>/audit/mapping_log.jsonl          append-only, hash-chained log of every choice
    <workspace>/config_effective/                a copy of config/ whose survey_mapping.toml has the
                                                 overrides appended

activate() points INNO_CONFIG_DIR at config_effective/ for this process (and the report jobs it starts),
so a re-ingest applies the choices and every run record carries the changed survey_mapping fingerprint.
Without overrides nothing changes: INNO_CONFIG_DIR is not set and config/ is used as it is. The frozen
F5 measurement never sees the overrides: it runs in its own process from its own work folder.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import tomllib
from pathlib import Path
from typing import Optional

from ingestion import config as cfg
from ingestion.models import THEMES

FILE = "survey_mapping_overrides.toml"
LOG = ("audit", "mapping_log.jsonl")
EFFECTIVE = "config_effective"
GENERAL_CHOICE = ""                          # theme = "" in survey_mapping.toml: general / cross-cutting
CHOICES = list(THEMES) + [GENERAL_CHOICE]
_BASE = cfg.REPO_ROOT / "config"             # the shipped config, never written


def _q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)          # a TOML basic string is a JSON string


def unmapped_questions(ws, case_id: Optional[str] = None) -> list[dict]:
    """Resident questions without a theme mapping: one row per question (and matrix item)."""
    rows: dict[tuple, dict] = {}
    for r in ws.store().all():
        if r.perspective != "bewoners" or not r.needs_manual_mapping:
            continue
        if r.extra.get("record_kind") not in ("survey_answer", "survey_tally"):
            continue
        if case_id and r.case_id != case_id:
            continue
        key = (r.extra.get("question_key", ""), r.subtheme or None)
        row = rows.setdefault(key, {"question_key": key[0], "item": key[1], "records": 0, "cases": set(),
                                    "files": set()})
        row["records"] += 1
        row["cases"].add(r.case_id)
        row["files"].add(r.source_file)
    return [dict(v, cases=sorted(v["cases"]), files=sorted(v["files"])) for v in rows.values()]


def load(ws) -> list[dict]:
    p = ws.p(FILE)
    if not p.exists():
        return []
    return tomllib.loads(p.read_text(encoding="utf-8")).get("question", [])


def _write(ws, entries: list[dict]) -> None:
    lines = ["# Theme choices made in the review screen for questions that config/survey_mapping.toml does not",
             "# map. PROPOSED by the named researcher, not confirmed by InnoBeweegLab. Applied on re-ingest.",
             "# Made by the tool; edit only through the review screen (every change is in audit/mapping_log.jsonl).",
             ""]
    for e in entries:
        lines.append("[[question]]")
        for k in ("id", "match", "item", "theme", "label", "status", "proposed_by", "proposed_on"):
            if e.get(k) is not None:
                lines.append(f"{k} = {_q(str(e[k]))}")
        lines.append("")
    p = ws.p(FILE)
    tmp = p.with_suffix(".tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8")
    os.replace(tmp, p)


def _log(ws, entry: dict) -> None:
    p = ws.p(*LOG)
    p.parent.mkdir(parents=True, exist_ok=True)
    prev = "0" * 64
    if p.exists():
        last = [x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        if last:
            prev = json.loads(last[-1])["hash"]
    entry = {**entry, "prev": prev}
    entry["hash"] = hashlib.sha256(json.dumps(entry, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def log_entries(ws) -> list[dict]:
    p = ws.p(*LOG)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def verify_log(ws) -> list[str]:
    """Problems in the mapping log (an edited or removed line breaks the chain)."""
    out, prev = [], "0" * 64
    for i, e in enumerate(log_entries(ws), 1):
        body = {k: v for k, v in e.items() if k != "hash"}
        if e.get("prev") != prev:
            out.append(f"regel {i}: schakel met de vorige regel klopt niet")
        if hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest() != e.get("hash"):
            out.append(f"regel {i}: inhoud gewijzigd")
        prev = e.get("hash")
    return out


def propose(ws, question_key: str, item: Optional[str], theme: str, label: str, proposed_by: str) -> dict:
    """Store (or replace) the theme choice for one question; written to the mapping log."""
    if not proposed_by.strip():
        raise ValueError("vul je naam in")
    if theme not in CHOICES:
        raise ValueError(f"onbekend thema: {theme!r}")
    if not question_key.strip():
        raise ValueError("lege vraag")
    qid = "override_" + hashlib.sha256(f"{question_key}|{item or ''}".encode()).hexdigest()[:10]
    entry = {"id": qid, "match": question_key, "item": item, "theme": theme,
             "label": (label or question_key).strip()[:120], "status": f"proposed by {proposed_by.strip()}",
             "proposed_by": proposed_by.strip(), "proposed_on": dt.date.today().isoformat()}
    entries = [e for e in load(ws) if e["id"] != qid] + [entry]
    _write(ws, entries)
    _log(ws, {"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "actor": proposed_by.strip(),
              "action": "propose_theme", "question_id": qid, "question": question_key, "item": item,
              "theme": theme or "Algemeen", "label": entry["label"]})
    activate(ws)
    return entry


def effective_dir(ws) -> Optional[Path]:
    """config/ plus the overrides, rebuilt when either changed. None when there are no overrides."""
    entries = load(ws)
    if not entries:
        return None
    base = _BASE / "survey_mapping.toml"
    extra = ws.p(FILE).read_text(encoding="utf-8")
    stamp = hashlib.sha256(b"".join(f.read_bytes() for f in sorted(_BASE.rglob("*.toml"))) + extra.encode()).hexdigest()
    out = ws.p(EFFECTIVE)
    marker = out / ".stamp"
    if not (marker.exists() and marker.read_text(encoding="utf-8") == stamp):
        if out.exists():
            shutil.rmtree(out)
        shutil.copytree(_BASE, out)
        text = base.read_text(encoding="utf-8").rstrip("\n")
        body = "\n".join(x for x in extra.splitlines() if not x.startswith("#"))
        (out / "survey_mapping.toml").write_text(
            text + "\n\n# ---- Overrides from the work folder (survey_mapping_overrides.toml), PROPOSED ----\n"
            + body + "\n", encoding="utf-8")
        tomllib.loads((out / "survey_mapping.toml").read_text(encoding="utf-8"))      # still valid TOML
        marker.write_text(stamp, encoding="utf-8")
    return out


def activate(ws) -> Optional[Path]:
    """Use the effective config in this process when the work folder has overrides; otherwise config/."""
    d = effective_dir(ws)
    if d is None:
        if Path(os.environ.get("INNO_CONFIG_DIR", "")).name == EFFECTIVE:   # leave a config dir set by someone else
            os.environ.pop("INNO_CONFIG_DIR")
    else:
        os.environ["INNO_CONFIG_DIR"] = str(d)
    cfg._load.cache_clear()                      # the effective file may have changed under the same path
    return d
