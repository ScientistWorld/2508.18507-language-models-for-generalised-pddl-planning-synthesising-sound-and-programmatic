from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import sys
import time

sys.path.append(str(Path(__file__).resolve().parents[1]))

from data.pddl import apply_action, load_task


def solve(task, max_steps: int, seed: int):
    rng = random.Random(seed)
    state = task.init
    plan = []
    start = time.monotonic()
    for _ in range(max_steps):
        if task.is_goal(state):
            break
        applicable = task.applicable_actions(state)
        if not applicable:
            break
        action = rng.choice(applicable)
        plan.append(action.signature)
        state = apply_action(action, state)
    solved = task.is_goal(state)
    return {"solved": solved, "plan": plan if solved else [], "plan_length": len(plan) if solved else 0, "elapsed_sec": time.monotonic() - start}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", default="data/ferry/domain.pddl")
    parser.add_argument("--test-dir", default="data/ferry/test")
    parser.add_argument("--output", default="outputs/random_ferry.json")
    parser.add_argument("--experiment", default="ferry_generalized_planning")
    parser.add_argument("--max-steps", type=int, default=80)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    results = {}
    for i, problem_path in enumerate(sorted(Path(args.test_dir).glob("*.pddl"))):
        results[problem_path.stem] = solve(load_task(args.domain, problem_path), args.max_steps, args.seed + i)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps({"method": "random_applicable", "experiment": args.experiment, "domain": args.domain, "test_dir": args.test_dir, "results": results}, indent=2))


if __name__ == "__main__":
    main()
