### LLM time = 4.997250318527222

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

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        # Helper function to check if an action achieves a goal
        def achieves_goal(action: str, goals: Atoms) -> bool:
            action_name = action.split()[0]
            if action_name == "communicate_image_data":
                _, r, l, o, m, x, y = action.split()
                goal_str = f"communicated_image_data {o} {m}"
                return goal_str in goals
            elif action_name == "communicate_soil_data":
                _, r, l, p, x, y = action.split()
                goal_str = f"communicated_soil_data {p}"
                return goal_str in goals
            elif action_name == "communicate_rock_data":
                _, r, l, p, x, y = action.split()
                goal_str = f"communicated_rock_data {p}"
                return goal_str in goals
            return False

        # Prioritize actions that directly achieve a goal
        goal_achieving_actions = [
            action for action in actions if achieves_goal(action, unachieved_goals)
        ]
        if goal_achieving_actions:
            return random.choice(goal_achieving_actions)

        # If no actions achieve the goal directly, consider other actions
        # Prioritize sampling actions if possible
        sample_soil_actions = [action for action in actions if "sample_soil" in action]
        if sample_soil_actions:
            return random.choice(sample_soil_actions)

        sample_rock_actions = [action for action in actions if "sample_rock" in action]
        if sample_rock_actions:
            return random.choice(sample_rock_actions)

        # Then, prioritize taking images
        take_image_actions = [action for action in actions if "take_image" in action]
        if take_image_actions:
            return random.choice(take_image_actions)

        # Then, prioritize calibration
        calibrate_actions = [action for action in actions if "calibrate" in action]
        if calibrate_actions:
            return random.choice(calibrate_actions)

        # Prioritize navigation if no other actions are applicable
        navigate_actions = [action for action in actions if "navigate" in action]
        if navigate_actions:
            return random.choice(navigate_actions)

        # If all else fails, choose a random action
        return random.choice(actions) if actions else None
