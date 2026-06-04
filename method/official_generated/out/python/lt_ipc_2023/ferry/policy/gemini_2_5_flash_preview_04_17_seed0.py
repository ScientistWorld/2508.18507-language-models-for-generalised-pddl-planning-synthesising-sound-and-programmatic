### LLM time = 68.97669410705566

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

        # Precompute car goal locations from _goal_atoms
        self.car_goal_locs = {}
        for atom in self._goal_atoms:
            # Goal atoms are typically "at car loc"
            parts = atom.split()
            if len(parts) == 3 and parts[0] == "at":
                _, car, loc = parts
                self.car_goal_locs[car] = loc

    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Ferry domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: the selected action string.
        """
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values) # Not used in this domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms

        # Parse current state from atoms
        ferry_loc = None
        car_current_locs = {} # {car: location} for cars on the ground
        cars_on_ferry_set = set() # {car} for cars on the ferry
        ferry_is_empty = False

        for atom in atoms:
            parts = atom.split()
            if parts[0] == "at-ferry":
                ferry_loc = parts[1]
            elif parts[0] == "at":
                # atom is "at car loc"
                _, car, loc = parts
                car_current_locs[car] = loc
            elif parts[0] == "on":
                # atom is "on car"
                _, car = parts
                cars_on_ferry_set.add(car)
            elif parts[0] == "empty-ferry":
                ferry_is_empty = True

        # Identify cars whose goal location is not yet achieved
        # These are the cars we care about moving
        cars_needing_move = {
            car
            for goal_atom in unachieved_goals
            if goal_atom.startswith("at ")
            for _, car, _ in [goal_atom.split()] # Extracts car name
        }

        high_priority_actions = [] # Debarking a car at its goal
        medium_priority_actions = [] # Boarding a car that needs to move
        low_priority_actions = [] # Sailing actions

        for action in actions:
            parts = action.split()
            action_name = parts[0]

            if action_name == "debark":
                # action: "debark ?car ?loc"
                car = parts[1]
                loc = parts[2]
                # Preconditions checked by applicable actions list: (on car) and (at-ferry loc)
                # Priority: debarking a car ON the ferry AT its goal location
                if car in cars_on_ferry_set and self.car_goal_locs.get(car) == loc:
                    high_priority_actions.append(action)

            elif action_name == "board":
                # action: "board ?car ?loc"
                car = parts[1]
                loc = parts[2]
                 # Preconditions checked by applicable actions list: (at car loc) and (at-ferry loc) and (empty-ferry)
                 # Priority: boarding a car that is NOT at its goal location
                if car in cars_needing_move:
                    # By precondition, car is at loc, ferry is at loc, ferry is empty
                    medium_priority_actions.append(action)

            elif action_name == "sail":
                # action: "sail ?from ?to"
                low_priority_actions.append(action)

        # Return the highest priority action found
        if high_priority_actions:
            return high_priority_actions[0]

        if medium_priority_actions:
            return medium_priority_actions[0]

        # If no high or medium priority actions, consider sailing
        if low_priority_actions:
            # Identify desirable destinations for sailing
            potential_sail_targets = set()

            for car in cars_needing_move:
                # If the car is on the ground, sail to its current location to pick it up
                if car in car_current_locs: # Check if the car is on the ground based on state atoms
                    potential_sail_targets.add(car_current_locs[car])
                # If the car is on the ferry, sail to its goal location to drop it off
                elif car in cars_on_ferry_set:
                     goal_loc = self.car_goal_locs.get(car)
                     if goal_loc: # Ensure goal location exists for the car
                         potential_sail_targets.add(goal_loc)

            preferred_sail_actions = []
            for action in low_priority_actions:
                # action: "sail from_loc to_loc"
                parts = action.split()
                to_loc = parts[2]
                if to_loc in potential_sail_targets:
                    preferred_sail_actions.append(action)

            if preferred_sail_actions:
                # Return a sail action that goes to a relevant location
                return preferred_sail_actions[0]
            else:
                # If no sail action goes to a preferred target, return any sail action.
                # This acts as a fallback for movement when no obvious target exists
                # but movement is required to enable future board/debark actions.
                return low_priority_actions[0]

        # Fallback: If no actions were categorized (should not happen if actions is non-empty)
        # Or if actions list was empty initially (indicates a dead end or goal state without applicable actions)
        if actions:
            return actions[0] # Return the first available action as a last resort
        else:
             # Should theoretically not be reached if policy is called with applicable actions
             return None # Indicates no actions were available
