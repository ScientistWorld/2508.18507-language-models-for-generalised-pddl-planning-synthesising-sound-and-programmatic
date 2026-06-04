### LLM time = 4.398850679397583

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

        # Check if the ferry is at a location
        ferry_location = None
        for atom in atoms:
            if "at-ferry" in atom:
                ferry_location = atom.split()[1]
                break

        # Get the cars on the ferry
        cars_on_ferry = []
        for atom in atoms:
            if "on" in atom:
                cars_on_ferry.append(atom.split()[1])

        # Find cars that are not at their goal location
        cars_to_move = {}
        for goal in unachieved_goals:
            if "at" in goal:
                _, car, location = goal.split()
                cars_to_move[car] = location

        # Boarding action
        if len(cars_on_ferry) == 0:
            board_actions = [a for a in actions if "board" in a]
            if board_actions:
                for action in board_actions:
                    _, car, location = action.split()
                    if location == ferry_location and car in cars_to_move:
                        return action
                return board_actions[0]

        # Debarking action
        if len(cars_on_ferry) > 0:
            debark_actions = [a for a in actions if "debark" in a]
            if debark_actions:
                for action in debark_actions:
                    _, car, location = action.split()
                    if car in cars_on_ferry and cars_to_move.get(car) == location:
                        return action
                return debark_actions[0]

        # Sailing action
        sail_actions = [a for a in actions if "sail" in a]
        if sail_actions:
            for action in sail_actions:
                _, from_loc, to_loc = action.split()
                if from_loc == ferry_location:

                    # check if the location matches any car's goal location
                    for car in cars_to_move:
                        if cars_to_move[car] == to_loc:
                            return action

                    return action

        # If nothing else, return a random action
        return random.choice(actions)
