"""LMPLAN program instantiation (Section 3.2 of the paper) over the gym's PDDL engine.

Runs the authors' released LM-generated Python programs (policy class ``P`` with
``select(state, actions)``, value-function class ``H`` with ``evaluate(state)``)
in the paper's three sound planning procedures:

* ``policy``        (3.2.a) rollout of the LM policy; an action outside A(s) or a
                    crash of the program is replaced by a uniformly random
                    applicable action. Rollout stops at a goal, a dead end, or
                    when the budget is spent.
* ``value``         (3.2.b) GBFS guided by the LM value function; infinite or
                    failing evaluations are mapped to a large constant.
* ``policy_value``  (3.2.c, Algorithm 1) GBFS with two queues popped round-robin:
                    q_H holds every generated successor, q_P holds the
                    successor proposed by the policy at each expanded state.

The compute budget is a deterministic count of *state evaluations*: every call
of the policy program and every call of the value function (or of the
goal-count heuristic) costs one unit. Results therefore never depend on machine
load, and a search truncated at budget N returns exactly what a run with budget
N returns. There is no wall-clock limit anywhere in this file.
"""
from __future__ import annotations

import heapq
import importlib.util
import math
import random
import sys
import types
import zlib
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from data.pddl import GroundAction, State, Task, apply_action  # noqa: E402

BIG = 1e9


# ----------------------------------------------------------------------------
# numplan API stubs used by the released programs
# ----------------------------------------------------------------------------

class CompatTask:
    def __init__(self, task: Task):
        self.task = task
        self.static_strings = frozenset(" ".join(a) for a in task.static_atoms)
        self.init_atoms = {" ".join(a) for a in task.init} | self.static_strings
        self.init_values: set = set()
        self.goal_atoms = {" ".join(a) for a in task.goals}


class CompatState:
    """State view handed to released programs: like numplan's TaskHelper.get_atoms,
    ``atoms`` holds fluent *and* static atoms as "pred arg1 ... argn" strings."""

    __slots__ = ("atoms", "values")

    def __init__(self, state: State, ctask: CompatTask):
        atoms = set(ctask.static_strings)
        atoms.update(" ".join(a) for a in state)
        self.atoms = atoms
        self.values: set = set()


def install_numplan_stubs() -> None:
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
            self._init_atoms = set(task.init_atoms)
            self._init_values = set(task.init_values)
            self._goal_atoms = set(task.goal_atoms)

        def get_atoms(self, atoms):
            return set(atoms)

        def get_values(self, values):
            return set(values)

        def get_unachieved_goals(self, state):
            atoms = state.atoms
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


_CLASS_CACHE: dict[tuple[str, str], type] = {}


def load_generated_class(path: Path, class_name: str):
    install_numplan_stubs()
    key = (str(path), class_name)
    if key in _CLASS_CACHE:
        return _CLASS_CACHE[key]
    if not path.exists():
        raise FileNotFoundError(f"Missing generated program: {path}")
    module_name = f"lmprog_{path.parent.parent.name}_{path.parent.name}_{path.stem}".replace("-", "_")
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not import generated program {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    cls = getattr(module, class_name)
    _CLASS_CACHE[key] = cls
    return cls


def action_text(action: GroundAction) -> str:
    return " ".join((action.name, *action.args))


class Budget:
    """Counts state evaluations; ``spend`` raises Exhausted once the budget is used up."""

    class Exhausted(Exception):
        pass

    def __init__(self, limit: int):
        self.limit = limit
        self.used = 0

    def spend(self) -> None:
        if self.used >= self.limit:
            raise Budget.Exhausted()
        self.used += 1


class Policy:
    """Sound wrapper around an LM policy program (Section 3.2.a)."""

    def __init__(self, task: Task, ctask: CompatTask, path: Path, seed: int, budget: Budget):
        self.ctask = ctask
        self.budget = budget
        self.rng = random.Random(seed)
        self.calls = 0
        self.fallbacks = 0
        try:
            self.program = load_generated_class(path, "P")(ctask)
        except Exception:
            self.program = None

    def __call__(self, state: State, applicable: list[GroundAction]) -> GroundAction | None:
        if not applicable:
            return None
        self.budget.spend()
        self.calls += 1
        by_text = {action_text(a): a for a in applicable}
        selected = None
        if self.program is not None:
            try:
                selected = self.program.select(CompatState(state, self.ctask), list(by_text))
            except Exception:
                selected = None
        if isinstance(selected, str):
            key = " ".join(selected.replace("(", " ").replace(")", " ").split())
            if key in by_text:
                return by_text[key]
        self.fallbacks += 1
        return self.rng.choice(applicable)


class ValueFunction:
    """Safe wrapper around an LM value-function program (Section 3.2.b)."""

    def __init__(self, task: Task, ctask: CompatTask, path: Path, budget: Budget):
        self.ctask = ctask
        self.budget = budget
        self.calls = 0
        try:
            self.program = load_generated_class(path, "H")(ctask)
        except Exception:
            self.program = None

    def __call__(self, state: State) -> float:
        self.budget.spend()
        self.calls += 1
        if self.program is None:
            return BIG
        try:
            value = float(self.program.evaluate(CompatState(state, self.ctask)))
        except Exception:
            return BIG
        if math.isnan(value) or math.isinf(value):
            return BIG
        return value


class GoalCount:
    """Domain-independent goal-count heuristic (baseline)."""

    def __init__(self, task: Task, budget: Budget):
        self.task = task
        self.budget = budget
        self.calls = 0

    def __call__(self, state: State) -> float:
        self.budget.spend()
        self.calls += 1
        return float(sum(1 for g in self.task.goals if g[0] in self.task.fluent_predicates and g not in state))


# ----------------------------------------------------------------------------
# Planning procedures
# ----------------------------------------------------------------------------

def _extract(parents: dict, state: State) -> list[str]:
    plan: list[str] = []
    while state in parents:
        state, sig = parents[state]
        plan.append(sig)
    plan.reverse()
    return plan


def rollout(task: Task, policy: Policy) -> list[str] | None:
    state = task.init
    plan: list[str] = []
    if task.is_goal(state):
        return plan
    try:
        while True:
            applicable = task.applicable_actions(state)
            action = policy(state, applicable)
            if action is None:  # dead end
                return None
            state = apply_action(action, state)
            plan.append(action.signature)
            if task.is_goal(state):
                return plan
    except Budget.Exhausted:
        return None


def gbfs(task: Task, h, policy: Policy | None = None) -> list[str] | None:
    """GBFS (policy=None) or Algorithm 1 of the paper (policy given).

    ``h`` is one value function or a list of them; with several, each gets its
    own queue and the queues (plus the policy queue) are popped round-robin, the
    multi-queue extension of Algorithm 1 cited in the paper ([RH10]).
    """
    hs = list(h) if isinstance(h, (list, tuple)) else [h]
    init = task.init
    if task.is_goal(init):
        return []
    counter = 0
    parents: dict[State, tuple[State, str]] = {}
    visited = {init}
    closed: set[State] = set()
    queues: list[list] = [[] for _ in hs]  # one q_H per value function
    q_p: list = []
    if policy is not None:
        queues.append(q_p)
    turn = 0
    try:
        for qi, hf in enumerate(hs):
            queues[qi].append((hf(init), 0, init))
        while any(queues):
            # round-robin over the queues, skipping empty ones (Algorithm 1, lines 4-6)
            for _ in range(len(queues)):
                q = queues[turn % len(queues)]
                turn += 1
                if q:
                    break
            _, _, state = heapq.heappop(q)
            if state in closed:
                continue
            closed.add(state)
            applicable = task.applicable_actions(state)
            h_of: dict[State, list[float]] = {}
            if policy is not None:
                action = policy(state, applicable)
                if action is not None:
                    succ = apply_action(action, state)
                    if succ not in visited:
                        parents[succ] = (state, action.signature)
                        if task.is_goal(succ):
                            return _extract(parents, succ)
                    if succ not in closed:
                        values = [hf(succ) for hf in hs]
                        h_of[succ] = values
                        counter += 1
                        heapq.heappush(q_p, (values[0], counter, succ))
            for action in applicable:
                succ = apply_action(action, state)
                if succ in visited:
                    continue
                if succ not in parents:
                    parents[succ] = (state, action.signature)
                if task.is_goal(succ):
                    return _extract(parents, succ)
                visited.add(succ)
                values = h_of[succ] if succ in h_of else [hf(succ) for hf in hs]
                counter += 1
                for qi, value in enumerate(values):
                    heapq.heappush(queues[qi], (value, counter, succ))
    except Budget.Exhausted:
        return None
    return None


def lazy_gbfs(task: Task, h, policy: Policy | None = None) -> list[str] | None:
    """Variant (not the paper's procedure): GBFS with *deferred evaluation*.

    A state is evaluated by the value function only when it is popped; its
    successors enter the queue with the parent's value. With a policy, the
    policy's successor additionally enters a preferred queue that is popped
    round-robin with the main one (the preferred-operator scheme of LAMA).
    One expansion costs one value-function call (plus one policy call), so the
    same evaluation budget buys many more expansions than eager GBFS.
    """
    init = task.init
    if task.is_goal(init):
        return []
    counter = 0
    parents: dict[State, tuple[State, str]] = {}
    seen = {init}
    closed: set[State] = set()
    q_h: list = [(0.0, 0, init)]
    q_p: list = []
    queues = [q_h, q_p] if policy is not None else [q_h]
    turn = 0
    try:
        while any(queues):
            for _ in range(len(queues)):
                q = queues[turn % len(queues)]
                turn += 1
                if q:
                    break
            _, _, state = heapq.heappop(q)
            if state in closed:
                continue
            closed.add(state)
            value = h(state)
            applicable = task.applicable_actions(state)
            preferred = policy(state, applicable) if policy is not None else None
            for action in applicable:
                succ = apply_action(action, state)
                if succ in closed:
                    continue
                if succ not in parents and succ != init:
                    parents[succ] = (state, action.signature)
                if task.is_goal(succ):
                    return _extract(parents, succ)
                if preferred is not None and action == preferred:
                    counter += 1
                    heapq.heappush(q_p, (value, counter, succ))
                if succ in seen:
                    continue
                seen.add(succ)
                counter += 1
                heapq.heappush(q_h, (value, counter, succ))
    except Budget.Exhausted:
        return None
    return None


def problem_seed(seed: int, name: str) -> int:
    return (seed * 1_000_003 + zlib.crc32(name.encode())) & 0x7FFFFFFF


def solve(task: Task, mode: str, budget: int, policy_path: Path | None, heuristic_path: Path | None,
          seed: int, problem_name: str) -> dict:
    """Run one planning procedure with a budget of ``budget`` state evaluations."""
    ctask = CompatTask(task)
    meter = Budget(budget)
    pol = Policy(task, ctask, policy_path, problem_seed(seed, problem_name), meter) \
        if mode in {"policy", "policy_value", "policy_value_lazy"} else None
    if mode == "goal_count":
        h = GoalCount(task, meter)
    elif mode in {"value", "policy_value", "policy_value_lazy"}:
        paths = heuristic_path if isinstance(heuristic_path, (list, tuple)) else [heuristic_path]
        hs = [ValueFunction(task, ctask, Path(p), meter) for p in paths]
        h = hs if len(hs) > 1 else hs[0]
    else:
        h = None
    if mode == "policy":
        plan = rollout(task, pol)
    elif mode in {"value", "goal_count"}:
        plan = gbfs(task, h)
    elif mode == "policy_value":
        plan = gbfs(task, h, pol)
    elif mode == "policy_value_lazy":
        plan = lazy_gbfs(task, h, pol)
    else:
        raise ValueError(f"unknown mode {mode}")
    return {
        "plan": plan if plan is not None else [],
        "evaluations": meter.used,
        "policy_calls": pol.calls if pol else 0,
        "policy_fallbacks": pol.fallbacks if pol else 0,
        "heuristic_calls": (sum(x.calls for x in h) if isinstance(h, list) else h.calls) if h else 0,
    }
