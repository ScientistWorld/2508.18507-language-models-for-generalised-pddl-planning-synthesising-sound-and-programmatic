### LLM time = 4.958005666732788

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
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        rover_locations = {}
        for atom in atoms:
            if "at " in atom and "lander" not in atom:
                parts = atom.split()
                rover = parts[1]
                location = parts[2]
                rover_locations[rover] = location

        lander_location = None
        for atom in atoms:
            if "at_lander" in atom:
                parts = atom.split()
                lander_location = parts[2]
                break

        uncommunicated_soil = set()
        uncommunicated_rock = set()
        uncommunicated_images = set()

        for goal in unachieved_goals:
            if "communicated_soil_data" in goal:
                uncommunicated_soil.add(goal.split()[1])
            elif "communicated_rock_data" in goal:
                uncommunicated_rock.add(goal.split()[1])
            elif "communicated_image_data" in goal:
                uncommunicated_images.add(goal)

        # Prioritize communication if possible
        for action in actions:
            if "communicate_soil_data" in action:
                parts = action.split()
                rover = parts[1]
                waypoint = parts[3]
                if waypoint in uncommunicated_soil:
                    return action
            elif "communicate_rock_data" in action:
                parts = action.split()
                rover = parts[1]
                waypoint = parts[3]
                if waypoint in uncommunicated_rock:
                    return action
            elif "communicate_image_data" in action:
                parts = action.split()
                rover = parts[1]
                objective = parts[3] + " " + parts[4]
                for goal in uncommunicated_images:
                    if objective in goal:
                        return action

        # Prioritize sampling if possible
        for action in actions:
            if "sample_soil" in action:
                return action
            elif "sample_rock" in action:
                return action

        # Prioritize taking images if possible
        for action in actions:
            if "take_image" in action:
                return action

        # Prioritize calibration if possible
        for action in actions:
            if "calibrate" in action:
                return action

        # If store full, drop
        for action in actions:
            if "drop" in action:
                return action

        # Otherwise, navigate
        for action in actions:
            if "navigate" in action:
                return action

        return random.choice(actions)
