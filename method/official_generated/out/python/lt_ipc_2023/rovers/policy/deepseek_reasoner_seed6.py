### LLM time = 301.66238951683044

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
        unachieved_goals = self.get_unachieved_goals(state)

        for action in actions:
            parts = action.split()
            if not parts:
                continue
            action_type = parts[0]
            if action_type == 'communicate_soil_data' and len(parts) >= 5:
                wp = parts[3]
                if f'communicated_soil_data {wp}' in unachieved_goals:
                    return action
            elif action_type == 'communicate_rock_data' and len(parts) >= 5:
                wp = parts[3]
                if f'communicated_rock_data {wp}' in unachieved_goals:
                    return action
            elif action_type == 'communicate_image_data' and len(parts) >= 6:
                obj, mode = parts[3], parts[4]
                if f'communicated_image_data {obj} {mode}' in unachieved_goals:
                    return action

        for action in actions:
            parts = action.split()
            if not parts:
                continue
            action_type = parts[0]
            if action_type == 'sample_soil' and len(parts) >= 4:
                wp = parts[3]
                if f'communicated_soil_data {wp}' in unachieved_goals:
                    return action
            elif action_type == 'sample_rock' and len(parts) >= 4:
                wp = parts[3]
                if f'communicated_rock_data {wp}' in unachieved_goals:
                    return action

        for action in actions:
            parts = action.split()
            if parts and parts[0] == 'take_image' and len(parts) >= 5:
                obj, mode = parts[3], parts[4]
                if f'communicated_image_data {obj} {mode}' in unachieved_goals:
                    return action

        for action in actions:
            parts = action.split()
            if parts and parts[0] == 'calibrate' and len(parts) >= 5:
                obj = parts[3]
                for goal in unachieved_goals:
                    if goal.startswith(f'communicated_image_data {obj} '):
                        return action

        navigate_actions = [a for a in actions if a.startswith('navigate')]
        if navigate_actions:
            for action in navigate_actions:
                parts = action.split()
                dest = parts[3] if len(parts) >= 4 else None
                if dest and any(dest in goal for goal in unachieved_goals):
                    return action
            return random.choice(navigate_actions)

        return random.choice(actions) if actions else ''
