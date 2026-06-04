### LLM time = 4.829586982727051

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
        """A policy for the Ferry domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: a selected action.
        """
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        # Goal: (at car loc)
        # Actions: sail, board, debark

        # Prioritize actions that directly achieve a goal
        for action in actions:
            if "debark" in action:
                _, car, loc = action.split()
                goal = f"at {car} {loc}"
                if goal in unachieved_goals:
                    return action

        # If ferry is at a location with cars to board, board them
        for action in actions:
            if "board" in action:
                _, car, loc = action.split()
                if f"at {car} {loc}" in atoms and f"at-ferry {loc}" in atoms:
                    return action

        # If no cars to debark or board, sail to a location with cars to move
        ferry_loc = None
        for atom in atoms:
            if "at-ferry" in atom:
                ferry_loc = atom.split()[1]
                break

        # Find locations where goal cars are
        goal_locations = set()
        for goal in unachieved_goals:
            if "at" in goal:
                _, car, loc = goal.split()
                goal_locations.add(loc)

        # If current location is in goal locations, sail away
        if ferry_loc in goal_locations:
            for action in actions:
                if "sail" in action:
                    _, from_loc, to_loc = action.split()
                    if from_loc == ferry_loc:
                        return action

        # Prioritize sailing to locations where a goal car needs to be
        for action in actions:
            if "sail" in action:
                _, from_loc, to_loc = action.split()
                if from_loc == ferry_loc and to_loc in goal_locations:
                    return action

        # If no prioritized actions, try any action
        if actions:
            return random.choice(actions)

        return None
