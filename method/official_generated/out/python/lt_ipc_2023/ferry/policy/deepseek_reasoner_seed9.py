### LLM time = 258.04386138916016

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
        current_ferry_loc = next(a.split()[1] for a in atoms if a.startswith('at-ferry '))

        if 'empty-ferry' not in atoms:
            on_car = next(a.split()[1] for a in atoms if a.startswith('on '))
            goal_loc = next((g.split()[2] for g in unachieved_goals if g.startswith(f'at {on_car} ')), None)
            if goal_loc != current_ferry_loc:
                sail_action = f'sail {current_ferry_loc} {goal_loc}'
                if sail_action in actions:
                    return sail_action
            else:
                debark_action = f'debark {on_car} {current_ferry_loc}'
                return debark_action
        else:
            for atom in atoms:
                if atom.startswith('at '):
                    car, loc = atom.split()[1], atom.split()[2]
                    if loc == current_ferry_loc:
                        goal_atom = next((g for g in unachieved_goals if g.startswith(f'at {car} ')), None)
                        if goal_atom and goal_atom.split()[2] != current_ferry_loc:
                            board_action = f'board {car} {current_ferry_loc}'
                            if board_action in actions:
                                return board_action
            target_locs = set()
            for goal in unachieved_goals:
                if goal.startswith('at '):
                    car = goal.split()[1]
                    current_at = next((a for a in atoms if a.startswith(f'at {car} ')), '')
                    current_loc = current_at.split()[2] if current_at else ''
                    if current_loc and current_loc != goal.split()[2]:
                        target_locs.add(current_loc)
            for loc in target_locs:
                sail_action = f'sail {current_ferry_loc} {loc}'
                if sail_action in actions:
                    return sail_action
        return random.choice(actions) if actions else ''
