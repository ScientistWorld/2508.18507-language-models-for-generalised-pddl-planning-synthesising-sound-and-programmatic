### LLM time = 230.49964451789856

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

        ferry_loc = next((a.split()[1] for a in atoms if a.startswith("at-ferry ")), None)
        on_cars = [a.split()[1] for a in atoms if a.startswith("on ")]
        current_car_locs = {p[1]: p[2] for a in atoms if a.startswith("at ") for p in [a.split()]}
        goal_dict = {a.split()[1]: a.split()[2] for a in unachieved_goals if a.startswith("at ")}

        if on_cars:
            car = on_cars[0]
            target = goal_dict.get(car, "")
            if ferry_loc == target:
                debark = f"debark {car} {ferry_loc}"
                if debark in actions:
                    return debark
            else:
                sail = f"sail {ferry_loc} {target}"
                if sail in actions:
                    return sail
        else:
            candidates = [car for car, gloc in goal_dict.items()
                        if current_car_locs.get(car, "") == ferry_loc
                        and current_car_locs.get(car) != gloc]
            if candidates:
                car = candidates[0]
                board = f"board {car} {ferry_loc}"
                if board in actions:
                    return board
            for car, gloc in goal_dict.items():
                cloc = current_car_locs.get(car, "")
                if cloc != gloc and cloc != ferry_loc:
                    sail = f"sail {ferry_loc} {cloc}"
                    if sail in actions:
                        return sail

        return random.choice(actions)
