### LLM time = 6.679831027984619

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

        at_ferry = next((atom for atom in atoms if "at-ferry" in atom), None)
        if not at_ferry:
            return random.choice(actions)

        ferry_loc = at_ferry.split()[1]

        # 1. Board if possible and desirable
        board_actions = [a for a in actions if "board" in a]
        for action in board_actions:
            car = action.split()[1]
            car_at_loc = f"at {car} {ferry_loc}"
            if car_at_loc in atoms:
                # Check if this car needs to go somewhere else
                goal_for_car = next((g for g in self._goal_atoms if f"at {car}" in g), None)
                if goal_for_car:
                    goal_loc = goal_for_car.split()[2]
                    if goal_loc != ferry_loc:
                        return action

        # 2. Sail if any car on board has a goal at a different location, or if there are no more cars to load
        sail_actions = [a for a in actions if "sail" in a]
        if sail_actions:
            cars_on_board = [atom.split()[1] for atom in atoms if "on" in atom]

            # Check if any car on board has a goal at a different location
            for car in cars_on_board:
                goal_for_car = next((g for g in self._goal_atoms if f"at {car}" in g), None)
                if goal_for_car:
                    goal_loc = goal_for_car.split()[2]
                    if goal_loc != ferry_loc:
                        # Sail to the goal location
                        for action in sail_actions:
                            to_loc = action.split()[2]
                            if to_loc == goal_loc:
                                return action
                        # If we can't sail to the goal location directly, just sail anywhere
                        return random.choice(sail_actions)

            #Check if there are no more cars to load at this location that still need to move somewhere else
            cars_at_ferry_loc = [atom.split()[1] for atom in atoms if "at" in atom and atom.split()[2] == ferry_loc]
            cars_to_load = False
            for car in cars_at_ferry_loc:
                goal_for_car = next((g for g in self._goal_atoms if f"at {car}" in g), None)
                if goal_for_car:
                    goal_loc = goal_for_car.split()[2]
                    if goal_loc != ferry_loc:
                        cars_to_load = True
                        break
            if not cars_to_load:
                # Sail anywhere since we're done here
                return random.choice(sail_actions)


        # 3. Debark if at goal
        debark_actions = [a for a in actions if "debark" in a]
        for action in debark_actions:
            car = action.split()[1]
            goal_for_car = next((g for g in self._goal_atoms if f"at {car}" in g), None)
            if goal_for_car:
                goal_loc = goal_for_car.split()[2]
                if goal_loc == ferry_loc:
                    return action

        return random.choice(actions)
