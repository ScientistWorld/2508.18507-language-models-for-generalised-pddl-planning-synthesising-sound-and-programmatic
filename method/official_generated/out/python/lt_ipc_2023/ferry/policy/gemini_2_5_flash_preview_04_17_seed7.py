### LLM time = 15.801896333694458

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

        ###### These variables are given in TaskHelper, no need to compute them ######
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms
        ##############################################################################

    def select(self, state: State, actions: list[str]) -> str:
        """A domain-dependent policy for the Ferry domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            tuple[str, tuple[str]]: a selected action represented by a tuple of the action name
                and a tuple of the action arguments.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # Parse state
        ferry_location = None
        car_on_ferry = None
        is_ferry_empty = False
        car_locations = {} # car -> location

        for atom in atoms:
            parts = atom.split()
            if parts[0] == "at-ferry":
                ferry_location = parts[1]
            elif parts[0] == "at":
                car, loc = parts[1], parts[2]
                car_locations[car] = loc
            elif parts[0] == "on":
                car_on_ferry = parts[1]
            elif parts[0] == "empty-ferry":
                is_ferry_empty = True

        # Parse goals
        car_goal_locations = {} # car -> goal_location
        for goal in self._goal_atoms: # Use _goal_atoms as goals don't change
            if goal.startswith("at "):
                 # goal format is "at car location"
                 _, car, loc = goal.split()
                 car_goal_locations[car] = loc

        # Identify cars that are not at their goal location
        cars_to_move = set()
        for car, current_loc in car_locations.items():
            goal_loc = car_goal_locations.get(car)
            if goal_loc is not None and current_loc != goal_loc:
                cars_to_move.add(car)

        # Filter applicable actions by type
        sail_actions = [a for a in actions if a.startswith("sail ")]
        board_actions = [a for a in actions if a.startswith("board ")]
        debark_actions = [a for a in actions if a.startswith("debark ")]

        # Policy logic:
        # 1. If there is a car on the ferry and it's at its goal location, debark it.
        for action in debark_actions:
            # action format: "debark car location"
            _, car, loc = action.split()
            if car == car_on_ferry and car_goal_locations.get(car) == loc:
                return action

        # 2. If the ferry is empty and there's a car at the ferry's location that needs to be moved, board it.
        if is_ferry_empty:
            for action in board_actions:
                # action format: "board car location"
                _, car, loc = action.split()
                # Check if the car is one that needs to move
                # and the action is boarding the car at the current ferry location
                if car in cars_to_move and loc == ferry_location:
                    # Also ensure the car is currently at that location (precondition check)
                    # "at car loc" must be in atoms
                    if f"at {car} {loc}" in atoms:
                         return action

        # 3. If no immediate debark/board is prioritized, sail.
        #    - If a car is on the ferry, sail to its goal location.
        #    - If the ferry is empty, sail to a location where a car that needs moving is located.
        if car_on_ferry is not None:
             goal_loc = car_goal_locations.get(car_on_ferry)
             if goal_loc is not None:
                  # Find a sail action to the goal location
                  for action in sail_actions:
                       # action format: "sail from_loc to_loc"
                       _, from_loc, to_loc = action.split()
                       if from_loc == ferry_location and to_loc == goal_loc:
                            return action
        elif is_ferry_empty:
             # Find a car that needs moving and is not currently on the ferry
             # Pick the first such car found (simple heuristic)
             target_car = None
             for car in cars_to_move:
                  if car_on_ferry != car: # Ensure it's not already on the ferry (shouldn't be if ferry is empty)
                       target_car = car
                       break

             if target_car is not None:
                  car_current_loc = car_locations.get(target_car)
                  if car_current_loc is not None:
                       # Find a sail action to the location of the target car
                       for action in sail_actions:
                            # action format: "sail from_loc to_loc"
                            _, from_loc, to_loc = action.split()
                            if from_loc == ferry_location and to_loc == car_current_loc:
                                 return action


        # 4. Fallback: If no specific strategy applies, pick any applicable action.
        #    Prefer sail actions if there are any, otherwise pick any other action.
        #    This helps prevent getting stuck. Random choice is a simple fallback.
        if sail_actions:
            # Prioritize sailing towards any location if specific target not found
            # Could pick a random sail or the first one.
            return random.choice(sail_actions)
        elif actions:
            # If no sail actions, pick any other available action (board/debark if applicable but not high priority)
            return random.choice(actions)

        # Should not happen in a solvable problem, but return None or raise error if no actions
        return None
