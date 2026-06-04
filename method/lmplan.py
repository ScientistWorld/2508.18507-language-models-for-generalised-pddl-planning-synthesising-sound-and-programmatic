from __future__ import annotations

import argparse
from collections import deque
import heapq
import json
import math
from pathlib import Path
import random
import sys
import time

sys.path.append(str(Path(__file__).resolve().parents[1]))

from data.pddl import Task, apply_action, load_task
from method.generated_ferry import BadFerryPolicy, FerryPolicy, FerryValue


METHOD_NAMES = {
    "policy": "pilm",
    "value": "vlm",
    "policy_value": "pilm_plus_vlm",
    "portfolio": "pilm_select_vlm",
}


def safe_policy_action(policy, state, applicable, rng: random.Random):
    try:
        action = policy(state, applicable)
    except Exception:
        action = None
    if action in applicable:
        return action
    return rng.choice(applicable) if applicable else None


def rollout(task: Task, policy, max_steps: int) -> list[str] | None:
    rng = random.Random(0)
    state = task.init
    plan: list[str] = []
    for _ in range(max_steps):
        if task.is_goal(state):
            return plan
        applicable = task.applicable_actions(state)
        action = safe_policy_action(policy, state, applicable, rng)
        if action is None:
            return None
        plan.append(action.signature)
        state = apply_action(action, state)
    return plan if task.is_goal(state) else None


def gbfs(task: Task, value, policy=None, max_expansions: int = 10000) -> list[str] | None:
    rng = random.Random(0)
    counter = 0
    visited = {task.init}
    parents: dict[object, tuple[object, str]] = {}
    heap: list[tuple[float, int, object]] = [(0.0, counter, task.init)]
    preferred: deque[object] = deque()
    pop_heuristic = True

    def score(state):
        try:
            value_out = value(state)
            if math.isinf(value_out):
                return 1e9
            return float(value_out)
        except Exception:
            return 1e9

    def push_state(next_state, parent_state, action_sig, prefer=False):
        nonlocal counter
        if next_state in visited:
            return
        visited.add(next_state)
        parents[next_state] = (parent_state, action_sig)
        if prefer:
            preferred.append(next_state)
        counter += 1
        heapq.heappush(heap, (score(next_state), counter, next_state))

    expansions = 0
    while (heap or preferred) and expansions < max_expansions:
        if preferred and not pop_heuristic:
            state = preferred.popleft()
        elif heap:
            _, _, state = heapq.heappop(heap)
        else:
            state = preferred.popleft()
        pop_heuristic = not pop_heuristic
        expansions += 1
        if task.is_goal(state):
            return extract_plan(parents, state)
        applicable = task.applicable_actions(state)
        if policy is not None:
            preferred_action = safe_policy_action(policy, state, applicable, rng)
            if preferred_action is not None:
                next_state = apply_action(preferred_action, state)
                if task.is_goal(next_state):
                    parents[next_state] = (state, preferred_action.signature)
                    return extract_plan(parents, next_state)
                push_state(next_state, state, preferred_action.signature, prefer=True)
        for action in applicable:
            next_state = apply_action(action, state)
            if task.is_goal(next_state):
                parents[next_state] = (state, action.signature)
                return extract_plan(parents, next_state)
            push_state(next_state, state, action.signature)
    return None


def extract_plan(parents, state) -> list[str]:
    plan: list[str] = []
    while state in parents:
        state, action = parents[state]
        plan.append(action)
    return list(reversed(plan))


def validation_score(task: Task, mode: str, policy_cls, value_cls, max_steps: int) -> float:
    start = time.monotonic()
    if mode == "policy":
        plan = rollout(task, policy_cls(task), max_steps)
    elif mode == "value":
        plan = gbfs(task, value_cls(task), max_expansions=max_steps)
    else:
        plan = gbfs(task, value_cls(task), policy_cls(task), max_expansions=max_steps)
    elapsed = time.monotonic() - start
    return (1.0 + math.log(elapsed + 1.0)) ** -1 if plan is not None else 0.0


def select_program(train_tasks: list[Task], mode: str):
    policy_candidates = [FerryPolicy, BadFerryPolicy]
    value_candidates = [FerryValue]
    selected_value = max(
        value_candidates,
        key=lambda cls: sum(validation_score(t, "value", FerryPolicy, cls, 2000) for t in train_tasks) / len(train_tasks),
    )
    selected_policy = max(
        policy_candidates,
        key=lambda cls: sum(validation_score(t, "policy", cls, selected_value, 2000) for t in train_tasks) / len(train_tasks),
    )
    if mode == "policy":
        return selected_policy, selected_value, "policy"
    if mode == "value":
        return selected_policy, selected_value, "value"
    if mode == "policy_value":
        return selected_policy, selected_value, "policy_value"

    policy_score = sum(validation_score(t, "policy", selected_policy, selected_value, 2000) for t in train_tasks) / len(train_tasks)
    combined_score = sum(
        validation_score(t, "policy_value", selected_policy, selected_value, 2000) for t in train_tasks
    ) / len(train_tasks)
    return selected_policy, selected_value, "policy" if policy_score >= combined_score else "policy_value"


def solve_problem(task: Task, mode: str, policy_cls, value_cls, max_steps: int) -> dict:
    start = time.monotonic()
    if mode == "policy":
        plan = rollout(task, policy_cls(task), max_steps=max_steps)
    elif mode == "value":
        plan = gbfs(task, value_cls(task), max_expansions=max_steps)
    elif mode == "policy_value":
        plan = gbfs(task, value_cls(task), policy_cls(task), max_expansions=max_steps)
    else:
        raise ValueError(f"Unknown mode {mode}")
    return {
        "solved": plan is not None,
        "plan": plan or [],
        "plan_length": len(plan or []),
        "elapsed_sec": time.monotonic() - start,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", default="data/ferry/domain.pddl")
    parser.add_argument("--train-dir", default="data/ferry/train")
    parser.add_argument("--test-dir", default="data/ferry/test")
    parser.add_argument("--mode", choices=["policy", "value", "policy_value", "portfolio"], default="policy_value")
    parser.add_argument("--output", default="outputs/lmplan_ferry.json")
    parser.add_argument("--experiment", default="ferry_generalized_planning")
    parser.add_argument("--max-steps", type=int, default=20000)
    args = parser.parse_args()

    train_tasks = [load_task(args.domain, p) for p in sorted(Path(args.train_dir).glob("*.pddl"))]
    test_paths = sorted(Path(args.test_dir).glob("*.pddl"))
    policy_cls, value_cls, runtime_mode = select_program(train_tasks, args.mode)
    results = {}
    for problem_path in test_paths:
        task = load_task(args.domain, problem_path)
        results[problem_path.stem] = solve_problem(task, runtime_mode, policy_cls, value_cls, args.max_steps)
    output = {
        "method": METHOD_NAMES[args.mode],
        "experiment": args.experiment,
        "domain": str(args.domain),
        "test_dir": str(args.test_dir),
        "selected_policy": policy_cls.__name__,
        "selected_value": value_cls.__name__,
        "runtime_mode": runtime_mode,
        "results": results,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
