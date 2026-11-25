### LLM time = 5.509507417678833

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

        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms

    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the rover domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            tuple[str, tuple[str]]: a selected action represented by a tuple of the action name
                and a tuple of the action arguments.
        """
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        # Prioritize actions that directly achieve goal predicates
        for action in actions:
            if self.achieves_goal(action, unachieved_goals):
                return action

        # If no action directly achieves a goal, prioritize sampling actions
        sample_soil_actions = [action for action in actions if "sample_soil" in action]
        if sample_soil_actions:
            return random.choice(sample_soil_actions)

        sample_rock_actions = [action for action in actions if "sample_rock" in action]
        if sample_rock_actions:
            return random.choice(sample_rock_actions)

        # Prioritize calibrate actions
        calibrate_actions = [action for action in actions if "calibrate" in action]
        if calibrate_actions:
            return random.choice(calibrate_actions)

        # Then take image actions
        take_image_actions = [action for action in actions if "take_image" in action]
        if take_image_actions:
            return random.choice(take_image_actions)
        
        # Prioritize communicate actions if possible
        communicate_actions = [action for action in actions if "communicate_" in action]
        if communicate_actions:
            return random.choice(communicate_actions)

        # If no sampling action is available, prioritize navigation
        navigate_actions = [action for action in actions if "navigate" in action]
        if navigate_actions:
            return random.choice(navigate_actions)

        # If no other actions are available, drop
        drop_actions = [action for action in actions if "drop" in action]
        if drop_actions:
            return random.choice(drop_actions)

        # If all else fails, return a random action
        return random.choice(actions)

    def achieves_goal(self, action: str, unachieved_goals: Atoms) -> bool:
        """Checks if an action achieves any of the unachieved goals."""
        if "communicate_" in action:
            if "communicate_soil_data" in action:
                _, r, l, p, x, y = action.split()
                goal_str = f"communicated_soil_data {p}"
                return goal_str in unachieved_goals
            elif "communicate_rock_data" in action:
                _, r, l, p, x, y = action.split()
                goal_str = f"communicated_rock_data {p}"
                return goal_str in unachieved_goals
            elif "communicate_image_data" in action:
                _, r, l, o, m, x, y = action.split()
                goal_str = f"communicated_image_data {o} {m}"
                return goal_str in unachieved_goals
        return False
