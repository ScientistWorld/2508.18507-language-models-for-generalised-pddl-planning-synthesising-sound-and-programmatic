### LLM time = 2.4254496097564697

import random

from numplan.domain_specific_class import TaskHelper
from numplan.planning.state import State
from numplan.planning.task import Task
from numplan.policies.policy import Policy

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value


class P(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)

        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        # Prioritize actions that directly achieve goal atoms.
        for action in actions:
            if "board" in action:
                return action
            if "debark" in action:
                _, car, loc = action.split()
                goal_atom = f"at {car} {loc}"
                if goal_atom in unachieved_goals:
                    return action
            if "sail" in action:
                return action

        return random.choice(actions)
