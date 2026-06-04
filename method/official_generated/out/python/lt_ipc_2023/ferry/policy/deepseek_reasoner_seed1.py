### LLM time = 222.92732620239258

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
            if atom.startswith("at "):
                _, car, loc = atom.split()
                self.car_goals[car] = loc

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved = self.get_unachieved_goals(state)

        ferry_loc = next(a.split()[1] for a in atoms if a.startswith("at-ferry "))
        on_car = next((a.split()[1] for a in atoms if a.startswith("on ")), None)
        car_locs = {a.split()[1]: a.split()[2] for a in atoms if a.startswith("at ")}

        if on_car:
            goal_loc = self.car_goals.get(on_car, "")
            if ferry_loc == goal_loc:
                debark = f"debark {on_car} {ferry_loc}"
                return debark if debark in actions else random.choice(actions)
            else:
                sail = f"sail {ferry_loc} {goal_loc}"
                return sail if sail in actions else random.choice([a for a in actions if a.startswith("sail")] + actions)
        else:
            for car in self.car_goals:
                if car_locs.get(car, "") == ferry_loc and car in unachieved:
                    board = f"board {car} {ferry_loc}"
                    if board in actions:
                        return board
            for car in self.car_goals:
                target = car_locs.get(car, "")
                if target != self.car_goals[car] and target != ferry_loc:
                    sail = f"sail {ferry_loc} {target}"
                    if sail in actions:
                        return sail
            return random.choice([a for a in actions if a.startswith("sail")] + actions)
