"""Stage 2 and stage 3 counted runs (deviation log 7 Dec 2026), from the freeze-2 checkout, untagged,
--cold --cpu-only, in the stage-1 workspace. Numbers only in the progress file; never text.
Started by scripts/start_stage23.cmd (detached, so it survives closing the Claude app).

Plan: E3 (top-25, qwen2.5:7b) seeds 42, 43, 44; then the stage-2 comparison (E2 from stage 1 against E3,
scripts/compare_stage23.py, which imports the frozen measures) writes stage2-winner.txt; then stage 3 on
the winner: local_llama8b and local_qwen3_8b, seed 42 (both), 43 (both), 44 (both).

Resumable: skips runs already done (same condition, model and seed, untagged, code 44def27).
Night batches: starts a report only if it is expected to end by the next 07:00 after the runner started,
and never between 05:00 and 07:00; the rest waits for the next night (start this again).
Waits (never skips) while free memory < 9 GB, on battery, or another run is active.
A run that ends with a record is kept as it is (failed sections, timeouts, memory over the limit included)
and never repeated. A run that ends without a record (crash, killed) is an infrastructure fault: it is
logged and started once more; if that also fails, the runner stops for a person to decide."""
import ctypes
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\HP\Desktop\ReportingTool_InnowegbeegLab")
TREE = ROOT / r".claude\worktrees\freeze-2-run"
CMP = Path(__file__).resolve().parent / "compare_stage23.py"
WS = ROOT / "workspace"
PY = ROOT / r".venv\Scripts\python.exe"
COMMIT = "44def27"
CASE = "euterpepark-oss"
BASE = "local_qwen7b"
PROGRESS = WS / "stage23-progress.md"
WINNER = WS / "stage2-winner.txt"
ENV = {**os.environ, "PYTHONPATH": "src", "PYTHONUTF8": "1"}
OLLAMA_MODELS = ("qwen2.5:7b", "qwen3:8b", "llama3.1:8b", "qwen2.5vl:7b")
STAGE2 = [("E3", BASE, s) for s in (42, 43, 44)]
EXPECTED = {BASE: 100.0, "local_llama8b": 110.0, "local_qwen3_8b": 120.0}   # minutes; raised by what is seen
LAST_START, MUST_END = dt.time(5, 0), dt.time(7, 0)
_now = dt.datetime.now()
CUTOFF = dt.datetime.combine(_now.date() + dt.timedelta(days=0 if _now.time() < MUST_END else 1), MUST_END)


class Mem(ctypes.Structure):
    _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
        (n, ctypes.c_ulonglong) for n in ("total", "avail", "tp", "ap", "tv", "av", "ave")]


class Power(ctypes.Structure):
    _fields_ = [("ac", ctypes.c_byte), ("flag", ctypes.c_byte), ("pct", ctypes.c_byte), ("sys", ctypes.c_byte),
                ("life", ctypes.c_ulong), ("full", ctypes.c_ulong)]


def free_gb():
    m = Mem(len=ctypes.sizeof(Mem))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.avail / 2**30


def on_mains():
    p = Power()
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p))
    return p.ac == 1


def git(*a):
    return subprocess.run(["git", "-C", str(TREE), *a], capture_output=True, text=True).stdout.strip()


def other_run():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "@(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
                          "Where-Object {$_.CommandLine -match 'experiments.cli run|app\\.jobs run'}).Count"],
                         capture_output=True, text=True).stdout.strip()
    return out not in ("", "0")


def model_of(r):
    m = r.get("model")
    return m.get("model_id") if isinstance(m, dict) else r.get("model_id")


def records(exp, model, seed):
    for p in sorted((WS / "runs").glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        if (r["experiment"]["id"] == exp and model_of(r) == model and not r.get("tag")
                and r["code_version"] == COMMIT):
            for res in r["results"]:
                if res["seed"] == seed and res["case_id"] == CASE:
                    yield r, res


def done(run):
    return any(True for _ in records(*run))


def stage3_plan(winner):
    return [(winner, m, s) for s in (42, 43, 44) for m in ("local_llama8b", "local_qwen3_8b")]


def say(line):
    print(dt.datetime.now().strftime("%m-%d %H:%M"), line, flush=True)


def note(line):
    if not PROGRESS.exists():
        PROGRESS.write_text(f"# Stage 2 and 3 runs (freeze-2, {COMMIT}, untagged, --cold --cpu-only)\n\n"
                            "| Finished | Run | Seed | Minutes | Failed sections | Peak model memory (GiB) | U % | Note |\n"
                            "|---|---|---|---|---|---|---|---|\n", encoding="utf-8")
    with open(PROGRESS, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def name(run):
    return f"{run[0]} {run[1]}"


def may_start(run):
    now = dt.datetime.now()
    if LAST_START <= now.time() < MUST_END:
        return False
    return now + dt.timedelta(minutes=EXPECTED[run[1]]) <= CUTOFF


def stop_cutoff(run):
    note(f"| {dt.datetime.now():%m-%d %H:%M} | {name(run)} | {run[2]} | - | - | - | - | not started: expected "
         f"{EXPECTED[run[1]]:.0f} min would end after {CUTOFF:%m-%d %H:%M} (or it is 05:00-07:00); left for the next night |")
    say(f"stopped before cutoff: next is {name(run)} seed {run[2]}")
    sys.exit(0)


def wait_ready(run):
    told = None
    while True:
        if not may_start(run):
            stop_cutoff(run)
        why = [w for w, bad in ((f"free memory {free_gb():.1f} GB < 9", free_gb() < 9), ("on battery", not on_mains()),
                                ("another run is active", other_run())) if bad]
        if not why:
            return
        key = tuple(w.split(" ")[0] for w in why)
        if key != told:
            say("WAITING: " + "; ".join(why))
            told = key
        time.sleep(60)


def run_once(run):
    exp, model, seed = run
    if git("rev-parse", "--short", "HEAD") != COMMIT or git("status", "--porcelain"):
        sys.exit("STOPPED: checkout is not the clean freeze commit")
    for m in OLLAMA_MODELS:
        subprocess.run(["ollama", "stop", m], capture_output=True)
    time.sleep(20)
    wait_ready(run)
    start = dt.datetime.now()
    say(f"start {name(run)} seed {seed}, free {free_gb():.1f} GB")
    battery = 0
    with open(WS / f"stage23-{exp}-{model}-s{seed}.log", "a", encoding="utf-8") as log:
        p = subprocess.Popen([str(PY), "-m", "experiments.cli", "run", exp, "--workspace", str(WS), "--case", CASE,
                              "--model", model, "--seed", str(seed), "--cold", "--cpu-only"],
                             cwd=TREE, env=ENV, stdout=log, stderr=log)
        while p.poll() is None:
            time.sleep(30)
            if not on_mains():
                battery += 1
                if battery == 1:
                    say(f"WARNING: on battery during {name(run)} seed {seed}")
    found = list(records(*run))
    if p.returncode or len(found) != 1 or not found[0][1].get("report_run_id"):
        mins = (dt.datetime.now() - start).total_seconds() / 60
        note(f"| {dt.datetime.now():%m-%d %H:%M} | {name(run)} | {seed} | {mins:.1f} | - | - | - | DID NOT FINISH "
             f"(exit {p.returncode}, records {len(found)}): infrastructure fault? |")
        say(f"DID NOT FINISH {name(run)} seed {seed}: exit {p.returncode}, records {len(found)}")
        return False
    r, res = found[0]
    t = res["totals"]
    wall = (t.get("wall_s") or 0) / 60
    EXPECTED[model] = max(EXPECTED[model], wall)
    n_failed = len(res.get("failed_sections") or [])
    peak = (t.get("model_peak_mb") or 0) / 1024
    u = t.get("unsupported_rate")
    extra = [f"on battery about {battery / 2:.0f} min"] if battery else []
    if t.get("within_memory_limit") is False:
        extra.append("over the memory limit (kept)")
    note(f"| {dt.datetime.now():%m-%d %H:%M} | {name(run)} | {seed} | {wall:.1f} | {n_failed} | {peak:.1f} | "
         f"{'-' if u is None else f'{100 * u:.1f}'} | {r['run_id']}{'; ' if extra else ''}{'; '.join(extra)} |")
    say(f"DONE {name(run)} seed {seed}: {wall:.1f} min, {n_failed} failed sections, peak {peak:.1f} GiB")
    return True


def run(run_):
    if done(run_):
        return
    if not run_once(run_):
        note(f"| {dt.datetime.now():%m-%d %H:%M} | {name(run_)} | {run_[2]} | - | - | - | - | started once more "
             "(infrastructure fault rule) |")
        if not run_once(run_):
            sys.exit(f"STOPPED: {name(run_)} seed {run_[2]} did not finish twice; a person decides")


def stage2_winner():
    if WINNER.exists():
        return WINNER.read_text(encoding="utf-8").strip()
    p = subprocess.run([str(PY), str(CMP), "stage2", "--workspace", str(WS), "--freeze-tree", str(TREE),
                        "--case", CASE, "--out", str(WS / "stage2-results.md"), "--winner-file", str(WINNER)],
                       cwd=TREE, env=ENV, capture_output=True, text=True)
    if p.returncode or not WINNER.exists():
        note(f"| {dt.datetime.now():%m-%d %H:%M} | stage 2 comparison | - | - | - | - | - | FAILED (exit {p.returncode}) |")
        sys.exit(f"STOPPED: stage 2 comparison exit {p.returncode}: {p.stderr.strip()[-300:]}")
    w = WINNER.read_text(encoding="utf-8").strip()
    note(f"| {dt.datetime.now():%m-%d %H:%M} | stage 2 comparison | - | - | - | - | - | winner {w} (stage2-results.md) |")
    say(f"stage 2 winner: {w}")
    return w


def main():
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)   # no sleep while this runs
    for p_ in (WS / "runs").glob("*.json"):                       # longest time seen so far, per model
        r_ = json.loads(p_.read_text(encoding="utf-8"))
        m = model_of(r_)
        if m in EXPECTED and not r_.get("tag") and r_["code_version"] == COMMIT and r_["experiment"]["id"] in ("E2", "E3"):
            EXPECTED[m] = max(EXPECTED[m], max((x["totals"].get("wall_s") or 0) / 60 for x in r_["results"]))
    if "--check" in sys.argv:
        w = WINNER.read_text(encoding="utf-8").strip() if WINNER.exists() else None
        s3 = stage3_plan(w) if w else []
        say(f"free {free_gb():.1f} GB, mains {on_mains()}, other run {other_run()}, HEAD {git('rev-parse', '--short', 'HEAD')}, "
            f"status '{git('status', '--porcelain')}', E2 stage-1 runs {sum(done(('E2', BASE, s)) for s in (42, 43, 44))}/3, "
            f"E3 done {sum(done(r) for r in STAGE2)}/3, winner {w}, stage-3 done {sum(done(r) for r in s3)}/{6 if w else '?'}, "
            f"expected min {EXPECTED}, cutoff {CUTOFF:%m-%d %H:%M}, may start {may_start(STAGE2[0])}, "
            f"comparison script {CMP.exists()}")
        return
    say(f"runner start, cutoff {CUTOFF:%m-%d %H:%M}")
    for r in STAGE2:
        run(r)
    winner = stage2_winner()
    for r in stage3_plan(winner):
        run(r)
    note(f"| {dt.datetime.now():%m-%d %H:%M} | all | - | - | - | - | - | stage 2 and 3 runs done |")
    say("ALL DONE")


if __name__ == "__main__":
    main()
