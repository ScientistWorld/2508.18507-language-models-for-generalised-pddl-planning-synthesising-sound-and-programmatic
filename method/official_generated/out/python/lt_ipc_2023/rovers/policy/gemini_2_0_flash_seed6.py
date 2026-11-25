### LLM time = 6.137938022613525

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
        atoms = self.get_atoms(state.atoms)
        # values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        # Helper function to check if a rover has communicated all data from a waypoint
        def all_data_communicated(waypoint):
            return f"communicated_soil_data {waypoint}" in atoms and \
                   f"communicated_rock_data {waypoint}" in atoms

        # Helper function to check if a rover has communicated all images from an objective
        def all_images_communicated(objective):
            modes = ["colour", "high_res", "low_res"]  # Assuming these are the only modes
            return all(f"communicated_image_data {objective} {mode}" in atoms for mode in modes)

        # Prioritize communicate actions if there are uncommunicated data
        communicate_actions = [a for a in actions if "communicate_" in a]
        if communicate_actions:
            for action in communicate_actions:
                if "communicate_soil_data" in action:
                    _, rover, lander, waypoint, rover_loc, lander_loc = action.split()
                    if f"have_soil_analysis {rover} {waypoint}" in atoms and f"communicated_soil_data {waypoint}" not in atoms:
                        return action
                elif "communicate_rock_data" in action:
                    _, rover, lander, waypoint, rover_loc, lander_loc = action.split()
                    if f"have_rock_analysis {rover} {waypoint}" in atoms and f"communicated_rock_data {waypoint}" not in atoms:
                        return action
                elif "communicate_image_data" in action:
                    _, rover, lander, objective, mode, rover_loc, lander_loc = action.split()
                    if f"have_image {rover} {objective} {mode}" in atoms and f"communicated_image_data {objective} {mode}" not in atoms:
                        return action

        # Prioritize taking images
        take_image_actions = [a for a in actions if "take_image" in a]
        if take_image_actions:
            for action in take_image_actions:
                _, rover, waypoint, objective, camera, mode = action.split()
                if any(goal in f"have_image {rover} {objective} {m}" for m in ["colour", "high_res", "low_res"] for goal in unachieved_goals):
                    return action
            return random.choice(take_image_actions)

        # Prioritize calibrating cameras
        calibrate_actions = [a for a in actions if "calibrate" in a]
        if calibrate_actions:
            return random.choice(calibrate_actions)

        # Prioritize sampling
        sample_soil_actions = [a for a in actions if "sample_soil" in a]
        if sample_soil_actions:
            return random.choice(sample_soil_actions)

        sample_rock_actions = [a for a in actions if "sample_rock" in a]
        if sample_rock_actions:
            return random.choice(sample_rock_actions)

        # If no other actions are applicable, navigate
        navigate_actions = [a for a in actions if "navigate" in a]
        if navigate_actions:
            return random.choice(navigate_actions)

        # If no actions are applicable, return None
        return random.choice(actions)
