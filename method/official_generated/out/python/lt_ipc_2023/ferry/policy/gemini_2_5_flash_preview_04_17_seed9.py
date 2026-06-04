### LLM time = 42.572609663009644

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
        # self._init_atoms: Atoms
        # self._init_values: Values
        # self._goal_atoms: Atoms # Available from TaskHelper

        # Pre-compute goal locations for each car
        self.car_goals = {} # car -> goal_location
        for goal_atom in self._goal_atoms:
             if goal_atom.startswith("at "):
                 parts = goal_atom.split()
                 if len(parts) == 3: # Ensure it's "at car location"
                    _, car, goal_loc = parts
                    self.car_goals[car] = goal_loc

    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Ferry domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: a selected action represented by a string "action arg1 ... argn".
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values - not used in this domain
        # unachieved_goals = self.get_unachieved_goals(state) # Atoms - not strictly needed with the current logic
        ##############################################################################

        # 1. Get current ferry location
        ferry_location = None
        for atom in atoms:
            if atom.startswith("at-ferry "):
                ferry_location = atom.split()[-1]
                break

        # 2. Check if ferry is empty
        is_ferry_empty = "empty-ferry" in atoms

        # 3. Find car on ferry, if any
        car_on_ferry = None
        for atom in atoms:
            if atom.startswith("on "):
                car_on_ferry = atom.split()[-1]
                break

        # 4. Get current car locations (only for cars not on ferry)
        car_locations = {} # car -> current_location
        for atom in atoms:
            if atom.startswith("at ") and not atom.startswith("at-ferry "):
                parts = atom.split()
                if len(parts) == 3: # Ensure it's "at car location"
                    _, car, current_loc = parts
                    car_locations[car] = current_loc

        # 5. Identify misplaced cars at locations (not on ferry and not at goal location)
        # These are the cars the ferry might need to pick up.
        misplaced_cars_at_locations = [] # list of (car, current_loc, goal_loc)
        for car, current_loc in car_locations.items():
             goal_loc = self.car_goals.get(car)
             # Car is misplaced if it has a goal location and is not currently there
             if goal_loc is not None and current_loc != goal_loc:
                 misplaced_cars_at_locations.append((car, current_loc, goal_loc))

        # Policy logic based on state and goals

        # Priority 1: Debark if a car is on the ferry and at its goal
        if car_on_ferry:
            car = car_on_ferry
            goal_loc = self.car_goals.get(car)
            # If the car has a known goal location and the ferry is there
            if goal_loc is not None and ferry_location == goal_loc:
                # Try to debark this car at this location
                desired_action = f"debark {car} {ferry_location}"
                if desired_action in actions:
                    return desired_action

        # Priority 2: Board a misplaced car if ferry is empty and at the car's location
        if is_ferry_empty:
            # Find a misplaced car currently at the ferry location that needs moving
            car_to_board = None
            for car, current_loc, goal_loc in misplaced_cars_at_locations:
                # Check if the car is at the same location as the ferry
                if current_loc == ferry_location:
                    car_to_board = car
                    # car_to_board_goal = goal_loc # Not needed for action
                    break # Pick the first such car found

            if car_to_board:
                desired_action = f"board {car_to_board} {ferry_location}"
                if desired_action in actions:
                    return desired_action
            # If no misplaced car is at the ferry location, the ferry needs to sail.

        # Priority 3: Sail
        # Where should the ferry sail?
        # If a car is on the ferry, sail towards its goal location.
        if car_on_ferry:
             car = car_on_ferry
             goal_loc = self.car_goals.get(car)
             # If the car has a known goal location and the ferry is not there yet
             if goal_loc is not None and ferry_location != goal_loc: # Already checked debark possibility
                 desired_action = f"sail {ferry_location} {goal_loc}"
                 if desired_action in actions:
                      return desired_action

        # If ferry is empty, sail towards a location with a misplaced car that needs picking up.
        if is_ferry_empty:
             # Find a misplaced car not on ferry (which are the ones in misplaced_cars_at_locations)
             # and find its current location to sail there.
             car_to_pickup = None
             pickup_loc = None
             for car, current_loc, goal_loc in misplaced_cars_at_locations:
                 # This car is not on the ferry and not at its goal location
                 car_to_pickup = car # Just pick the first one found
                 pickup_loc = current_loc
                 break # Found a car to pick up and its location

             # If we found a car to pick up and the ferry is not already at its location
             if car_to_pickup and pickup_loc != ferry_location: # Already checked board possibility
                 desired_action = f"sail {ferry_location} {pickup_loc}"
                 if desired_action in actions:
                      return desired_action

        # Fallback: If no specific preferred action was found, return the first applicable action.
        # This covers cases where the desired action wasn't applicable (e.g., trying to sail
        # to the current location or a location with another ferry), or if the problem is solved
        # and the goal facts are true (though this shouldn't be the case if actions list is non-empty).
        # It also acts as a default if the logic above didn't find anything specific, which
        # should only happen in terminal or unexpected states if actions are available.
        if actions:
            return actions[0]

        # Should not reach here in a solvable problem before the goal state if actions list is non-empty
        return None
