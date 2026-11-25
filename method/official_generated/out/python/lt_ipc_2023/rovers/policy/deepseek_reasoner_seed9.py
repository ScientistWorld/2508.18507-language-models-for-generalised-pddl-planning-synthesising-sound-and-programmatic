### LLM time = 482.12974643707275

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
        self.lander_waypoint = None
        for atom in self._init_atoms:
            if atom.startswith("at_lander"):
                parts = atom.split()
                self.lander_waypoint = parts[2]
                break

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        for action in actions:
            parts = action.split()
            if parts[0] == 'communicate_soil_data' and f"communicated_soil_data {parts[3]}" in unachieved_goals:
                return action
            if parts[0] == 'communicate_rock_data' and f"communicated_rock_data {parts[3]}" in unachieved_goals:
                return action
            if parts[0] == 'communicate_image_data' and f"communicated_image_data {parts[3]} {parts[4]}" in unachieved_goals:
                return action

        for action in actions:
            parts = action.split()
            if parts[0] == 'sample_soil' and f"communicated_soil_data {parts[3]}" in unachieved_goals:
                return action
            if parts[0] == 'sample_rock' and f"communicated_rock_data {parts[3]}" in unachieved_goals:
                return action

        for action in actions:
            if action.startswith('take_image'):
                parts = action.split()
                if f"communicated_image_data {parts[3]} {parts[4]}" in unachieved_goals:
                    return action

        calibrate_actions = [a for a in actions if a.startswith('calibrate')]
        if calibrate_actions:
            return random.choice(calibrate_actions)

        navigate_actions = []
        for action in actions:
            if action.startswith('navigate'):
                parts = action.split()
                dest = parts[3]
                soil_needed = f"communicated_soil_data {dest}" in unachieved_goals
                rock_needed = f"communicated_rock_data {dest}" in unachieved_goals
                if (f"at_soil_sample {dest}" in atoms and soil_needed) or (f"at_rock_sample {dest}" in atoms and rock_needed):
                    navigate_actions.append(action)
                elif self.lander_waypoint and f"visible {dest} {self.lander_waypoint}" in atoms:
                    navigate_actions.append(action)
        if navigate_actions:
            return random.choice(navigate_actions)

        navigate_actions = [a for a in actions if a.startswith('navigate')]
        if navigate_actions:
            return random.choice(navigate_actions)

        return random.choice(actions)
