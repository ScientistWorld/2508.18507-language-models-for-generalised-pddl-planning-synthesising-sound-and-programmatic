### LLM time = 199.96590566635132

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

        self.car_goals = {}
        for atom in self._goal_atoms:
            if atom.startswith('at '):
                parts = atom.split()
                self.car_goals[parts[1]] = parts[2]

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        on_car = None
        for atom in atoms:
            if atom.startswith('on '):
                on_car = atom.split()[1]
                break

        if on_car:
            ferry_loc = next(s.split()[1] for s in atoms if s.startswith('at-ferry '))
            goal_loc = self.car_goals[on_car]
            if ferry_loc == goal_loc:
                return f"debark {on_car} {ferry_loc}"
            else:
                return f"sail {ferry_loc} {goal_loc}"
        else:
            ferry_loc = next(s.split()[1] for s in atoms if s.startswith('at-ferry '))
            current_locs = {p.split()[1]: p.split()[2] for p in atoms if p.startswith('at ')}
            unachieved = [car for car in self.car_goals if current_locs.get(car, None) != self.car_goals[car]]

            candidates = [car for car in unachieved if current_locs.get(car) == ferry_loc]
            if candidates:
                return f"board {candidates[0]} {ferry_loc}"
            else:
                target_loc = current_locs.get(unachieved[0], ferry_loc)
                return f"sail {ferry_loc} {target_loc}"
