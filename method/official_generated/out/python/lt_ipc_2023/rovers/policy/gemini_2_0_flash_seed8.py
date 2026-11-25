### LLM time = 3.691007375717163

import random

from numplan.domain_specific_class import TaskHelper
from numplan.planning.state import State
from numplan.planning.task import Task
from numplan.policies.policy import Policy

Atoms = set[str]
Values = set[tuple[str, float]]


class P(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        # Prioritize actions that directly achieve goal conditions
        for action in actions:
            if self.directly_achieves_goal(action, unachieved_goals):
                return action

        # If no actions directly achieve goals, try to set up for future goal achievement
        for action in actions:
            if "sample_soil" in action or "sample_rock" in action:
                return action
            if "calibrate" in action:
                return action
            if "take_image" in action:
                return action
            if "drop" in action:
                return action

        # If still no clear choice, navigate to a new waypoint
        for action in actions:
            if "navigate" in action:
                return action

        # If all else fails, return a random action to keep the search going
        return random.choice(actions)

    def directly_achieves_goal(self, action: str, unachieved_goals: Atoms) -> bool:
        if "communicate_soil_data" in action:
            parts = action.split()
            waypoint = parts[3]
            goal = f"communicated_soil_data {waypoint}"
            if goal in unachieved_goals:
                return True
        elif "communicate_rock_data" in action:
            parts = action.split()
            waypoint = parts[3]
            goal = f"communicated_rock_data {waypoint}"
            if goal in unachieved_goals:
                return True
        elif "communicate_image_data" in action:
            parts = action.split()
            objective = parts[3]
            mode = parts[4]
            goal = f"communicated_image_data {objective} {mode}"
            if goal in unachieved_goals:
                return True
        return False
