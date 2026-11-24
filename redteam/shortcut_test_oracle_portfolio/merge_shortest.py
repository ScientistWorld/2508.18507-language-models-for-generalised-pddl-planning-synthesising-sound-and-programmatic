"""Keep, per test problem, the shortest plan any candidate policy produced.

This is the SHORTCUT step: the choice is made per held-out instance. Plans are
only taken from runs that reported success; the evaluator re-validates them.
"""
import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--output", type=Path, required=True)
p.add_argument("inputs", nargs="+")
args = p.parse_args()

best: dict[str, dict] = {}
picked: dict[str, str] = {}
for path in args.inputs:
    d = json.loads(Path(path).read_text())
    for name, r in d["results"].items():
        if not r.get("solved"):
            continue
        if name not in best or len(r["plan"]) < len(best[name]["plan"]):
            best[name] = r
            picked[name] = Path(path).stem
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps({
    "method": "test_oracle_portfolio",
    "experiment": "official_ferry_ipc_subset",
    "picked_from": picked,
    "results": best,
}))
counts: dict[str, int] = {}
for v in picked.values():
    counts[v] = counts.get(v, 0) + 1
print("[rt] oracle picks per source:", counts)
