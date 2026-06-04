### LLM time = 5.719938278198242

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

        # Helper functions
        def get_location(car):
            for atom in atoms:
                if atom.startswith("at " + car):
                    return atom.split()[2]
            return None

        def get_ferry_location():
            for atom in atoms:
                if atom.startswith("at-ferry"):
                    return atom.split()[1]
            return None

        def is_car_on_ferry(car):
            return "on " + car in atoms

        # Prioritize actions that directly achieve goals
        for goal in unachieved_goals:
            if goal.startswith("at "):
                _, car, target_location = goal.split()

                current_location = get_location(car)
                ferry_location = get_ferry_location()

                if is_car_on_ferry(car):
                    # Debark the car if it's on the ferry and at the target location
                    if ferry_location == target_location:
                        debark_action = f"debark {car} {target_location}"
                        if debark_action in actions:
                            return debark_action
                else:
                    # Board the car if it's at the ferry location
                    if current_location == ferry_location:
                        board_action = f"board {car} {current_location}"
                        if board_action in actions:
                            return board_action

        # If no direct goal achievement, move the ferry towards a car that needs to be moved
        for goal in unachieved_goals:
            if goal.startswith("at "):
                _, car, target_location = goal.split()
                current_location = get_location(car)
                ferry_location = get_ferry_location()

                if not is_car_on_ferry(car):
                    if current_location != ferry_location:
                        sail_action = f"sail {ferry_location} {current_location}"
                        if sail_action in actions:
                            return sail_action

        # If no car needs to be picked up at the current ferry location and we are not at the target location for the current goal car, move ferry to target loc
        for goal in unachieved_goals:
            if goal.startswith("at "):
                _, car, target_location = goal.split()
                ferry_location = get_ferry_location()

                if get_location(car) == get_ferry_location() and not is_car_on_ferry(car):
                    sail_action = f"sail {ferry_location} {target_location}"
                    if sail_action in actions:
                            return sail_action
                elif is_car_on_ferry(car) and ferry_location != target_location:
                        sail_action = f"sail {ferry_location} {target_location}"
                        if sail_action in actions:
                            return sail_action


        # Otherwise, take any applicable action
        if actions:
            return random.choice(actions)

        return None
