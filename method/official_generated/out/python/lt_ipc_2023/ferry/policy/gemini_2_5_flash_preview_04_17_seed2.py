### LLM time = 56.304320335388184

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
        values = self.get_values(state.values) # Not used in this domain
        unachieved_goals = self.get_unachieved_goals(state)

        # Parse current state
        current_ferry_loc = next(atom.split()[1] for atom in atoms if atom.startswith("at-ferry"))
        car_on_ferry = next((atom.split()[1] for atom in atoms if atom.startswith("on")), None)
        car_locations_map = {atom.split()[1]: atom.split()[2] for atom in atoms if atom.startswith("at")} # Cars on ground

        # Parse unachieved goals
        unachieved_car_goals_map = {atom.split()[1]: atom.split()[2] for atom in unachieved_goals if atom.startswith("at")}

        # Strategy based on ferry state and unachieved goals
        if car_on_ferry is not None:
            # Ferry has a car on board
            car = car_on_ferry
            if car in unachieved_car_goals_map: # This car needs to reach its goal
                car_goal_loc = unachieved_car_goals_map[car]

                # 1. If at the car's goal location, try to debark
                if current_ferry_loc == car_goal_loc:
                    debark_action = f"debark {car} {current_ferry_loc}"
                    if debark_action in actions:
                        return debark_action

                # 2. If not at the car's goal location, try to sail towards it
                else:
                    sail_action = f"sail {current_ferry_loc} {car_goal_loc}"
                    if sail_action in actions:
                        return sail_action

        else:
            # Ferry is empty
            # 1. Find unachieved cars currently at the ferry location
            unachieved_cars_at_ferry = []
            for car, goal_loc in unachieved_car_goals_map.items():
                 current_loc = car_locations_map.get(car) # current location on ground
                 if current_loc is not None and current_loc == current_ferry_loc:
                     unachieved_cars_at_ferry.append(car)

            # 2. If there are unachieved cars at the ferry, try to board one
            if unachieved_cars_at_ferry:
                car_to_board = unachieved_cars_at_ferry[0] # Pick the first one
                board_action = f"board {car_to_board} {current_ferry_loc}"
                if board_action in actions:
                    return board_action

            # 3. If no unachieved cars at the ferry, need to sail.
            # Find the location of any unachieved car on the ground to sail to.
            else:
                target_sail_loc = None
                for car, goal_loc in unachieved_car_goals_map.items():
                    current_loc = car_locations_map.get(car) # current location on ground
                    if current_loc is not None: # Car is on ground and unachieved
                        target_sail_loc = current_loc # Sail to where this car is
                        break # Found a target location

                if target_sail_loc is not None:
                    sail_action = f"sail {current_ferry_loc} {target_sail_loc}"
                    if sail_action in actions:
                        return sail_action

        # Fallback: If the specific strategy didn't yield an applicable action,
        # or all goals might be met. If there are applicable actions, return the first one.
        # This covers cases where the ideal action is not possible (e.g. target=current for sail)
        # or all goals are met (unachieved_goals is empty).
        if actions:
            return actions[0]

        # According to the problem description, actions is expected to be non-empty
        # until the goal is reached. If it were empty, the problem would be unsolvable
        # from this state, or the goal is already met. Returning None or raising error
        # would be alternatives in a real system, but sticking to returning an action
        # from the provided list as per instruction. The `if actions:` check handles this.
