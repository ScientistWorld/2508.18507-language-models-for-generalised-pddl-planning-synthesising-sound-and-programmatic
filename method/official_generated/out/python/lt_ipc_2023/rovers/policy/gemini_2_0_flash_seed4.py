### LLM time = 4.580006122589111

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
        unachieved_goals = self.get_unachieved_goals(state)

        rover_locations = {}
        for atom in atoms:
            if "at " in atom and "lander" not in atom:
                parts = atom.split()
                rover = parts[1]
                waypoint = parts[2]
                rover_locations[rover] = waypoint

        goal_soil_samples = set()
        goal_rock_samples = set()
        goal_images = set()

        for goal in unachieved_goals:
            if "communicated_soil_data" in goal:
                goal_soil_samples.add(goal.split()[1])
            elif "communicated_rock_data" in goal:
                goal_rock_samples.add(goal.split()[1])
            elif "communicated_image_data" in goal:
                goal_images.add(goal)

        for action in actions:
            if "sample_soil" in action:
                rover = action.split()[1]
                waypoint = action.split()[3]
                if waypoint in goal_soil_samples and rover_locations.get(rover) == waypoint:
                    return action
            elif "sample_rock" in action:
                rover = action.split()[1]
                waypoint = action.split()[3]
                if waypoint in goal_rock_samples and rover_locations.get(rover) == waypoint:
                    return action
            elif "take_image" in action:
                rover = action.split()[1]
                waypoint = action.split()[2]
                objective = action.split()[3]
                mode = action.split()[5]
                image_str = f"have_image {rover} {objective} {mode}"
                if image_str in [goal.replace("communicated_", "have_") for goal in goal_images] and rover_locations.get(rover) == waypoint:
                    return action

        for action in actions:
            if "communicate_soil_data" in action or "communicate_rock_data" in action or "communicate_image_data" in action:
                return action
            
        for action in actions:
             if "calibrate" in action:
                return action

        for action in actions:
            if "navigate" in action:
                return action
            
        for action in actions:
            if "drop" in action:
                return action
        
        return random.choice(actions)
