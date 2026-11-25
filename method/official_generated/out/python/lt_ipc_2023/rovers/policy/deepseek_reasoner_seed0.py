### LLM time = 568.7859275341034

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
        self._init_atoms = self.get_atoms(task.initial_atoms)
        self._init_values = self.get_values(task.initial_values)
        self._goal_atoms = self.get_atoms(task.goal)

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        for action in actions:
            parts = action.split()
            if not parts:
                continue
            if parts[0] == 'communicate_soil_data' and len(parts) >= 4:
                p = parts[3]
                if f"communicated_soil_data {p}" in unachieved_goals:
                    return action
            elif parts[0] == 'communicate_rock_data' and len(parts) >= 4:
                p = parts[3]
                if f"communicated_rock_data {p}" in unachieved_goals:
                    return action
            elif parts[0] == 'communicate_image_data' and len(parts) >= 5:
                o, m = parts[3], parts[4]
                if f"communicated_image_data {o} {m}" in unachieved_goals:
                    return action

        image_goals = [g for g in unachieved_goals if g.startswith('communicated_image_data')]
        for action in actions:
            parts = action.split()
            if parts[0] == 'take_image' and len(parts) >= 6:
                o, m = parts[3], parts[5]
                if f"communicated_image_data {o} {m}" in unachieved_goals:
                    return action

        if image_goals:
            for action in actions:
                if action.startswith('calibrate'):
                    return action

        for action in actions:
            parts = action.split()
            if parts[0] == 'sample_soil' and len(parts) >= 4:
                rover, p = parts[1], parts[3]
                if (f"communicated_soil_data {p}" in unachieved_goals and 
                    f"have_soil_analysis {rover} {p}" not in atoms):
                    return action
            elif parts[0] == 'sample_rock' and len(parts) >= 4:
                rover, p = parts[1], parts[3]
                if (f"communicated_rock_data {p}" in unachieved_goals and 
                    f"have_rock_analysis {rover} {p}" not in atoms):
                    return action

        sample_goals = any(g.startswith(('communicated_soil_data', 'communicated_rock_data')) 
                          for g in unachieved_goals)
        if sample_goals:
            for action in actions:
                if action.startswith('drop'):
                    return action

        needed_waypoints = set()
        for g in unachieved_goals:
            if g.startswith('communicated_soil_data'):
                needed_waypoints.add(g.split()[1])
            elif g.startswith('communicated_rock_data'):
                needed_waypoints.add(g.split()[1])
            elif g.startswith('communicated_image_data'):
                o = g.split()[1]
                for atom in atoms:
                    if atom.startswith(f"visible_from {o} "):
                        needed_waypoints.add(atom.split()[2])

        for action in actions:
            if action.startswith('navigate') and len(parts) >= 4:
                dest = parts[3]
                if dest in needed_waypoints:
                    return action

        lander_wp = next((a.split()[2] for a in atoms if a.startswith('at_lander')), None)
        if lander_wp:
            for action in actions:
                if action.startswith('navigate') and len(parts) >=4 and parts[3] == lander_wp:
                    return action

        return actions[0] if actions else ""
