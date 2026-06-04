### LLM time = 307.4562520980835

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
        self.goal_dict = {}
        for atom in self._goal_atoms:
            if atom.startswith('at '):
                parts = atom.split()
                self.goal_dict[parts[1]] = parts[2]

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        ferry_loc = next(a.split()[1] for a in atoms if a.startswith('at-ferry '))
        empty_ferry = 'empty-ferry' in atoms
        on_cars = [a.split()[1] for a in atoms if a.startswith('on ')]
        current_car_locations = {a.split()[1]: a.split()[2] for a in atoms if a.startswith('at ') and a.split()[1] not in on_cars}

        unachieved_cars = []
        for car in self.goal_dict:
            current_loc = ferry_loc if car in on_cars else current_car_locations.get(car, "")
            if current_loc != self.goal_dict[car]:
                unachieved_cars.append(car)

        if not empty_ferry:
            current_car = on_cars[0]
            goal_loc = self.goal_dict[current_car]
            if ferry_loc == goal_loc:
                return next((a for a in actions if a.startswith(f"debark {current_car}")), random.choice(actions))
            else:
                sail_action = f"sail {ferry_loc} {goal_loc}"
                return sail_action if sail_action in actions else random.choice(actions)
        else:
            candidates = [car for car in unachieved_cars if current_car_locations.get(car, "") == ferry_loc]
            if candidates:
                board_action = f"board {candidates[0]} {ferry_loc}"
                return board_action if board_action in actions else random.choice(actions)
            for car in unachieved_cars:
                target_loc = current_car_locations.get(car, "")
                if target_loc and target_loc != ferry_loc:
                    sail_action = f"sail {ferry_loc} {target_loc}"
                    if sail_action in actions:
                        return sail_action
            return random.choice([a for a in actions if a.startswith('sail')] or actions)
