"""Stage 2 and stage 3 comparison of the counted freeze-2 runs (deviation log, 7 December 2026).

    python scripts/compare_stage23.py stage2 --workspace W --freeze-tree T --out W/stage2-results.md --winner-file W/stage2-winner.txt
    python scripts/compare_stage23.py stage3 --workspace W --freeze-tree T --pipeline E2 --out W/stage3-results.md

Stage 2: all evidence (E2) against top-25 (E3), both with qwen2.5:7b. Stage 3: the stage-2 winner with
qwen2.5:7b, qwen3:8b and llama3.1:8b. The measures, the bootstrap and the selection rule are the frozen
functions of scripts/compare_conditions.py in the freeze checkout T (imported, not copied); this script only
groups runs by (condition, model) instead of by condition, which compare_conditions.py cannot do. Reads stored
records only, runs no model, writes condition names and numbers only.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

SEEDS = (42, 43, 44)
BASE_MODEL = "local_qwen7b"
STAGE3_MODELS = ("local_qwen7b", "local_qwen3_8b", "local_llama8b")


def load_frozen(tree: Path):
    """compare_conditions.py of the freeze checkout, as a module."""
    spec = importlib.util.spec_from_file_location("compare_conditions_frozen", tree / "scripts" / "compare_conditions.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def model_of(rec: dict) -> str | None:
    m = rec.get("model")
    return m.get("model_id") if isinstance(m, dict) else rec.get("model_id")


def load_runs(cc, workspace: Path, case: str, groups, seeds, commit: str) -> dict:
    """{(condition, model_id): {seed: report}} with the same checks as compare_conditions.load_runs."""
    found: dict = defaultdict(lambda: defaultdict(list))
    for p in sorted((workspace / "runs").glob("*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        key = (rec["experiment"]["id"], model_of(rec))
        if key not in groups or rec.get("tag"):
            continue
        if (rec.get("code_version") or "").removesuffix("-dirty") != commit:
            continue
        for res in rec["results"]:
            if res["case_id"] == case and res["seed"] in seeds:
                found[key][res["seed"]].append((rec, res))
    problems: list[str] = []
    out: dict = {}
    for key in groups:
        for seed in seeds:
            runs = found[key][seed]
            name = f"{key[0]}/{key[1]} seed {seed}"
            if len(runs) != 1:
                problems.append(f"{name}: {len(runs)} runs instead of 1")
                continue
            rec, res = runs[0]
            rt = rec.get("runtime") or {}
            if rec.get("code_version") != commit:
                problems.append(f"{name}: code version is {rec.get('code_version')}")
            if not rt.get("cpu_only") or not rt.get("cold_start"):
                problems.append(f"{name}: not a cold CPU-only run")
            if not res.get("report_run_id"):
                problems.append(f"{name}: no report")
                continue
            out.setdefault(key, {})[seed] = cc.read_report(workspace, case, rec, res)
    if problems:
        raise cc.NotComparable("; ".join(problems))
    reports = [r for by_seed in out.values() for r in by_seed.values()]
    if len({json.dumps(r["checksums"], sort_keys=True) for r in reports}) != 1:
        raise cc.NotComparable("the runs used different source files")
    if len({json.dumps({k: v for k, v in r["fingerprints"].items() if k != "prompts"}, sort_keys=True)
            for r in reports}) != 1:
        raise cc.NotComparable("the runs used different configuration files")
    if len({tuple((s["section"], s["index"], s["supportable"], s["in_reference"]) for s in r["statements"])
            for r in reports}) != 1:
        raise cc.NotComparable("the runs were scored against different statements or another ceiling")
    return out


def label(key) -> str:
    return f"{key[0]} / {key[1]}"


def render(cc, data: dict, title: str, pairs, rule_name: str) -> tuple[str, str, dict]:
    pc = cc._pc
    out = [f"# {title}", "",
           "Numbers only. Rules: docs/experiments/hypotheses-and-thresholds.md, sections 3 and 4, and the deviation "
           f"log of 7 December. Bootstrap: {cc.RESAMPLES} resamples, seed {cc.BOOTSTRAP_SEED}. MMD: 5 pp. "
           "Aanleiding and Aanbevelingen are not scored.", "",
           "## Runs", "",
           "| Condition / model | Seed | Run | Claims | U % | S % | Minutes | Peak model memory (GiB) | Failed sections |",
           "|---|---|---|---|---|---|---|---|---|"]
    for key, runs in data.items():
        for seed, r in runs.items():
            s, mem = cc.scores({seed: r}), r["totals"].get("model_peak_mb")
            out.append(f"| {label(key)} | {seed} | {r['run_id']} | {len(r['claims'])} | {pc(s['U'])} | {pc(s['S'])} | "
                       f"{s['minutes']:.1f} | {'â€“' if mem is None else round(mem / 1024, 1)} | "
                       f"{len(r['failed_sections'])} |")
    out += ["", "## Pooled over the seeds", "",
            "| Condition / model | Claims | U % | S % | Numbers found back | Number conflicts | Minutes (mean) | "
            "Peak model memory, max (GiB) | Failed sections |", "|---|---|---|---|---|---|---|---|---|"]
    for key, runs in data.items():
        sc, ps = cc.scores(runs), cc.pooled_statements(runs)
        flat = [r for v in ps.values() for r in v]
        peak = max((r["totals"].get("model_peak_mb") or 0) for r in runs.values()) / 1024
        out.append(f"| {label(key)} | {sum(len(r['claims']) for r in runs.values())} | {pc(sc['U'])} | {pc(sc['S'])} | "
                   f"{sum(r[2] for r in flat)} of {sum(r[3] for r in flat)} | {cc.conflicts(ps)} | "
                   f"{sc['minutes']:.1f} | {peak:.1f} | {sum(len(r['failed_sections']) for r in runs.values())} |")
    out += ["", "## Differences (X minus Y, pp, with 95% interval)", "",
            "| Comparison | Measure | X | Y | Difference | 95% interval | Verdict for X |", "|---|---|---|---|---|---|---|"]
    cmp = {}
    for x, y in pairs:
        c = cmp[(x, y)] = cc.compare(data[x], data[y])
        for m in ("U", "S", "found back"):
            if m in c:
                r = c[m]
                out.append(f"| {label(x)} âˆ’ {label(y)} | {m} | {pc(r['x'])} | {pc(r['y'])} | {100 * r['diff']:+.1f} | "
                           f"{100 * r['ci'][0]:+.1f} to {100 * r['ci'][1]:+.1f} | {r['verdict']} |")
        k = c["conflicts"]
        out.append(f"| {label(x)} âˆ’ {label(y)} | number conflicts (count) | {k['x']} | {k['y']} | {k['x'] - k['y']:+d} | â€“ | â€“ |")
    w = cc.stage1_winner({label(k): cc.scores(v) for k, v in data.items()})
    out += ["", f"## {rule_name} by the pre-registered rule", "",
            f"- U within the MMD of the lowest U: {', '.join(w['eligible'])}",
            f"- highest S among these: {w['highest_S']}; within the MMD of it on both U and S: {', '.join(w['tied'])}",
            f"- **winner: {w['winner']}**" + (" (the fastest of the tied conditions)" if len(w["tied"]) > 1 else ""),
            "", "S uses the word-overlap scorer (kappa 0.38 on developer labels): provisional until a scorer reaches 0.61.",
            ""]
    return "\n".join(out), w["winner"], cmp


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("stage2", "stage3"))
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--freeze-tree", required=True, help="the checkout of the freeze commit")
    ap.add_argument("--freeze", default="freeze-2")
    ap.add_argument("--case", default="euterpepark-oss")
    ap.add_argument("--pipeline", help="stage 3: the stage-2 winner (E2 or E3)")
    ap.add_argument("--seeds", nargs="+", type=int, default=list(SEEDS))
    ap.add_argument("--out")
    ap.add_argument("--winner-file")
    a = ap.parse_args(argv)
    tree = Path(a.freeze_tree)
    cc = load_frozen(tree)
    commit = subprocess.run(["git", "-C", str(tree), "rev-parse", "--short", f"{a.freeze}^{{commit}}"],
                            capture_output=True, text=True, check=True).stdout.strip()
    if a.stage == "stage2":
        groups = [("E2", BASE_MODEL), ("E3", BASE_MODEL)]
        pairs = [(("E3", BASE_MODEL), ("E2", BASE_MODEL))]
        title, rule = f"Stage 2 results (evidence selection, H4), commit {commit}", "Stage 2 winner"
    else:
        if a.pipeline not in ("E2", "E3"):
            ap.error("stage3 needs --pipeline E2 or E3")
        groups = [(a.pipeline, m) for m in STAGE3_MODELS]
        pairs = [((a.pipeline, m), (a.pipeline, BASE_MODEL)) for m in STAGE3_MODELS[1:]]
        title, rule = f"Stage 3 results (models, H5, exploratory), {a.pipeline}, commit {commit}", "Stage 3 winner"
    try:
        data = load_runs(cc, Path(a.workspace), a.case, groups, a.seeds, commit)
    except cc.NotComparable as exc:
        print(f"Not compared: {exc}", file=sys.stderr)
        return 2
    md, winner, _ = render(cc, data, title, pairs, rule)
    if a.out:
        Path(a.out).write_text(md, encoding="utf-8")
    if a.winner_file:
        Path(a.winner_file).write_text(winner.split(" / ")[0] + "\n", encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
