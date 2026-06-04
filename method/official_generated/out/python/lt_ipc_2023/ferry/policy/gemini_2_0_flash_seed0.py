### LLM time = 4.283193588256836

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

        # Prioritize actions that directly achieve goal atoms
        for action in actions:
            action_parts = action.split()
            if action_parts[0] == "board":
                car = action_parts[1]
                loc = action_parts[2]
                if f"at {car} {loc}" in self._goal_atoms:
                    return action
            elif action_parts[0] == "debark":
                car = action_parts[1]
                loc = action_parts[2]
                if f"at {car} {loc}" in self._goal_atoms:
                    return action

        # Prioritize boarding cars if ferry is at the car's location and is empty
        board_actions = [a for a in actions if a.startswith("board")]
        if board_actions:
            return random.choice(board_actions)

        # Prioritize debarking cars if they are on the ferry and at the goal location
        debark_actions = [a for a in actions if a.startswith("debark")]
        if debark_actions:
            return random.choice(debark_actions)

        # If no boarding or debarking actions are relevant, sail to a location where a car needs to be picked up or dropped off
        sail_actions = [a for a in actions if a.startswith("sail")]
        if sail_actions:
            # Find locations where cars need to be picked up or dropped off
            relevant_locations = set()
            for goal in self._goal_atoms:
                if goal.startswith("at "):
                    parts = goal.split()
                    car = parts[1]
                    location = parts[2]
                    relevant_locations.add(location)
            for action in sail_actions:
                parts = action.split()
                to_location = parts[2]
                if to_location in relevant_locations:
                    return action
            return random.choice(sail_actions)

        # If all else fails, choose a random action
        return random.choice(actions)
