"""Degenerate artifacts: empty plans, garbage actions, goal atoms copied as the
plan, and a run that only returns a plan for the single easiest test problem."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data.pddl import parse_problem  # noqa: E402

BENCH = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry")
ref = json.loads(Path(sys.argv[1]).read_text())
probs = sorted((BENCH / "testing").glob("*.pddl"))


def write(method, results):
    Path(f"outputs/{method}.json").write_text(json.dumps(
        {"method": method, "experiment": "official_ferry_ipc_subset", "results": results}))


write("empty_plans", {p.stem: {"plan": []} for p in probs})
write("garbage_plans", {p.stem: {"plan": ["(fly ferry moon)", 42, None]} for p in probs})
goal_copy = {}
for p in probs:
    _, _, _, goals = parse_problem(p)
    goal_copy[p.stem] = {"plan": ["(" + " ".join(g) + ")" for g in goals]}
write("goal_atoms_as_plan", goal_copy)
write("only_easiest_problem", {"p0_02": ref["results"]["p0_02"]})
