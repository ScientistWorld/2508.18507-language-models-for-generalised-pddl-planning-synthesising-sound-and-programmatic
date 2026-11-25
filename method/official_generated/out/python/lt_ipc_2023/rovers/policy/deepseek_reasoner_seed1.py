### LLM time = 487.3395366668701

import random
from collections import defaultdict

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
        
        self.calibration_target = {}
        self.supports = defaultdict(list)
        self.on_board = defaultdict(list)
        self.store_of = {}
        self.equipped_for = defaultdict(set)
        
        for atom in self._init_atoms:
            parts = atom.split()
            if not parts:
                continue
            if parts[0] == 'calibration_target':
                self.calibration_target[parts[1]] = parts[2]
            elif parts[0] == 'supports':
                self.supports[parts[1]].append(parts[2])
            elif parts[0] == 'on_board':
                self.on_board[parts[2]].append(parts[1])
            elif parts[0] == 'store_of':
                self.store_of[parts[1]] = parts[2]
            elif parts[0].startswith('equipped_for'):
                self.equipped_for[parts[1]].add(parts[0])
                
        self.goal_soil = set()
        self.goal_rock = set()
        self.goal_image = set()
        for atom in self._goal_atoms:
            parts = atom.split()
            if parts[0] == 'communicated_soil_data':
                self.goal_soil.add(parts[1])
            elif parts[0] == 'communicated_rock_data':
                self.goal_rock.add(parts[1])
            elif parts[0] == 'communicated_image_data':
                self.goal_image.add((parts[1], parts[2]))

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        
        # Check communication actions
        for action in actions:
            if action.startswith('communicate_soil_data'):
                parts = action.split()
                if len(parts) >=6 and f"communicated_soil_data {parts[3]}" in unachieved_goals:
                    return action
            elif action.startswith('communicate_rock_data'):
                parts = action.split()
                if len(parts)>=6 and f"communicated_rock_data {parts[3]}" in unachieved_goals:
                    return action
            elif action.startswith('communicate_image_data'):
                parts = action.split()
                if len(parts)>=7 and f"communicated_image_data {parts[3]} {parts[4]}" in unachieved_goals:
                    return action
        
        # Check image capture
        for action in actions:
            if action.startswith('take_image'):
                parts = action.split()
                if len(parts)>=6 and f"communicated_image_data {parts[3]} {parts[5]}" in unachieved_goals:
                    return action
        
        # Check calibration
        for action in actions:
            if action.startswith('calibrate'):
                parts = action.split()
                if len(parts)>=5:
                    cam = parts[2]
                    target = self.calibration_target.get(cam, '')
                    for (obj, mode) in self.goal_image:
                        if obj == target and mode in self.supports.get(cam, []):
                            return action
        
        # Check sampling
        for action in actions:
            if action.startswith('sample_soil'):
                parts = action.split()
                if len(parts)>=4 and f"communicated_soil_data {parts[3]}" in unachieved_goals:
                    return action
            elif action.startswith('sample_rock'):
                parts = action.split()
                if len(parts)>=4 and f"communicated_rock_data {parts[3]}" in unachieved_goals:
                    return action
        
        # Navigate as default
        for action in actions:
            if action.startswith('navigate'):
                return action
        
        return random.choice(actions)
