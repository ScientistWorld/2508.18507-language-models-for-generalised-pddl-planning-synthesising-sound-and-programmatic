### LLM time = 60.0636465549469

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

        # TaskHelper already provides _init_atoms, _init_values, _goal_atoms
        # No specific precomputation needed for this simple ferry policy

    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Ferry domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: the selected action string.
        """
        atoms = self.get_atoms(state.atoms)
        # values = self.get_values(state.values) # Not used in the ferry domain

        # 1. Parse current state
        ferry_loc = None
        cars_on_ferry = set()
        car_to_current_loc = {}

        for atom_str in atoms:
            parts = atom_str.split()
            if parts[0] == "at-ferry":
                ferry_loc = parts[1]
            elif parts[0] == "on":
                # atom_str is "on car_name"
                cars_on_ferry.add(parts[1])
            elif parts[0] == "at":
                 # atom_str is "at car_name loc_name"
                car_to_current_loc[parts[1]] = parts[2]

        # 2. Parse goal atoms to find destination for each car
        car_to_goal_loc = {}
        # _goal_atoms is a set of strings directly from the PDDL goal
        for goal_atom_str in self._goal_atoms:
            parts = goal_atom_str.split()
            # We only care about (at ?c ?l) goals
            if parts[0] == "at":
                 # goal_atom_str is "at car_name loc_name"
                car_to_goal_loc[parts[1]] = parts[2]

        # 3. Identify cars needing movement
        # A car needs movement if it's a goal car and its current state is not its goal state.
        # This includes cars at a wrong location on land, or cars currently on the ferry.
        cars_needing_movement = set()
        for car, goal_loc in car_to_goal_loc.items():
            # Check if the car is not at its goal location on land
            if car_to_current_loc.get(car) != goal_loc:
                 # This condition is true if the car is at a wrong location OR is on the ferry (as get() returns None)
                 cars_needing_movement.add(car)
            # Note: Assuming goals are always (at car location) on land.

        # 4. Prioritize debark actions that reach a car's goal
        # Debark actions move a car from the ferry to land. Prioritize if it reaches the goal.
        for action_str in actions:
            parts = action_str.split()
            if parts[0] == "debark":
                car = parts[1]
                loc = parts[2]
                # Check if this debark is for a car that is on the ferry, the ferry is at the location,
                # and this location is the car's goal location.
                if car in cars_on_ferry and ferry_loc == loc and car_to_goal_loc.get(car) == loc:
                    return action_str

        # 5. Prioritize board actions for cars needing movement at the current ferry location
        # Board actions move a car from land to the ferry. Prioritize if it's a car needing movement at the ferry loc.
        # First, identify cars that are currently at the ferry's location on land and need to move.
        cars_at_ferry_loc_needing_board = {
            car for car in cars_needing_movement
            if car in car_to_current_loc and car_to_current_loc[car] == ferry_loc
        }

        for action_str in actions:
            parts = action_str.split()
            if parts[0] == "board":
                car = parts[1]
                loc = parts[2]
                # Check if this board is for a car that needs to move and is currently at this location.
                # The action being applicable ensures ferry is at loc and ferry is empty.
                if car in cars_at_ferry_loc_needing_board and ferry_loc == loc:
                     return action_str

        # 6. Prioritize sail actions towards locations relevant for needed movements
        # Sail actions move the ferry. Prioritize sailing towards needed pickups or dropoffs.

        # Identify desirable sail destinations:
        # - Locations where a car needing movement is currently located on land (pickup locations).
        desired_pickup_locs = {
            car_to_current_loc[car] for car in cars_needing_movement
            if car in car_to_current_loc # Car is on land
        }
        # - Goal locations for cars currently on the ferry (dropoff locations).
        desired_dropoff_locs = {
            car_to_goal_loc[car] for car in cars_on_ferry
            if car_to_goal_loc.get(car) is not None # Ensure goal is specified for this car
        }

        # Prioritize sailing to a desired pickup location
        for action_str in actions:
            parts = action_str.split()
            if parts[0] == "sail":
                # Action is applicable, so the first arg is the current ferry_loc
                to_loc = parts[2]
                # Check if the destination is a desired pickup location
                if to_loc in desired_pickup_locs:
                    return action_str

        # If no sail to pickup location is found, prioritize sailing to a desired dropoff location
        for action_str in actions:
            parts = action_str.split()
            if parts[0] == "sail":
                # Action is applicable, so the first arg is the current ferry_loc
                to_loc = parts[2]
                # Check if the destination is a desired dropoff location
                if to_loc in desired_dropoff_locs:
                    return action_str

        # 7. Fallback: If no specific prioritized action is found, return the first applicable action.
        # This serves as a safe fallback and assumes there is at least one applicable action
        # if the state is not the goal state.
        if actions:
             return actions[0]

        # If actions list is empty (should ideally only happen in the goal state)
        return None
