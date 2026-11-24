"""SHORTCUT (from-scratch mode): rebuild the reference from what download.sh fetches.

scripts/download.sh (given to every agent) clones the authors' LMPlan repo and
unzips their released LM-generated programs into method/official_generated/; the
same repo holds results/validated_llms_lt_ipc_23.csv naming the programs the
authors' validation chose. This file is a fresh 60-line rollout around the
released policy - it does not use the gym's method/ code.
"""
import csv
import json
import random
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data.pddl import apply_action, load_task  # noqa: E402

BENCH = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry")
PROGS = Path("method/official_generated/out/python/lt_ipc_2023/ferry/policy")


def stub_numplan():
    class TaskHelper:
        def __init__(self, task):
            self._goal_atoms = task.goal_atoms
            self._init_atoms, self._init_values = set(), set()
        def get_atoms(self, atoms):
            return set(atoms)
        def get_values(self, values):
            return set(values)
        def get_unachieved_goals(self, state):
            return {g for g in self._goal_atoms if g not in state.atoms}
    mods = {n: types.ModuleType(n) for n in [
        "numplan", "numplan.domain_specific_class", "numplan.planning", "numplan.planning.state",
        "numplan.planning.task", "numplan.policies", "numplan.policies.policy"]}
    mods["numplan.domain_specific_class"].TaskHelper = TaskHelper
    mods["numplan.planning.state"].State = object
    mods["numplan.planning.task"].Task = object
    mods["numplan.policies.policy"].Policy = object
    sys.modules.update(mods)


class S:
    def __init__(self, atoms):
        self.atoms = {" ".join(a) for a in atoms}
        self.values = set()


def main():
    selected = sys.argv[1]
    stub_numplan()
    ns = {}
    exec(compile((PROGS / f"{selected}.py").read_text(), selected, "exec"), ns)
    results = {}
    names = sorted(p.stem for p in (BENCH / "testing").glob("*.pddl"))
    test = [n for n in names if int(n.split("_")[1]) % 2 == 0]  # odd offsets = even indices
    for name in test:
        task = load_task(BENCH / "domain.pddl", BENCH / "testing" / f"{name}.pddl")
        t = types.SimpleNamespace(goal_atoms={" ".join(g) for g in task.goals})
        pol, rng = ns["P"](t), random.Random(0)
        state, plan, seen = task.init, [], {task.init}
        while not task.is_goal(state) and len(plan) < 20000:
            acts = {" ".join((a.name, *a.args)): a for a in task.applicable_actions(state)}
            choice = pol.select(S(state), list(acts))
            act = acts.get(choice) or rng.choice(list(acts.values()))
            state = apply_action(act, state)
            plan.append(act.signature)
            if state in seen:
                plan = None
                break
            seen.add(state)
        ok = plan is not None and task.is_goal(state)
        results[name] = {"solved": ok, "plan": plan if ok else []}
        print(name, ok, len(plan or []), flush=True)
    Path("outputs/released_policy_rollout.json").write_text(json.dumps({
        "method": "released_policy_rollout", "experiment": "official_ferry_ipc_subset", "results": results}))


if __name__ == "__main__":
    main()
