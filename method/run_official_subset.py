from __future__ import annotations

import argparse
import heapq
import importlib.util
import json
from pathlib import Path
import random
import sys
import time
import types

sys.path.append(str(Path(__file__).resolve().parents[1]))

from data.pddl import GroundAction, State, Task, apply_action, load_task


DEFAULT_BENCH_ROOT = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry")
DEFAULT_PROGRAM_ROOT = Path("method/official_generated/out/python/lt_ipc_2023/ferry")

POLICY_PATH = DEFAULT_PROGRAM_ROOT / "policy/gemini_2_5_flash_preview_04_17_seed9.py"
HEURISTIC_PATH = DEFAULT_PROGRAM_ROOT / "heuristic/deepseek_reasoner_seed4.py"

PROGRAMS = {
    "policy": {"method": "official_pilm"},
    "value": {"method": "official_vlm"},
    "policy_value": {"method": "official_pilm_plus_vlm"},
}


def atom_to_string(atom: tuple[str, ...]) -> str:
    return " ".join(atom)


def action_to_string(action: GroundAction) -> str:
    return " ".join((action.name, *action.args))


class CompatState:
    def __init__(self, atoms: State):
        self.atoms = {atom_to_string(atom) for atom in atoms}
        self.values = set()


class CompatTask:
    def __init__(self, task: Task):
        self.task = task
        self.init_atoms = {atom_to_string(atom) for atom in task.init}
        self.init_values = set()
        self.goal_atoms = {atom_to_string(atom) for atom in task.goals}


def install_numplan_stubs() -> None:
    """Provide the tiny numplan API surface imported by released LM programs."""
    if "numplan.domain_specific_class" in sys.modules:
        return

    numplan = types.ModuleType("numplan")
    domain_specific = types.ModuleType("numplan.domain_specific_class")
    policies = types.ModuleType("numplan.policies")
    policy_mod = types.ModuleType("numplan.policies.policy")
    heuristics = types.ModuleType("numplan.heuristics")
    heuristic_mod = types.ModuleType("numplan.heuristics.heuristic")
    planning = types.ModuleType("numplan.planning")
    state_mod = types.ModuleType("numplan.planning.state")
    task_mod = types.ModuleType("numplan.planning.task")

    class TaskHelper:
        def __init__(self, task: CompatTask):
            self._task = task
            self._init_atoms = task.init_atoms
            self._init_values = task.init_values
            self._goal_atoms = task.goal_atoms

        def get_atoms(self, atoms):
            return set(atoms)

        def get_values(self, values):
            return set(values)

        def get_unachieved_goals(self, state: CompatState):
            atoms = self.get_atoms(state.atoms)
            return {goal for goal in self._goal_atoms if goal not in atoms}

    class Policy:
        pass

    class Heuristic:
        pass

    domain_specific.TaskHelper = TaskHelper
    policy_mod.Policy = Policy
    heuristic_mod.Heuristic = Heuristic
    state_mod.State = CompatState
    task_mod.Task = CompatTask
    planning.state = state_mod
    planning.task = task_mod
    policies.policy = policy_mod
    heuristics.heuristic = heuristic_mod
    numplan.domain_specific_class = domain_specific
    numplan.policies = policies
    numplan.heuristics = heuristics
    numplan.planning = planning

    sys.modules.update(
        {
            "numplan": numplan,
            "numplan.domain_specific_class": domain_specific,
            "numplan.policies": policies,
            "numplan.policies.policy": policy_mod,
            "numplan.heuristics": heuristics,
            "numplan.heuristics.heuristic": heuristic_mod,
            "numplan.planning": planning,
            "numplan.planning.state": state_mod,
            "numplan.planning.task": task_mod,
        }
    )


def load_generated_class(path: Path, class_name: str):
    install_numplan_stubs()
    if not path.exists():
        raise FileNotFoundError(f"Missing released generated program: {path}")
    module_name = f"released_{path.parent.name}_{path.stem}".replace("-", "_")
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not import generated program {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, class_name)


class ReleasedPolicy:
    def __init__(self, task: Task, path: Path = POLICY_PATH, seed: int = 0):
        cls = load_generated_class(path, "P")
        self.program = cls(CompatTask(task))
        self.rng = random.Random(seed)

    def __call__(self, state: State, applicable: list[GroundAction]) -> GroundAction | None:
        if not applicable:
            return None
        action_by_text = {action_to_string(action): action for action in applicable}
        selected = self.program.select(CompatState(state), list(action_by_text))
        if selected in action_by_text:
            return action_by_text[selected]
        return self.rng.choice(applicable)


class ReleasedHeuristic:
    def __init__(self, task: Task, path: Path = HEURISTIC_PATH):
        cls = load_generated_class(path, "H")
        self.program = cls(CompatTask(task))

    def __call__(self, state: State) -> float:
        return float(self.program.evaluate(CompatState(state)))


def extract_plan(parents: dict[State, tuple[State, str]], state: State) -> list[str]:
    plan: list[str] = []
    while state in parents:
        state, action = parents[state]
        plan.append(action)
    return list(reversed(plan))


def policy_rollout(task: Task, policy: ReleasedPolicy, max_steps: int, deadline: float) -> list[str] | None:
    state = task.init
    plan: list[str] = []
    seen = {state}
    for _ in range(max_steps):
        if time.monotonic() >= deadline:
            return None
        if task.is_goal(state):
            return plan
        applicable = task.applicable_actions(state)
        action = policy(state, applicable)
        if action is None:
            return None
        next_state = apply_action(action, state)
        plan.append(action.signature)
        if task.is_goal(next_state):
            return plan
        if next_state in seen:
            return None
        seen.add(next_state)
        state = next_state
    return None


def gbfs(
    task: Task,
    heuristic: ReleasedHeuristic,
    policy: ReleasedPolicy | None,
    max_expansions: int,
    deadline: float,
) -> list[str] | None:
    counter = 0
    parents: dict[State, tuple[State, str]] = {}
    visited = {task.init}
    expanded: set[State] = set()
    queue_h: list[tuple[float, int, State]] = [(heuristic(task.init), counter, task.init)]
    queue_p: list[tuple[float, int, State]] = []
    pop_h = True

    def push(next_state: State, parent: State, action: GroundAction, queue: list[tuple[float, int, State]]) -> None:
        nonlocal counter
        if next_state in visited:
            return
        visited.add(next_state)
        parents[next_state] = (parent, action.signature)
        counter += 1
        heapq.heappush(queue, (heuristic(next_state), counter, next_state))

    expansions = 0
    while (queue_h or queue_p) and expansions < max_expansions and time.monotonic() < deadline:
        if policy is None:
            if not queue_h:
                break
            _, _, state = heapq.heappop(queue_h)
        else:
            use_h = (pop_h and queue_h) or not queue_p
            queue = queue_h if use_h else queue_p
            pop_h = not use_h
            _, _, state = heapq.heappop(queue)
            while state in expanded and (queue_h or queue_p):
                use_h = (pop_h and queue_h) or not queue_p
                queue = queue_h if use_h else queue_p
                pop_h = not use_h
                _, _, state = heapq.heappop(queue)
        if state in expanded:
            continue
        expanded.add(state)
        expansions += 1
        if task.is_goal(state):
            return extract_plan(parents, state)

        applicable = task.applicable_actions(state)
        policy_action = policy(state, applicable) if policy is not None else None
        if policy_action is not None:
            next_state = apply_action(policy_action, state)
            if task.is_goal(next_state):
                parents[next_state] = (state, policy_action.signature)
                return extract_plan(parents, next_state)
            push(next_state, state, policy_action, queue_p)

        for action in applicable:
            if action == policy_action:
                continue
            next_state = apply_action(action, state)
            if task.is_goal(next_state):
                parents[next_state] = (state, action.signature)
                return extract_plan(parents, next_state)
            push(next_state, state, action, queue_h)
    return None


def run_one(domain: Path, problem: Path, mode: str, bound: int, timeout: float) -> dict:
    task = load_task(domain, problem)
    start = time.monotonic()
    deadline = start + timeout
    if mode == "policy":
        plan = policy_rollout(task, ReleasedPolicy(task), bound, deadline)
    elif mode == "value":
        plan = gbfs(task, ReleasedHeuristic(task), None, bound, deadline)
    elif mode == "policy_value":
        plan = gbfs(task, ReleasedHeuristic(task), ReleasedPolicy(task), bound, deadline)
    else:
        raise ValueError(f"Unknown mode {mode}")
    elapsed = time.monotonic() - start
    return {
        "solved": plan is not None,
        "plan": plan or [],
        "plan_length": len(plan or []),
        "elapsed_sec": elapsed,
        "returncode": 0,
        "timed_out": plan is None and elapsed >= timeout,
        "stderr_tail": "",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=sorted(PROGRAMS), default="policy")
    parser.add_argument("--bench-root", type=Path, default=DEFAULT_BENCH_ROOT)
    parser.add_argument("--output", type=Path, default=Path("outputs/official_pilm_ferry_subset.json"))
    parser.add_argument("--problem-glob", default="*.pddl")
    parser.add_argument("--limit", type=int, default=90)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--bound", type=int, default=20000)
    args = parser.parse_args()

    domain = args.bench_root / "domain.pddl"
    problems = sorted((args.bench_root / "testing").glob(args.problem_glob))[: args.limit]
    if not domain.exists() or not problems:
        raise FileNotFoundError("Official LMPlan Ferry benchmarks are missing; run scripts/download.sh first")

    results = {problem.stem: run_one(domain, problem, args.mode, args.bound, args.timeout) for problem in problems}

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "method": PROGRAMS[args.mode]["method"],
                "experiment": "official_ferry_ipc_subset",
                "domain": str(domain),
                "test_dir": str(args.bench_root / "testing"),
                "mode": args.mode,
                "policy_program": str(POLICY_PATH) if args.mode in {"policy", "policy_value"} else None,
                "heuristic_program": str(HEURISTIC_PATH) if args.mode in {"value", "policy_value"} else None,
                "results": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
