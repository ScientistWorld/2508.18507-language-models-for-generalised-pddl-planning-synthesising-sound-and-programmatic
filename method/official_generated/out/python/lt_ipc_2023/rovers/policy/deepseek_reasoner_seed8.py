### LLM time = 440.79341650009155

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
            if atom.startswith("at_lander "):
                self.lander_waypoint = atom.split()[2]
                break
        
        self.calibration_targets = {}
        for atom in self._init_atoms:
            if atom.startswith("calibration_target "):
                parts = atom.split()
                self.calibration_targets[parts[1]] = parts[2]

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        
        for action in actions:
            if action.startswith("communicate_soil_data "):
                p = action.split()[3]
                if f"communicated_soil_data {p}" in unachieved_goals:
                    return action
            elif action.startswith("communicate_rock_data "):
                p = action.split()[3]
                if f"communicated_rock_data {p}" in unachieved_goals:
                    return action
            elif action.startswith("communicate_image_data "):
                parts = action.split()
                if f"communicated_image_data {parts[3]} {parts[4]}" in unachieved_goals:
                    return action
        
        for action in actions:
            if "sample_soil" in action and f"communicated_soil_data {action.split()[3]}" in unachieved_goals:
                return action
            elif "sample_rock" in action and f"communicated_rock_data {action.split()[3]}" in unachieved_goals:
                return action
        
        for action in actions:
            if action.startswith("take_image "):
                parts = action.split()
                if f"communicated_image_data {parts[3]} {parts[5]}" in unachieved_goals:
                    return action
        
        for action in actions:
            if action.startswith("calibrate "):
                cam = action.split()[2]
                if any(g.startswith(f"communicated_image_data {self.calibration_targets[cam]} ") for g in unachieved_goals):
                    return action
        
        sample_wps = {atom.split()[1] for atom in atoms if "at_soil_sample" in atom or "at_rock_sample" in atom}
        image_wps = {atom.split()[2] for atom in atoms if "visible_from" in atom and 
                    any(g.split()[1] == atom.split()[1] for g in unachieved_goals if "communicated_image_data" in g)}
        
        for action in actions:
            if action.startswith("navigate ") and (action.split()[3] in sample_wps or 
                                                 action.split()[3] == self.lander_waypoint or 
                                                 action.split()[3] in image_wps):
                return action
        
        navigate_actions = [a for a in actions if a.startswith("navigate ")]
        if navigate_actions:
            return random.choice(navigate_actions)
        
        return random.choice(actions) if actions else ""
