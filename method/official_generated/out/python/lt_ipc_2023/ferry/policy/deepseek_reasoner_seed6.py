### LLM time = 282.2523102760315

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
        self.goal_map = {}
        for atom in self._goal_atoms:
            if atom.startswith('at '):
                parts = atom.split()
                self.goal_map[parts[1]] = parts[2]

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        if 'empty-ferry' not in atoms:
            for atom in atoms:
                if atom.startswith('on '):
                    car = atom.split()[1]
                    goal_loc = self.goal_map.get(car)
                    if goal_loc:
                        ferry_loc = next(a.split()[1] for a in atoms if a.startswith('at-ferry '))
                        if ferry_loc != goal_loc:
                            sail_action = f"sail {ferry_loc} {goal_loc}"
                            if sail_action in actions:
                                return sail_action
                        else:
                            debark_action = f"debark {car} {goal_loc}"
                            if debark_action in actions:
                                return debark_action
            return random.choice(actions)
        else:
            ferry_loc = next(a.split()[1] for a in atoms if a.startswith('at-ferry '))
            for atom in unachieved_goals:
                if atom.startswith('at '):
                    parts = atom.split()
                    car, goal = parts[1], parts[2]
                    current_loc = next((a.split()[2] for a in atoms if a.startswith(f"at {car} ")), None)
                    if not current_loc or current_loc == goal:
                        continue
                    if ferry_loc != current_loc:
                        sail_action = f"sail {ferry_loc} {current_loc}"
                        if sail_action in actions:
                            return sail_action
                    else:
                        board_action = f"board {car} {current_loc}"
                        if board_action in actions:
                            return board_action
            return actions[0] if actions else ""
