### LLM time = 53.429624795913696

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

        # self._init_atoms: Atoms # Available from TaskHelper
        # self._init_values: Values # Available from TaskHelper
        # self._goal_atoms: Atoms # Available from TaskHelper

    def select(self, state: State, actions: list[str]) -> str:
        """A domain-dependent policy for the Ferry domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: a selected action represented by a string "action arg1 ... argn".
        """
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values - not used in this domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms

        # --- Extract relevant information from the state ---
        ferry_loc = None
        car_on_ferry = None
        car_current_loc = {} # {car: loc}
        empty_ferry = False

        for atom in atoms:
            parts = atom.split()
            if parts[0] == "at-ferry":
                # "at-ferry loc"
                ferry_loc = parts[1]
            elif parts[0] == "on":
                # "on car"
                car_on_ferry = parts[1]
            elif parts[0] == "at":
                # "at car loc"
                car, loc = parts[1], parts[2]
                car_current_loc[car] = loc
            elif parts[0] == "empty-ferry":
                empty_ferry = True

        # --- Extract relevant information from goals ---
        # Map car to its goal location if it's an unachieved goal at atom level
        car_goal_loc = {} # {car: goal_loc}
        for atom in unachieved_goals:
            parts = atom.split()
            if parts[0] == "at":
                # "at car goal_loc"
                car, goal_loc = parts[1], parts[2]
                car_goal_loc[car] = goal_loc

        # --- Filter applicable actions by type ---
        board_actions = []
        debark_actions = []
        sail_actions = []

        for action_str in actions:
            parts = action_str.split()
            action_name = parts[0]
            if action_name == "board":
                board_actions.append(action_str)
            elif action_name == "debark":
                debark_actions.append(action_str)
            elif action_name == "sail":
                sail_actions.append(action_str)

        # --- Policy Logic: Prioritize actions ---

        # 1. Prioritize Debark: Drop off a car if it's on the ferry and at its goal location
        # The debark action is "debark car loc". 'loc' must be the current ferry location.
        # Check if 'loc' is the goal location for 'car'.
        for action_str in debark_actions:
            # debark car loc
            _, car, loc = action_str.split()
            # Is this car an unachieved goal car, and is this location its goal?
            if car in car_goal_loc and car_goal_loc[car] == loc:
                return action_str

        # 2. Prioritize Board: Board a car if the ferry is empty and the car is at the ferry location and needs to move
        # The board action is "board car loc". 'loc' must be the current ferry location.
        # Check if 'car' is an unachieved goal car and its current location is not its goal.
        # (The check `car_current_loc.get(car) == loc` is implicitly true if 'board car loc' is applicable).
        for action_str in board_actions:
            # board car loc
            _, car, loc = action_str.split()
            # Is this car an unachieved goal car?
            # And is its current location (which is `loc` in the action) NOT its goal?
            if car in car_goal_loc and car_goal_loc[car] != loc:
                 return action_str
            # A simpler check: Is this car an unachieved goal car currently at the ferry?
            # If we can board an unachieved car, it's usually a good step.
            # Check if the car is in the list of unachieved goal cars that are currently at the ferry location.
            # car_current_loc.get(car) == loc is guaranteed by action applicability.
            if car in car_goal_loc:
                return action_str


        # 3. Prioritize Sail (with car): If a car is on the ferry, sail towards its goal location.
        if car_on_ferry is not None and car_on_ferry in car_goal_loc:
            goal_for_on_ferry = car_goal_loc[car_on_ferry]
            for action_str in sail_actions:
                # sail from to
                _, from_loc, to_loc = action_str.split()
                if to_loc == goal_for_on_ferry:
                    return action_str

        # 4. Prioritize Sail (empty ferry): If ferry is empty, sail to a location where an unachieved goal car is waiting to be picked up.
        if empty_ferry:
             pickup_locs = set()
             # Find locations of unachieved goal cars that are not yet at their goal
             for car, goal_loc in car_goal_loc.items():
                 current_loc = car_current_loc.get(car)
                 # If the car is at a location and needs to move from there
                 if current_loc is not None and current_loc != goal_loc:
                     pickup_locs.add(current_loc)

             # Sail to any identified pickup location
             for action_str in sail_actions:
                 # sail from to
                 _, from_loc, to_loc = action_str.split()
                 if to_loc in pickup_locs:
                     return action_str

        # 5. Fallback Sail: If no specific sail target was found, sail to any location relevant to an unachieved goal.
        # Relevant locations are either goal locations or current locations of unachieved goal cars.
        relevant_locs = set(car_goal_loc.values()) # Add all goal locations
        for car in car_goal_loc:
             current_loc = car_current_loc.get(car)
             if current_loc is not None:
                  relevant_locs.add(current_loc) # Add current locations of unachieved cars

        # Remove the current ferry location from relevant locations (cannot sail to current loc)
        if ferry_loc in relevant_locs:
            relevant_locs.remove(ferry_loc)

        for action_str in sail_actions:
             # sail from to
             _, from_loc, to_loc = action_str.split()
             if to_loc in relevant_locs:
                 return action_str

        # 6. If no prioritized action is found, try any available sail action as a general progress step.
        if sail_actions:
             # A random choice might help explore if multiple non-prioritized sails are possible.
             return random.choice(sail_actions)

        # 7. As a last resort, return the first available action. This case should be rare
        # in solvable problems unless the state is the goal or a dead end not covered by logic.
        if actions:
             return actions[0]

        # Should theoretically not reach here in a non-goal state with applicable actions
        # If no actions are applicable, the planner would typically stop or declare failure.
        # Returning an empty string is not a valid action. Let's assume `actions` is non-empty
        # if the state is not the goal.
        # If we reach here, it means no action matched any heuristic, but actions exist.
        # This fallback should ideally not be needed with a comprehensive simple strategy.
        # If it is needed, returning *any* action might break things.
        # Let's re-evaluate the fallbacks. Prioritized sails cover moving towards relevant spots.
        # If relevant_locs is empty, it means all unachieved goal cars are either on the ferry
        # (covered by step 3) or already at their goals (unachieved_goals is wrong?) or
        # there are no unachieved goals (state is goal).
        # So, if we reach here and actions exist, it means:
        # - No debark at goal is possible.
        # - No board of an unachieved car is possible.
        # - If car on ferry, cannot sail to its goal.
        # - If empty, cannot sail to a pickup spot.
        # - Cannot sail to any relevant location.
        # - Yet, sail actions exist. These must be sails to irrelevant locations.
        # In this specific case, just picking any sail might be the only way to make progress.
        # Let's keep the random sail fallback.

        # If even random sail is not applicable (no sail actions), then only board/debark
        # actions remain that were not prioritized. This state seems problematic.
        # Returning the first action is the least opinionated fallback.

        # The problem statement implies a simple strategy exists. The prioritized actions
        # cover the main flow of moving cars. The sail fallbacks cover getting the ferry
        # to a useful location. If none of these apply, perhaps the state is weird or the policy needs refinement.
        # For now, random sail is the most likely next useful step if specific sails fail.
        # If no sails, any action is the last resort.
        # Let's rely on the prioritized steps and the random sail fallback.
        # If no actions are applicable, the framework should handle it.

        # If we reached here, it means actions is not empty (otherwise we wouldn't be called?)
        # and none of our heuristics matched. The random sail is the best general fallback.
        # If sail_actions is empty, something is wrong with the state/actions or policy logic.
        # Let's assume if actions is not empty, sail_actions is not empty unless state is goal
        # or all cars are on ferry.
        # Re-evaluating the last fallback: If sail actions exist, and no specific sail was chosen,
        # pick any sail. If no sail actions exist, pick any remaining (non-prioritized board/debark - which shouldn't be good).
        # The initial fallback to `actions[0]` is probably the safest if `sail_actions` is empty but `actions` isn't.

        # Final simplified fallback: If none of the specific logical steps yield an action,
        # return the first applicable action. This prevents the policy from crashing
        # and allows the planner to potentially find a path even if the policy is weak
        # in some states.

        if actions:
             return actions[0]

        # This should only be reached if actions list is empty, which usually means goal or dead end.
        return "" # Indicate no action chosen (framework should handle this)
