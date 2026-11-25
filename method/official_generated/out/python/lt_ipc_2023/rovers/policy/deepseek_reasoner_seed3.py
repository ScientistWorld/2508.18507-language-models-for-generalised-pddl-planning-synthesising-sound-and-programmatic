### LLM time = 397.12288784980774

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
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        # Prioritize communication actions for unachieved goals
        comm_actions = []
        for action in actions:
            parts = action.split()
            if parts[0] == "communicate_soil_data":
                p = parts[3]
                if f"communicated_soil_data {p}" in unachieved_goals:
                    comm_actions.append(action)
            elif parts[0] == "communicate_rock_data":
                p = parts[3]
                if f"communicated_rock_data {p}" in unachieved_goals:
                    comm_actions.append(action)
            elif parts[0] == "communicate_image_data":
                o, m = parts[3], parts[4]
                if f"communicated_image_data {o} {m}" in unachieved_goals:
                    comm_actions.append(action)
        if comm_actions:
            return comm_actions[0]

        # Check sample actions for needed goals
        sample_actions = []
        for action in actions:
            parts = action.split()
            if parts[0] == "sample_soil":
                p = parts[3]
                if (f"communicated_soil_data {p}" in unachieved_goals and 
                    f"at_soil_sample {p}" in atoms):
                    sample_actions.append(action)
            elif parts[0] == "sample_rock":
                p = parts[3]
                if (f"communicated_rock_data {p}" in unachieved_goals and 
                    f"at_rock_sample {p}" in atoms):
                    sample_actions.append(action)
        if sample_actions:
            return sample_actions[0]

        # Check imaging actions for unachieved goals
        image_actions = []
        for action in actions:
            if action.startswith("take_image"):
                parts = action.split()
                o, m = parts[3], parts[4]
                if f"communicated_image_data {o} {m}" in unachieved_goals:
                    image_actions.append(action)
        if image_actions:
            return image_actions[0]

        # Check calibration actions
        calibrate_actions = [a for a in actions if a.startswith("calibrate")]
        if calibrate_actions:
            return calibrate_actions[0]

        # Navigate to target waypoints
        target_waypoints = set()
        # Add sample waypoints
        for goal in unachieved_goals:
            if goal.startswith("communicated_soil_data"):
                p = goal.split()[1]
                if f"at_soil_sample {p}" in atoms:
                    target_waypoints.add(p)
            elif goal.startswith("communicated_rock_data"):
                p = goal.split()[1]
                if f"at_rock_sample {p}" in atoms:
                    target_waypoints.add(p)
        # Add imaging waypoints
        for atom in atoms:
            if atom.startswith("visible_from"):
                parts = atom.split()
                o, wp = parts[1], parts[2]
                for goal in unachieved_goals:
                    if goal.startswith("communicated_image_data") and goal.split()[1] == o:
                        target_waypoints.add(wp)

        navigate_actions = []
        for action in actions:
            if action.startswith("navigate"):
                to_wp = action.split()[3]
                if to_wp in target_waypoints:
                    navigate_actions.append(action)
        if navigate_actions:
            return navigate_actions[0]

        # Fallback to any navigate or random action
        navigate_all = [a for a in actions if a.startswith("navigate")]
        if navigate_all:
            return navigate_all[0]
        return random.choice(actions) if actions else ""
