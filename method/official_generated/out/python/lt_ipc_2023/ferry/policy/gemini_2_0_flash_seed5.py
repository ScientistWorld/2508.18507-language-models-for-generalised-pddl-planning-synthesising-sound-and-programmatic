### LLM time = 3.836787223815918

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

        # Check if we can board a car
        board_actions = [a for a in actions if "board" in a]
        if board_actions:
            return random.choice(board_actions)

        # Check if we can debark a car to achieve a goal
        debark_actions = [a for a in actions if "debark" in a]
        if debark_actions:
            for action in debark_actions:
                _, car, loc = action.split()
                goal_str = f"at {car} {loc}"
                if goal_str in unachieved_goals:
                    return action
            return random.choice(debark_actions)

        # Sail to a location where there's a car to pick up or a goal to achieve
        sail_actions = [a for a in actions if "sail" in a]
        if sail_actions:
            for action in sail_actions:
                _, from_loc, to_loc = action.split()

                # Check if sailing to this location helps achieve a goal
                for goal in unachieved_goals:
                    if "at " in goal:
                        _, car, loc = goal.split()
                        if loc == to_loc and f"at-ferry {loc}" in atoms:
                            return action

                # Check if sailing to this location allows boarding
                for other_action in actions:
                    if "board" in other_action:
                         _, car, loc = other_action.split()
                         if loc == to_loc and f"at-ferry {loc}" in atoms:
                             return action

            return random.choice(sail_actions)

        return random.choice(actions)
