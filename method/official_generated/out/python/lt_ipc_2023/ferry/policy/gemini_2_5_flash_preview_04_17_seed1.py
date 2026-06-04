### LLM time = 90.28923964500427

##############################################################################
# Do NOT import anything else besides the following
##############################################################################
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
        self._init_atoms: Atoms
        self._init_values: Values # Not used in ferry domain
        self._goal_atoms: Atoms
        ##############################################################################

        # Pre-calculate goal locations for each car mentioned in the goal.
        # This is a mapping from car name string to its goal location string.
        self._goal_locs = {}
        for atom in self._goal_atoms:
            # atom is like "at car1 loc2"
            parts = atom.split()
            if len(parts) == 3 and parts[0] == "at":
                car, loc = parts[1], parts[2]
                self._goal_locs[car] = loc

    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Ferry domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: a selected action represented by a string "action_name arg1 ... argn".
                 Note: The type hint in the prompt had a tuple, but the example
                 implementation returns a string. Following the example.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values - Not used in ferry
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # Parse current state
        ferry_loc = None
        car_on_ferry = None # The car currently on the ferry, or None
        car_current_locs = {} # {car: loc} - tracks cars *not* on ferry
        is_empty_ferry = False

        for atom in atoms:
            parts = atom.split()
            if parts[0] == "at-ferry":
                ferry_loc = parts[1]
            elif parts[0] == "at":
                # Ensure it's a car location atom, not at-ferry
                if len(parts) == 3:
                    car, loc = parts[1], parts[2]
                    car_current_locs[car] = loc
            elif parts[0] == "on":
                if len(parts) == 2:
                    car_on_ferry = parts[1]
            elif parts[0] == "empty-ferry":
                is_empty_ferry = True

        # Identify cars that are not yet at their goal location AND have a goal location specified.
        # These are the cars whose "(at car goal_loc)" atom is in the unachieved goals.
        cars_not_at_goal = {
            car for atom in unachieved_goals if atom.split()[0] == "at"
            for car in [atom.split()[1]] if car in self._goal_locs
        }

        # Action Selection based on priority
        # Priority 1: Debark car if it is on the ferry and the ferry is at its goal location.
        for action in actions:
            parts = action.split()
            if parts[0] == "debark":
                # action is "debark car loc"
                _, car, loc = parts
                # Check if the car on the ferry is the one to be debarked
                # AND the ferry is at the location specified in the action
                # AND this location is the car's goal location
                if car == car_on_ferry and loc == ferry_loc and self._goal_locs.get(car) == loc:
                    return action

        # Priority 2: Board a car that needs moving if ferry is empty and the car is at the ferry's location.
        if is_empty_ferry:
            for action in actions:
                 parts = action.split()
                 if parts[0] == "board":
                     # action is "board car loc"
                     _, car, loc = parts
                     # Check if this car is at the ferry location (loc == ferry_loc)
                     # AND the car is one of the cars not yet at its goal
                     # AND the car is actually at the location specified in the action
                     if loc == ferry_loc and car in cars_not_at_goal and car_current_locs.get(car) == loc:
                         return action # Return the first such board action

        # Priority 3: Sail actions
        # 3a: Sail towards the destination of the car currently on the ferry.
        if car_on_ferry:
             goal_loc_on_ferry = self._goal_locs.get(car_on_ferry)
             # Only attempt to sail if the car on ferry has a defined goal location
             # and the ferry is not already at that goal location.
             if goal_loc_on_ferry and ferry_loc != goal_loc_on_ferry:
                 target_loc = goal_loc_on_ferry
                 for action in actions:
                     parts = action.split()
                     if parts[0] == "sail":
                         # action is "sail from_loc to_loc"
                         _, from_loc, to_loc = parts
                         if from_loc == ferry_loc and to_loc == target_loc:
                              return action # Found targeted sail 3a

        # 3b: If the ferry is empty, sail towards the location of a car that needs to be picked up.
        if is_empty_ferry:
             # Collect potential pickup locations: these are the current locations of cars
             # that are not at their goal, are currently at a location (not on the ferry),
             # and are not already at the ferry's current location.
             pickup_locs = {
                 car_current_locs[car] for car in cars_not_at_goal
                 if car in car_current_locs and car_current_locs[car] != ferry_loc
             }
             if pickup_locs: # If there are cars needing pickup at other locations
                for action in actions:
                    parts = action.split()
                    if parts[0] == "sail":
                        # action is "sail from_loc to_loc"
                        _, from_loc, to_loc = parts
                        if from_loc == ferry_loc and to_loc in pickup_locs:
                             return action # Found targeted sail 3b

        # 3c: Any other sail action. This acts as a fallback for movement if the
        # specific targets (3a, 3b) aren't directly reachable from the current location,
        # or if the problem requires ferry movement for other reasons.
        for action in actions:
            if action.split()[0] == "sail":
                 # Return the first available sail action that wasn't specifically targeted above.
                 return action

        # Fallback: If no preferred action type (debark, board, targeted sail) was found
        # among the applicable actions, return any action from the list.
        # This handles unexpected states or domain variations, assuming that if the goal
        # is not reached, there must be some applicable action that can eventually lead there.
        if actions:
             # Could use random.choice(actions) for non-determinism, but returning
             # the first action is deterministic.
             return actions[0]

        # This point should theoretically not be reached in a solvable problem
        # where the goal is not yet met, as there should be applicable actions.
        return None # Or raise an error
