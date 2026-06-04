### LLM time = 84.14388680458069

import random

from numplan.domain_specific_class import TaskHelper
from numplan.planning.state import State
from numplan.planning.task import Task
from numplan.policies.policy import Policy

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value
##############################################################################


class P(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)

        ###### These variables are given in TaskHelper, no need to compute them ######
        # self._init_atoms: Atoms
        # self._init_values: Values
        # self._goal_atoms: Atoms
        ##############################################################################

        # Pre-process goal atoms to get car_goals mapping
        self.car_goals = {}
        for atom in self._goal_atoms:
            # Atom is like "at car1 loc2"
            parts = atom.split()
            if parts[0] == "at":
                car = parts[1]
                loc = parts[2]
                self.car_goals[car] = loc

    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Ferry domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: a selected action represented as "action arg1 ... argn".
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values # Not used in this domain
        # unachieved_goals = self.get_unachieved_goals(state) # Not explicitly used, but derived
        ##############################################################################

        # 1. Parse state
        ferry_loc = None
        car_on_ferry = None
        is_ferry_empty = False
        car_locations = {} # cars on the ground

        for atom in atoms:
            parts = atom.split()
            if parts[0] == "at-ferry":
                ferry_loc = parts[1]
            elif parts[0] == "on":
                car_on_ferry = parts[1]
            elif parts[0] == "empty-ferry":
                is_ferry_empty = True
            elif parts[0] == "at":
                car = parts[1]
                loc = parts[2]
                car_locations[car] = loc

        # 2. Identify cars needing transport and pickup locations
        # cars whose current location (ground or ferry) is not their goal location
        cars_to_move = set()
        # locations on the ground where cars needing transport are waiting
        pickup_locations = set()

        # Collect all cars mentioned in the state (on ground or on ferry)
        cars_in_state = set(car_locations.keys())
        if car_on_ferry:
            cars_in_state.add(car_on_ferry)

        for car in cars_in_state:
            goal_loc = self.car_goals.get(car)
            # We only care about cars that have an explicit goal location
            if goal_loc is None:
                 continue

            if car_on_ferry == car:
                 # Car is on the ferry
                 if ferry_loc != goal_loc:
                     cars_to_move.add(car)
            else: # Car is on the ground
                current_loc = car_locations.get(car)
                # Should not be None if car is in cars_in_state and not car_on_ferry
                if current_loc is not None and current_loc != goal_loc:
                    cars_to_move.add(car)
                    pickup_locations.add(current_loc)


        # 3. Evaluate actions based on strategy (Prioritized)

        # Priority 1: Debark car at its goal location
        # Condition: Ferry has a car, ferry is at that car's goal location.
        if car_on_ferry is not None and ferry_loc is not None:
             if self.car_goals.get(car_on_ferry) == ferry_loc:
                 desired_debark = f"debark {car_on_ferry} {ferry_loc}"
                 if desired_debark in actions:
                     return desired_debark

        # Priority 2: Board a car needing transport at the current location (if empty)
        # Condition: Ferry is empty, ferry is at a location where a car needing move is waiting.
        if is_ferry_empty and ferry_loc is not None:
            # Find cars at ferry_loc that need moving
            cars_at_ferry_needing_move = [
                car for car in cars_to_move
                if car_locations.get(car) == ferry_loc # car is on ground at ferry_loc
            ]
            if cars_at_ferry_needing_move:
                 # Find the first applicable board action for one of these cars
                 for action in actions:
                     if action.startswith("board "):
                         _, car_arg, loc_arg = action.split()
                         if loc_arg == ferry_loc and car_arg in cars_at_ferry_needing_move:
                              return action # Found a board action for a relevant car

        # Priority 3: Sail car on board to its goal (if not already there)
        # Condition: Ferry has a car, ferry is not at that car's goal location.
        if car_on_ferry is not None and ferry_loc is not None:
            goal_for_car_on_ferry = self.car_goals.get(car_on_ferry)
            if goal_for_car_on_ferry is not None and goal_for_car_on_ferry != ferry_loc:
                desired_sail_dropoff = f"sail {ferry_loc} {goal_for_car_on_ferry}"
                if desired_sail_dropoff in actions:
                    return desired_sail_dropoff

        # Priority 4: Sail empty ferry to a location with a car needing pickup (if not already at one)
        # Condition: Ferry is empty, there are locations with cars needing pickup, and the ferry is not currently at one such location.
        if is_ferry_empty and ferry_loc is not None and pickup_locations:
             if ferry_loc not in pickup_locations:
                 # Find a sail action from current loc to any pickup location
                 for action in actions:
                     if action.startswith("sail "):
                         _, from_loc, to_loc = action.split()
                         if from_loc == ferry_loc and to_loc in pickup_locations:
                             return action # Found a sail action to a relevant pickup location

        # Fallback: If none of the specific goal-oriented actions were selected,
        # return the first applicable action provided in the list.
        if actions:
             return actions[0]

        # Should ideally not be reached in a solvable problem with unachieved goals
        # and applicable actions. Returning an empty string if actions is empty.
        return ""
