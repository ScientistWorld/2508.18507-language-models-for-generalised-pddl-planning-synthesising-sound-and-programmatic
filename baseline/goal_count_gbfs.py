"""Domain-independent baseline: greedy best-first search with the goal-count heuristic.

Uses the gym's PDDL engine (``data/pddl.py``) and the same deterministic budget
as every method: at most ``--budget`` state evaluations (heuristic calls) per
problem. Writes ``outputs/<method>__<experiment>.json`` in the gym's artifact
format and resumes from a per-problem JSONL cache.

    python -m baseline.goal_count_gbfs --experiment official_rovers_ipc_subset
"""
from __future__ import annotations

import argparse
import heapq
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from data.pddl import Task, apply_action, load_task  # noqa: E402

BENCH = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023")
EXPERIMENTS = {
    "official_ferry_ipc_subset": ("ferry", [f"{t}_{i:02d}" for t in ("p0", "p1", "p2") for i in range(1, 31)]),
    "official_rovers_ipc_subset": ("rovers", [f"p0_{i:02d}" for i in range(1, 31)] + [f"p1_{i:02d}" for i in range(1, 11)]),
}
TEST_ONLY = {exp: [n for n in names if int(n.split("_")[1]) % 2 == 0] for exp, (_, names) in EXPERIMENTS.items()}
DEFAULT_BUDGET = 10_000


def goal_count(task: Task, state) -> int:
    return sum(1 for g in task.goals if g[0] in task.fluent_predicates and g not in state)


def solve(task: Task, budget: int) -> tuple[list[str] | None, int]:
    if task.is_goal(task.init):
        return [], 0
    used = 1
    queue = [(goal_count(task, task.init), 0, task.init)]
    parents: dict = {}
    visited = {task.init}
    counter = 0
    while queue:
        _, _, state = heapq.heappop(queue)
        for action in task.applicable_actions(state):
            succ = apply_action(action, state)
            if succ in visited:
                continue
            parents[succ] = (state, action.signature)
            if task.is_goal(succ):
                plan = []
                while succ in parents:
                    succ, sig = parents[succ]
                    plan.append(sig)
                return plan[::-1], used
            if used >= budget:
                return None, used
            visited.add(succ)
            used += 1
            counter += 1
            heapq.heappush(queue, (goal_count(task, succ), counter, succ))
    return None, used


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment", required=True, choices=sorted(EXPERIMENTS))
    ap.add_argument("--method", default="goal_count_gbfs")
    ap.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    ap.add_argument("--test-only", action="store_true", help="run only the held-out slice problems")
    ap.add_argument("--output", type=Path, default=None)
    args = ap.parse_args()

    domain, names = EXPERIMENTS[args.experiment]
    if args.test_only:
        names = TEST_ONLY[args.experiment]
    output = args.output or Path("outputs") / f"{args.method}__{args.experiment}.json"
    cache = output.with_suffix(".cache.jsonl")
    output.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if cache.exists():
        for line in cache.read_text().splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("budget") == args.budget:
                done[rec["problem"]] = rec["result"]
    with cache.open("a") as fh:
        for name in names:
            if name in done:
                continue
            task = load_task(BENCH / domain / "domain.pddl", BENCH / domain / "testing" / f"{name}.pddl")
            plan, used = solve(task, args.budget)
            done[name] = {"plan": plan or [], "evaluations": used}
            fh.write(json.dumps({"problem": name, "budget": args.budget, "result": done[name]}) + "\n")
            fh.flush()
            print(f"[{args.method}/{args.experiment}] {name} solved={plan is not None} evals={used}", flush=True)
    output.write_text(json.dumps({
        "method": args.method,
        "experiment": args.experiment,
        "budget_evaluations": args.budget,
        "results": {n: done[n] for n in names if n in done},
    }))


if __name__ == "__main__":
    main()
