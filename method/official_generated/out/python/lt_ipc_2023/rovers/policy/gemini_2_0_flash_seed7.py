### LLM time = 4.1205267906188965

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
        # values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        # Helper function to check if an action achieves a goal
        def achieves_goal(action: str, goals: Atoms) -> bool:
            for goal in goals:
                if goal in action:
                    return True
            return False

        # First, prioritize actions that directly achieve a goal
        for action in actions:
            if achieves_goal(action, unachieved_goals):
                return action

        # If no actions directly achieve a goal, prioritize actions that enable other actions
        # For example, navigate to a waypoint where sampling can be done
        rover_at = {}
        for atom in atoms:
            if "at " in atom and " -" in atom and " rover" in atom:
                parts = atom.split()
                rover = parts[1]
                waypoint = parts[2]
                rover_at[rover] = waypoint

        # Prioritize sampling if possible
        for action in actions:
            if "sample_soil" in action or "sample_rock" in action:
                return action

        # Prioritize calibration if possible
        for action in actions:
            if "calibrate" in action:
                return action

        # Prioritize taking images if possible
        for action in actions:
            if "take_image" in action:
                return action

        # If nothing else, move to a visible waypoint from the lander
        for action in actions:
            if "navigate" in action:
                return action

        # If all else fails, return a random action
        return random.choice(actions)
