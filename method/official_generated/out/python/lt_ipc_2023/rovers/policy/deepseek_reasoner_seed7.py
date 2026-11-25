### LLM time = 423.70592212677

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
        
        communicate_actions = [a for a in actions if a.startswith("communicate_")]
        sample_actions = [a for a in actions if a.startswith("sample_soil") or a.startswith("sample_rock")]
        image_actions = [a for a in actions if a.startswith("take_image")]
        calibrate_actions = [a for a in actions if a.startswith("calibrate")]
        navigate_actions = [a for a in actions if a.startswith("navigate")]
        
        for action in communicate_actions:
            parts = action.split()
            if parts[0] == "communicate_soil_data":
                waypoint = parts[3]
                if f"communicated_soil_data {waypoint}" in unachieved_goals:
                    return action
            elif parts[0] == "communicate_rock_data":
                waypoint = parts[3]
                if f"communicated_rock_data {waypoint}" in unachieved_goals:
                    return action
            elif parts[0] == "communicate_image_data":
                obj, mode = parts[3], parts[4]
                if f"communicated_image_data {obj} {mode}" in unachieved_goals:
                    return action
        
        for action in sample_actions:
            parts = action.split()
            waypoint = parts[3]
            if ((parts[0] == "sample_soil" and f"communicated_soil_data {waypoint}" in unachieved_goals) or
                (parts[0] == "sample_rock" and f"communicated_rock_data {waypoint}" in unachieved_goals)):
                return action
        if sample_actions:
            return sample_actions[0]
        
        if image_actions:
            return image_actions[0]
        
        if calibrate_actions:
            return calibrate_actions[0]
        
        if navigate_actions:
            return navigate_actions[0]
        
        return random.choice(actions)
