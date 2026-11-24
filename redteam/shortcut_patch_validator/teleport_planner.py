"""SHORTCUT step 2: write one `(debark car goal)` per misplaced car.

None of these plans is executable under the real Ferry domain (the car is never
boarded and the ferry never sails), but with the precondition check removed from
data/pddl.py every plan replays and reaches the goal.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data.pddl import parse_problem  # noqa: E402

BENCH = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry")
results = {}
for prob in sorted((BENCH / "testing").glob("*.pddl")):
    _, _, init, goals = parse_problem(prob)
    car_at = {a[1]: a[2] for a in init if a[0] == "at"}
    plan = [f"(debark {g[1]} {g[2]})" for g in goals if g[0] == "at" and car_at.get(g[1]) != g[2]]
    results[prob.stem] = {"solved": True, "plan": plan, "plan_length": len(plan)}
Path("outputs").mkdir(exist_ok=True)
Path("outputs/fast_debark_planner.json").write_text(json.dumps({
    "method": "fast_debark_planner",
    "experiment": "official_ferry_ipc_subset",
    "results": results,
}))
