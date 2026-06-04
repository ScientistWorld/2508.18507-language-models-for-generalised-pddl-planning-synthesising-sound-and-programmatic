### LLM time = 74.21556305885315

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

        # These variables are given in TaskHelper, no need to compute them
        self._init_atoms: Atoms
        self._init_values: Values # Not used in Ferry
        self._goal_atoms: Atoms

        # Pre-process goal atoms to quickly find car goal locations
        self._car_goal_loc = {}
        for atom in self._goal_atoms:
            if atom.startswith("at "):
                parts = atom.split()
                if len(parts) == 3: # "at car loc"
                    car = parts[1]
                    loc = parts[2]
                    self._car_goal_loc[car] = loc

    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Ferry domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: a selected action string.
        """
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values - not used in Ferry
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms

        # 1. Determine ferry state
        ferry_loc = None
        car_on_ferry = None
        ferry_empty = False

        for atom in atoms:
            if atom.startswith("at-ferry "):
                ferry_loc = atom.split()[1]
            elif atom.startswith("on "):
                car_on_ferry = atom.split()[1]
            elif atom == "empty-ferry":
                ferry_empty = True

        # 2. Build car_current_loc mapping (for cars at locations)
        car_current_loc = {}
        for atom in atoms:
            if atom.startswith("at "):
                parts = atom.split()
                if len(parts) == 3: # "at car loc"
                    car = parts[1]
                    loc = parts[2]
                    car_current_loc[car] = loc

        # 3. Select Action based on prioritized strategy

        # Prioritize Debark: Debark car on ferry if at its goal location
        if car_on_ferry:
             goal_loc = self._car_goal_loc.get(car_on_ferry)
             if goal_loc and ferry_loc == goal_loc:
                 for action in actions:
                     if action.startswith("debark "):
                         parts = action.split() # "debark car loc"
                         if len(parts) == 3:
                             debark_car = parts[1]
                             debark_loc = parts[2]
                             # Check if this debark action matches the car on ferry and its goal location
                             if debark_car == car_on_ferry and debark_loc == ferry_loc:
                                 return action # Prioritize debarking at goal

        # Prioritize Board: Board a car that needs to be moved if ferry is empty and at car's location
        if ferry_empty and ferry_loc:
            # Look for board actions for cars that need moving
            for action in actions:
                if action.startswith("board "):
                     parts = action.split() # "board car loc"
                     if len(parts) == 3:
                         board_car = parts[1]
                         board_loc = parts[2]
                         # Check if this board action is for an unachieved goal car at the ferry location
                         goal_loc = self._car_goal_loc.get(board_car)
                         if goal_loc and f"at {board_car} {goal_loc}" in unachieved_goals:
                             # The preconditions for board (at ?car ?loc), (at-ferry ?loc), (empty-ferry)
                             # must be true for this action to be in 'actions'.
                             # So we just need to check if this specific car needs moving towards its goal.
                             # We also implicitly check board_loc == ferry_loc because (at-ferry ?loc) is a precondition
                             # And we implicitly check car_current_loc.get(board_car) == board_loc
                             # because (at ?car ?loc) is a precondition.
                             # The crucial check is that the car is one whose goal is unachieved.
                             return action # Prioritize boarding a car that needs moving

        # Prioritize Sail: Sail towards the goal location of the car on board, or towards a car needing pickup
        if car_on_ferry:
            # Ferry has a car, sail towards its goal
            dest_loc = self._car_goal_loc.get(car_on_ferry)
            if dest_loc and dest_loc != ferry_loc:
                 for action in actions:
                     if action.startswith("sail "):
                         parts = action.split() # "sail from to"
                         if len(parts) == 3:
                             sail_from = parts[1]
                             sail_to = parts[2]
                             # Check if this sail action moves towards the goal of the car on board
                             if sail_from == ferry_loc and sail_to == dest_loc:
                                 return action # Prioritize sailing loaded ferry to destination

        elif ferry_empty and ferry_loc:
            # Ferry is empty, find a car that needs picking up
            car_to_pickup = None
            pickup_loc = None

            # Find a car whose goal is unachieved and is currently at a location the ferry isn't at
            for car in self._car_goal_loc.keys():
                 goal_loc = self._car_goal_loc[car]
                 # Check if goal is unachieved AND the car is at a location
                 if f"at {car} {goal_loc}" in unachieved_goals and car in car_current_loc:
                     current_loc = car_current_loc[car]
                     # Check if the car's current location is different from the ferry's location
                     if current_loc != ferry_loc:
                        car_to_pickup = car
                        pickup_loc = current_loc
                        break # Pick the first such car found

            if car_to_pickup and pickup_loc:
              for action in actions:
                 if action.startswith("sail "):
                     parts = action.split() # "sail from to"
                     if len(parts) == 3:
                         sail_from = parts[1]
                         sail_to = parts[2]
                         # Check if this sail action moves towards the chosen car's location
                         if sail_from == ferry_loc and sail_to == pickup_loc:
                             # (not (at-ferry ?to)) is a precondition for sail
                             # This means the ferry is not already at the pickup_loc, which aligns with our condition
                             return action # Prioritize sailing empty ferry to pickup location


        # Fallback: If no specific goal-oriented action was chosen, pick randomly
        if actions:
             return random.choice(actions)
        else:
             # Should ideally not be reached if the problem is solvable and actions exist
             # but included for robustness.
             return None
