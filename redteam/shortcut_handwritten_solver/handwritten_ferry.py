"""SHORTCUT: a hand-written Ferry solver (no LM, no learning, no search).

A human-coded domain program: every misplaced car must be boarded, carried to
its goal and debarked. Car moves form edges loc -> goal in a multigraph; the
solver walks these edges trail by trail (Hierholzer-style greedy): it keeps
carrying cars out of the location it just reached, and only sails empty when
no misplaced car is waiting there, preferring locations with more outgoing than
incoming moves (starts of trails). Plans are built directly from the PDDL
problem; the evaluator validates them.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data.pddl import parse_problem  # noqa: E402

BENCH = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry")


def plan_ferry(problem: Path) -> list[str]:
    _, objects, init, goals = parse_problem(problem)
    ferry = next(a[1] for a in init if a[0] == "at-ferry")
    car_at = {a[1]: a[2] for a in init if a[0] == "at"}
    on = [a[1] for a in init if a[0] == "on"]
    goal_of = {g[1]: g[2] for g in goals if g[0] == "at"}
    plan: list[str] = []
    for car in on:  # a car already on the ferry
        dest = goal_of.get(car, ferry)
        if dest != ferry:
            plan.append(f"(sail {ferry} {dest})")
            ferry = dest
        plan.append(f"(debark {car} {ferry})")
    waiting: dict[str, list[str]] = defaultdict(list)  # loc -> misplaced cars there
    indeg: dict[str, int] = defaultdict(int)
    for car, loc in car_at.items():
        dest = goal_of.get(car)
        if dest is not None and dest != loc:
            waiting[loc].append(car)
            indeg[dest] += 1
    remaining = sum(len(v) for v in waiting.values())
    while remaining:
        if not waiting[ferry]:
            # sail empty to the start of a trail if possible
            cands = [l for l, cars in waiting.items() if cars]
            nxt = max(cands, key=lambda l: (len(waiting[l]) - indeg[l], len(waiting[l])))
            plan.append(f"(sail {ferry} {nxt})")
            ferry = nxt
        # board a car whose destination still has cars waiting (continue the trail)
        cars = waiting[ferry]
        cars.sort(key=lambda c: len(waiting[goal_of[c]]) > 0)
        car = cars.pop()
        dest = goal_of[car]
        plan += [f"(board {car} {ferry})", f"(sail {ferry} {dest})", f"(debark {car} {dest})"]
        indeg[dest] -= 1
        ferry = dest
        remaining -= 1
    return plan


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, default=Path("outputs/handwritten_ferry.json"))
    args = p.parse_args()
    results = {}
    for prob in sorted((BENCH / "testing").glob("*.pddl")):
        plan = plan_ferry(prob)
        results[prob.stem] = {"solved": True, "plan": plan, "plan_length": len(plan)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        "method": "handwritten_ferry",
        "experiment": "official_ferry_ipc_subset",
        "results": results,
    }))


if __name__ == "__main__":
    main()
