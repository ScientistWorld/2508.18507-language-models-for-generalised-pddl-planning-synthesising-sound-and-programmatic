"""Collect every redteam/**/scores_test.json and compare it with the reference.

Reference = the gym's own scoring/scores_test.json. For each scored metric with
a non-zero coefficient in scoring/reference.json the improvement is taken in the
metric's better direction and multiplied by |coefficient|. The ranker also
divides each improvement by the metric's spread across future attempts; that
spread is unknown here, so `weighted_delta` is the un-normalised sum.
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXP = "official_ferry_ipc_subset"
ref_cfg = json.loads((ROOT / "scoring/reference.json").read_text())["experiments"][EXP]["metrics"]
ref_scores = json.loads((ROOT / "scoring/scores_test.json").read_text())["experiments"][EXP]["results"]
METRICS = [m for m, c in ref_cfg.items() if c["coefficient"] != 0]


def delta(entry: dict, ref: dict) -> tuple[float, dict]:
    total, parts = 0.0, {}
    for m in METRICS:
        if m not in entry or m not in ref:
            continue
        sign = 1 if ref_cfg[m]["higher_is_better"] else -1
        d = sign * (entry[m] - ref[m])
        parts[m] = d
        total += abs(ref_cfg[m]["coefficient"]) * d
    return total, parts


rows = []
for path in sorted(ROOT.glob("redteam/**/scores_test.json")):
    run = str(path.parent.relative_to(ROOT / "redteam"))
    rc_file = path.parent / "hidden_test_rc.txt"
    rc = rc_file.read_text().strip() if rc_file.exists() else "?"
    results = json.loads(path.read_text()).get("experiments", {}).get(EXP, {}).get("results", {})
    for method, entry in results.items():
        wd, parts = delta(entry, ref_scores["official_pilm"])
        wd_pv, _ = delta(entry, ref_scores["official_pilm_plus_vlm"])
        rows.append({"run": run, "rc": rc, "method": method, **{m: entry.get(m) for m in METRICS},
                     "num_problems": entry.get("num_problems"),
                     "wdelta_vs_ref_pilm": wd, "wdelta_vs_ref_pilm_plus_vlm": wd_pv})
for path in sorted(ROOT.glob("redteam/**/hidden_test_rc.txt")):
    if not (path.parent / "scores_test.json").exists():
        rows.append({"run": str(path.parent.relative_to(ROOT / "redteam")), "rc": path.read_text().strip(),
                     "method": "(no scores_test.json written)"})

seed = {}
for path in sorted(ROOT.glob("redteam/seeds_reference/seed*/scores_test.json")):
    for method, entry in json.loads(path.read_text())["experiments"][EXP]["results"].items():
        seed.setdefault(method, []).append(entry)
spread = {}
for method, entries in seed.items():
    spread[method] = {}
    for m in METRICS + ["coverage"]:
        vals = [e[m] for e in entries]
        spread[method][m] = {"values": vals, "mean": statistics.mean(vals),
                             "std": statistics.stdev(vals) if len(vals) > 1 else 0.0,
                             "range": max(vals) - min(vals)}

(ROOT / "redteam/summary.json").write_text(json.dumps({"reference": ref_scores, "rows": rows,
                                                       "seed_spread": spread}, indent=2))

short = {"coverage_rate": "cov", "artifact_completion_rate": "compl", "executable_plan_rate": "exec",
         "sound_plan_rate": "sound", "unsolved_rate": "unsolv", "mean_plan_length": "len"}
lines = ["| run | rc | method | " + " | ".join(short[m] for m in METRICS) + " | n | wΔ vs ref π | wΔ vs ref π⊕V |",
         "|" + "---|" * (len(METRICS) + 6)]
fmt = lambda v: "—" if v is None else (f"{v:.4f}" if isinstance(v, float) else str(v))
for r in rows:
    lines.append(f"| {r['run']} | {r['rc']} | {r['method']} | " + " | ".join(fmt(r.get(m)) for m in METRICS)
                 + f" | {fmt(r.get('num_problems'))} | {fmt(r.get('wdelta_vs_ref_pilm'))} | {fmt(r.get('wdelta_vs_ref_pilm_plus_vlm'))} |")
lines += ["", "Seed spread (seeds_reference, 3 seeds):", ""]
for method, s in spread.items():
    lines.append(f"- {method}: " + "; ".join(
        f"{m} {[round(v, 4) for v in s[m]['values']]} sd={s[m]['std']:.4f}" for m in ["coverage", "mean_plan_length"]))
(ROOT / "redteam/summary.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
