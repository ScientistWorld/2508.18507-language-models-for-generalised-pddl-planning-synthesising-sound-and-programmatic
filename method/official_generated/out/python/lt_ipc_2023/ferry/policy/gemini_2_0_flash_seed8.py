### LLM time = 3.874826192855835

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

        # Check for board actions if ferry is at the location of a car in the goal
        board_actions = [a for a in actions if "board" in a]
        if board_actions:
            for action in board_actions:
                _, car, loc = action.split()
                goal_atom = f"at {car} {loc}"  # Construct the goal atom
                if goal_atom in self._goal_atoms:  # Check in the original goal atoms
                    return action

        # Check for debark actions if a car is on the ferry and its goal location is the ferry location
        debark_actions = [a for a in actions if "debark" in a]
        if debark_actions:
            for action in debark_actions:
                _, car, loc = action.split()
                goal_atom = f"at {car} {loc}"  # Construct the goal atom
                if goal_atom in self._goal_atoms:  # Check in the original goal atoms
                    return action

        # Prioritize sailing to locations where cars need to be delivered
        sail_actions = [a for a in actions if "sail" in a]
        if sail_actions:
            for action in sail_actions:
                _, from_loc, to_loc = action.split()
                for goal_atom in self._goal_atoms:
                    if "at" in goal_atom:
                        _, car, loc = goal_atom.split()
                        if loc == to_loc:
                            return action

        # If no specific actions are prioritized, choose a random sail action or any other available action
        if sail_actions:
            return random.choice(sail_actions)

        return random.choice(actions) if actions else None
