from __future__ import annotations

import argparse
import heapq
import json
from pathlib import Path
import sys
import time

sys.path.append(str(Path(__file__).resolve().parents[1]))

from data.pddl import State, Task, apply_action, load_task


def goal_count(task: Task, state: State) -> int:
    return sum(1 for goal in task.goals if goal not in state)


def extract_plan(parents: dict[State, tuple[State, str]], state: State) -> list[str]:
    plan: list[str] = []
    while state in parents:
        state, action = parents[state]
        plan.append(action)
    return list(reversed(plan))


def solve(task: Task, max_expansions: int, timeout: float) -> dict:
    start = time.monotonic()
    deadline = start + timeout
    counter = 0
    queue: list[tuple[int, int, State]] = [(goal_count(task, task.init), counter, task.init)]
    parents: dict[State, tuple[State, str]] = {}
    visited = {task.init}
    expansions = 0

    while queue and expansions < max_expansions and time.monotonic() < deadline:
        _, _, state = heapq.heappop(queue)
        expansions += 1
        if task.is_goal(state):
            plan = extract_plan(parents, state)
            return {
                "solved": True,
                "plan": plan,
                "plan_length": len(plan),
                "elapsed_sec": time.monotonic() - start,
                "expansions": expansions,
            }
        for action in task.applicable_actions(state):
            next_state = apply_action(action, state)
            if next_state in visited:
                continue
            parents[next_state] = (state, action.signature)
            if task.is_goal(next_state):
                plan = extract_plan(parents, next_state)
                return {
                    "solved": True,
                    "plan": plan,
                    "plan_length": len(plan),
                    "elapsed_sec": time.monotonic() - start,
                    "expansions": expansions,
                }
            visited.add(next_state)
            counter += 1
            heapq.heappush(queue, (goal_count(task, next_state), counter, next_state))

    return {
        "solved": False,
        "plan": [],
        "plan_length": 0,
        "elapsed_sec": time.monotonic() - start,
        "expansions": expansions,
        "timed_out": time.monotonic() >= deadline,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", default="data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry/domain.pddl")
    parser.add_argument("--test-dir", default="data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry/testing")
    parser.add_argument("--output", default="outputs/goal_count_gbfs_ferry_subset.json")
    parser.add_argument("--experiment", default="official_ferry_ipc_subset")
    parser.add_argument("--problem-glob", default="*.pddl")
    parser.add_argument("--limit", type=int, default=90)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--bound", type=int, default=20000)
    args = parser.parse_args()

    domain = Path(args.domain)
    problems = sorted(Path(args.test_dir).glob(args.problem_glob))[: args.limit]
    if not domain.exists() or not problems:
        raise FileNotFoundError("Official Ferry benchmark files are missing; run scripts/download.sh first")

    results = {
        problem.stem: solve(load_task(domain, problem), args.bound, args.timeout)
        for problem in problems
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            {
                "method": "goal_count_gbfs",
                "experiment": args.experiment,
                "domain": str(domain),
                "test_dir": args.test_dir,
                "results": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
