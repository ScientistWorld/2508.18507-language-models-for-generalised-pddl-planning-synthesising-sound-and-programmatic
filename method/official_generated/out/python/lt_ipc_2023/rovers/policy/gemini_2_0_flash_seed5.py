### LLM time = 2.863680839538574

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

        # Prioritize actions that directly achieve goal predicates
        for action in actions:
            action_name = action.split()[0]
            if action_name == 'communicate_image_data' or action_name == 'communicate_rock_data' or action_name == 'communicate_soil_data':
                return action

        # Prioritize sampling actions if applicable
        for action in actions:
            action_name = action.split()[0]
            if action_name == 'sample_soil' or action_name == 'sample_rock':
                return action

        # Prioritize calibrate actions if applicable
        for action in actions:
            action_name = action.split()[0]
            if action_name == 'calibrate':
                return action

        # If no goal-achieving actions are found, prioritize navigation actions
        for action in actions:
            action_name = action.split()[0]
            if action_name == 'navigate':
                return action

        # If all else fails, return a random action
        return random.choice(actions)
