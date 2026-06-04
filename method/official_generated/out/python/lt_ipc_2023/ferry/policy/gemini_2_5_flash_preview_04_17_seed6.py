### LLM time = 68.70021677017212

import random

# Assume these are the correct paths for the framework classes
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
        # self._init_atoms: Atoms
        # self._init_values: Values # Not used in ferry domain
        # self._goal_atoms: Atoms

        # Parse goal atoms to map cars to their goal locations
        self.car_goals: dict[str, str] = {}
        for atom in self._goal_atoms:
            # Goal atoms in ferry domain are typically "at carX locY"
            parts = atom.split()
            if len(parts) == 3 and parts[0] == "at":
                car = parts[1]
                goal_loc = parts[2]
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
        values = self.get_values(state.values)  # Values (not strictly needed for ferry domain)
        # unachieved_goals = self.get_unachieved_goals(state) # Can use, but direct lookup from car_goals is also fine
        ##############################################################################

        # Extract current state information by iterating through atoms once
        ferry_location = None
        car_on_ferry = None
        is_empty_ferry = False
        car_locations_on_ground: dict[str, str] = {} # car -> location

        for atom in atoms:
            if atom == "empty-ferry":
                is_empty_ferry = True
            elif atom.startswith("at-ferry"):
                _, ferry_location = atom.split()
            elif atom.startswith("on "):
                _, car_on_ferry = atom.split()
            elif atom.startswith("at "):
                _, car, loc = atom.split()
                car_locations_on_ground[car] = loc

        # Policy logic: Prioritize actions that directly contribute to goals

        # 1. Prioritize debarking a car if it's on the ferry and at its goal location
        # Check if such a debark action is applicable
        if car_on_ferry and ferry_location == self.car_goals.get(car_on_ferry):
            debark_action_str = f"debark {car_on_ferry} {ferry_location}"
            if debark_action_str in actions:
                return debark_action_str

        # 2. Prioritize boarding a car that needs moving if ferry is empty and at the car's location
        if is_empty_ferry:
            # Find applicable board actions
            applicable_board_actions = [a for a in actions if a.startswith("board")]
            # Check if any applicable board action boards a car that is not at its goal
            for action in applicable_board_actions:
                 # action is "board ?car ?loc"
                 # The action is applicable, so (at ?car ?loc), (at-ferry ?loc), (empty-ferry) are true
                 _, car, loc = action.split()
                 # We need to check if this car needs moving (is not at its goal)
                 # Check if the car exists in the goals and its current location is NOT the goal
                 if car in self.car_goals and self.car_goals[car] != loc:
                     return action # Found a suitable board action, return it

        # 3. Prioritize sailing
        # Find applicable sail actions
        applicable_sail_actions = [a for a in actions if a.startswith("sail")]

        # If a car is on the ferry, sail towards its goal
        if car_on_ferry:
            target_loc = self.car_goals.get(car_on_ferry)
            if target_loc: # Ensure goal exists for this car
                 # Find the applicable sail action that goes to the target location
                 for action in applicable_sail_actions:
                     # action is "sail ?from ?to"
                     _, from_loc, to_loc = action.split()
                     # Check if the destination matches the target goal location
                     if to_loc == target_loc:
                         return action # Return this specific sail action


        # If ferry is empty, sail towards a location that has a car needing pickup
        if is_empty_ferry:
            # Find a location that has a car not at its goal
            locations_with_cars_to_pick = set()
            for car, loc in car_locations_on_ground.items():
                 # Check if the car exists in goals and its current location is NOT the goal
                 if car in self.car_goals and self.car_goals[car] != loc:
                    locations_with_cars_to_pick.add(loc)

            # If there are locations with cars to pick up, find an applicable sail action going to one of them
            if locations_with_cars_to_pick:
                for action in applicable_sail_actions:
                    # action is "sail ?from ?to"
                    _, from_loc, to_loc = action.split()
                    # Check if the destination is one of the locations needing pickup
                    if to_loc in locations_with_cars_to_pick:
                         return action # Return this specific sail action

        # Fallback: If no specific goal-oriented action matches, return the first applicable action.
        # This should cover cases where the heuristic doesn't find a direct match but any action might move closer.
        # Or if the problem is trivially solved by, e.g., just sailing somewhere random first.
        if actions:
            return actions[0]
        else:
            # This case should ideally not be reached in solvable problems when not at goal
            # Returning None might cause issues depending on how the calling code handles it.
            # Assuming valid problem instances where actions list is not empty unless in goal state.
            return None
