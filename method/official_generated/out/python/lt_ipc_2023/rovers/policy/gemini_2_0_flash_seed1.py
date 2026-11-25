### LLM time = 5.151613473892212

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

        # Helper functions to identify actions
        def is_navigate(action: str) -> bool:
            return "navigate" in action

        def is_sample_soil(action: str) -> bool:
            return "sample_soil" in action

        def is_sample_rock(action: str) -> bool:
            return "sample_rock" in action

        def is_drop(action: str) -> bool:
            return "drop" in action

        def is_calibrate(action: str) -> bool:
            return "calibrate" in action

        def is_take_image(action: str) -> bool:
            return "take_image" in action

        def is_communicate_soil_data(action: str) -> bool:
            return "communicate_soil_data" in action

        def is_communicate_rock_data(action: str) -> bool:
            return "communicate_rock_data" in action

        def is_communicate_image_data(action: str) -> bool:
            return "communicate_image_data" in action

        # Prioritize actions based on the goal
        for goal in unachieved_goals:
            if "communicated_image_data" in goal:
                eligible_actions = [
                    a for a in actions if is_communicate_image_data(a)
                ]
                if eligible_actions:
                    return random.choice(eligible_actions)
            if "communicated_soil_data" in goal:
                eligible_actions = [
                    a for a in actions if is_communicate_soil_data(a)
                ]
                if eligible_actions:
                    return random.choice(eligible_actions)
            if "communicated_rock_data" in goal:
                eligible_actions = [
                    a for a in actions if is_communicate_rock_data(a)
                ]
                if eligible_actions:
                    return random.choice(eligible_actions)

        # If no communication goals are immediately achievable, prioritize other actions
        eligible_actions = []
        for action in actions:
            if is_take_image(action):
                eligible_actions.append(action)
            elif is_sample_soil(action):
                eligible_actions.append(action)
            elif is_sample_rock(action):
                eligible_actions.append(action)
            elif is_calibrate(action):
                eligible_actions.append(action)

        if eligible_actions:
            return random.choice(eligible_actions)

        # If no data collection actions are applicable, navigate
        eligible_actions = [a for a in actions if is_navigate(a)]
        if eligible_actions:
            return random.choice(eligible_actions)

        # If store is full, drop
        eligible_actions = [a for a in actions if is_drop(a)]
        if eligible_actions:
            return random.choice(eligible_actions)

        # If nothing else, return a random action (should be rare)
        return random.choice(actions)
