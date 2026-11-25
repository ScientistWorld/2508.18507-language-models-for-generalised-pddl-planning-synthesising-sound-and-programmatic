### LLM time = 2.512773036956787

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

        for action in actions:
            if "communicate_image_data" in action:
                return action

        for action in actions:
            if "communicate_soil_data" in action:
                return action

        for action in actions:
            if "communicate_rock_data" in action:
                return action

        for action in actions:
            if "take_image" in action:
                return action

        for action in actions:
            if "calibrate" in action:
                return action

        for action in actions:
            if "sample_soil" in action:
                return action

        for action in actions:
            if "sample_rock" in action:
                return action

        for action in actions:
            if "navigate" in action:
                return action

        return random.choice(actions)
