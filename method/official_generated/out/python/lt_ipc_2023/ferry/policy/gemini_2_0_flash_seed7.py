### LLM time = 5.313572883605957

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

        at_ferry_locations = []
        for atom in atoms:
            if "at-ferry" in atom:
                _, location = atom.split()
                at_ferry_locations.append(location)

        if not at_ferry_locations:
            return random.choice(actions)

        current_ferry_location = at_ferry_locations[0]

        board_actions = [a for a in actions if "board" in a]
        debark_actions = [a for a in actions if "debark" in a]
        sail_actions = [a for a in actions if "sail" in a]

        # Prioritize getting cars to their goal locations
        for goal in unachieved_goals:
            if "at" in goal:
                _, car, goal_location = goal.split()

                # If a car is on the ferry and needs to be at a location, debark it
                for action in debark_actions:
                    _, debark_car, debark_location = action.split()
                    if debark_car == car and debark_location == goal_location:
                        return action

                # If a car is at the ferry location and needs to be boarded
                for action in board_actions:
                    _, board_car, board_location = action.split()
                    if board_car == car and board_location == current_ferry_location:
                        return action

        # Move the ferry to a location where a car needs to be picked up or dropped off
        for goal in unachieved_goals:
            if "at" in goal:
                _, car, goal_location = goal.split()

                # If a car needs to be picked up, sail to its location
                for action in sail_actions:
                    _, from_location, to_location = action.split()
                    car_location = None
                    for atom in atoms:
                        if "at" in atom:
                            _, car_name, location = atom.split()
                            if car_name == car:
                                car_location = location
                                break
                    if car_location and to_location == car_location:
                        return action

                # If a car needs to be dropped off, sail to its goal location
                for action in sail_actions:
                    _, from_location, to_location = action.split()
                    if to_location == goal_location:
                        return action

        # If there are boarding actions, take one
        if board_actions:
            return random.choice(board_actions)

        # If there are debarking actions, take one
        if debark_actions:
            return random.choice(debark_actions)

        # If there are sail actions, take one
        if sail_actions:
            return random.choice(sail_actions)

        # Otherwise, return a random action
        return random.choice(actions)
