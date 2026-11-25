### LLM time = 506.33380103111267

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
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        for action in actions:
            parts = action.split()
            if not parts:
                continue
            action_type = parts[0]
            if action_type == 'communicate_image_data' and len(parts) >= 6:
                o, m = parts[3], parts[4]
                if f'communicated_image_data {o} {m}' in unachieved_goals:
                    return action
            elif action_type == 'communicate_soil_data' and len(parts) >= 6:
                p = parts[3]
                if f'communicated_soil_data {p}' in unachieved_goals:
                    return action
            elif action_type == 'communicate_rock_data' and len(parts) >= 6:
                p = parts[3]
                if f'communicated_rock_data {p}' in unachieved_goals:
                    return action

        for action in actions:
            parts = action.split()
            if parts and parts[0] == 'take_image' and len(parts) >= 6:
                r, o, m = parts[0], parts[2], parts[4]
                goal = f'communicated_image_data {o} {m}'
                if goal in unachieved_goals and f'have_image {r} {o} {m}' not in atoms:
                    return action

        for action in actions:
            parts = action.split()
            if parts and parts[0] == 'calibrate' and len(parts) >= 5:
                t = parts[3]
                for goal in unachieved_goals:
                    if goal.startswith('communicated_image_data') and t in goal:
                        return action

        for action in actions:
            parts = action.split()
            if parts and parts[0] == 'sample_soil' and len(parts) >= 4:
                p = parts[3]
                if f'communicated_soil_data {p}' in unachieved_goals:
                    return action
            elif parts and parts[0] == 'sample_rock' and len(parts) >= 4:
                p = parts[3]
                if f'communicated_rock_data {p}' in unachieved_goals:
                    return action

        for action in actions:
            parts = action.split()
            if parts and parts[0] == 'drop' and len(parts) >= 3:
                r, s = parts[0], parts[1]
                if f'full {s}' in atoms:
                    needed = any(f'communicated_soil_data {p.split()[2]}' in unachieved_goals for p in atoms if p.startswith(f'have_soil_analysis {r}')) or any(f'communicated_rock_data {p.split()[2]}' in unachieved_goals for p in atoms if p.startswith(f'have_rock_analysis {r}'))
                    if not needed:
                        return action

        needed_waypoints = set()
        for goal in unachieved_goals:
            if goal.startswith('communicated_soil_data'):
                p = goal.split()[1]
                if f'at_soil_sample {p}' in atoms:
                    needed_waypoints.add(p)
            elif goal.startswith('communicated_rock_data'):
                p = goal.split()[1]
                if f'at_rock_sample {p}' in atoms:
                    needed_waypoints.add(p)
            elif goal.startswith('communicated_image_data'):
                o = goal.split()[1]
                for atom in atoms:
                    if atom.startswith(f'visible_from {o} '):
                        needed_waypoints.add(atom.split()[2])

        for action in actions:
            parts = action.split()
            if parts and parts[0] == 'navigate' and len(parts) >= 4 and parts[3] in needed_waypoints:
                return action

        return random.choice(actions) if actions else ''
