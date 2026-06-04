### LLM time = 7.9626007080078125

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
        """A policy for the Ferry domain.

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

        # An atom has the form "predicate arg1 ... argn". There are not brackets in constrast to PDDL.
        # A function has the form "function arg1 ... argn" and a float value.
        # An action has the form "action arg1 ... argn".
        # For example, the atom (at car loc) is represented as "at car loc".
        # For example, the action (sail loc1 loc2) is represented as "sail loc1 loc2".

        # Helper function to parse actions
        def parse_action(action_str):
            return action_str.split()

        # Helper function to check if the ferry is at a location
        def ferry_at(loc):
            return f"at-ferry {loc}" in atoms

        # Helper function to get the current location of the ferry
        def get_ferry_location():
            for atom in atoms:
                if "at-ferry" in atom:
                    return atom.split()[1]
            return None

        # Helper function to check if a car is at a location
        def car_at(car, loc):
            return f"at {car} {loc}" in atoms

        # Helper function to check if a car is on the ferry
        def car_on(car):
            return f"on {car}" in atoms

        # Helper function to get the location of a car from the goal
        def get_goal_location(car):
            for goal in self._goal_atoms:
                if "at" in goal and car in goal:
                    return goal.split()[2]
            return None

        # Prioritize boarding and debarking actions to move cars closer to their goals
        board_actions = [action for action in actions if "board" in action]
        debark_actions = [action for action in actions if "debark" in action]
        sail_actions = [action for action in actions if "sail" in action]

        if board_actions:
            # Prioritize boarding cars that are at the current ferry location and need to go elsewhere
            ferry_loc = get_ferry_location()
            for action in board_actions:
                _, car, loc = parse_action(action)
                if loc == ferry_loc:
                    goal_loc = get_goal_location(car)
                    if goal_loc and goal_loc != loc:
                        return action
            return random.choice(board_actions)  # If no prioritized car found, board a random one

        if debark_actions:
            # Prioritize debarking cars that are at their goal location
            ferry_loc = get_ferry_location()
            for action in debark_actions:
                _, car, loc = parse_action(action)
                goal_loc = get_goal_location(car)
                if loc == goal_loc and loc == ferry_loc:
                    return action
            return random.choice(debark_actions)  # If no prioritized car found, debark a random one

        # If no boarding or debarking is possible, try sailing to a location where cars need to be
        if sail_actions:
            # Find a location where a car needs to be
            cars_to_move = set()
            for goal in unachieved_goals:
                if "at" in goal:
                    cars_to_move.add(goal.split()[1])

            destinations = set()
            for car in cars_to_move:
                dest_loc = get_goal_location(car)
                destinations.add(dest_loc)

            current_location = get_ferry_location()
            possible_sails = [action for action in sail_actions if action.split()[2] in destinations]
            if len(possible_sails) > 0:
                return random.choice(possible_sails)

            # If no destinations available, just sail anywhere
            return random.choice(sail_actions)

        return None
