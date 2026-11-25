### LLM time = 503.25332283973694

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
        self._init_atoms = self.get_atoms(task.init_atoms)
        self._goal_atoms = self.get_atoms(task.goal_atoms)
        
        self.lander_waypoint = None
        self.visible = {}
        for atom in self._init_atoms:
            if atom.startswith("at_lander"):
                self.lander_waypoint = atom.split()[2]
            elif atom.startswith("visible"):
                parts = atom.split()
                w1, w2 = parts[1], parts[2]
                self.visible.setdefault(w1, set()).add(w2)
        
        self.comm_soil = set()
        self.comm_rock = set()
        self.comm_image = set()
        for atom in self._goal_atoms:
            if atom.startswith("communicated_soil_data"):
                self.comm_soil.add(atom.split()[1])
            elif atom.startswith("communicated_rock_data"):
                self.comm_rock.add(atom.split()[1])
            elif atom.startswith("communicated_image_data"):
                parts = atom.split()
                self.comm_image.add((parts[1], parts[2]))
        
        self.visible_from_lander = self.visible.get(self.lander_waypoint, set()) if self.lander_waypoint else set()

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved = self.get_unachieved_goals(state)
        
        us = {g.split()[1] for g in unachieved if g.startswith("communicated_soil_data")}
        ur = {g.split()[1] for g in unachieved if g.startswith("communicated_rock_data")}
        ui = {(g.split()[1], g.split()[2]) for g in unachieved if g.startswith("communicated_image_data")}

        for action in actions:
            act = action.split()
            if act[0] == 'communicate_soil_data' and act[3] in us:
                return action
            elif act[0] == 'communicate_rock_data' and act[3] in ur:
                return action
            elif act[0] == 'communicate_image_data' and (act[3], act[4]) in ui:
                return action

        for action in actions:
            act = action.split()
            if act[0] == 'sample_soil' and act[3] in us:
                return action
            elif act[0] == 'sample_rock' and act[3] in ur:
                return action

        for action in actions:
            act = action.split()
            if act[0] == 'take_image' and (act[3], act[4]) in ui:
                return action

        for action in actions:
            act = action.split()
            if act[0] == 'calibrate' and any(obj == act[3] for (obj, _) in ui):
                return action

        sample_dests = set()
        for p in us:
            if f"at_soil_sample {p}" in atoms:
                sample_dests.add(p)
        for p in ur:
            if f"at_rock_sample {p}" in atoms:
                sample_dests.add(p)
        for action in actions:
            act = action.split()
            if act[0] == 'navigate' and act[3] in sample_dests:
                return action

        for action in actions:
            act = action.split()
            if act[0] == 'navigate' and act[3] in self.visible_from_lander:
                return action

        for action in actions:
            if action.startswith('drop'):
                return action

        return random.choice(actions) if actions else None
