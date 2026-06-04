### LLM time = 322.931583404541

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
        self._init_atoms = self.get_init_atoms()
        self._goal_atoms = self.get_goal_atoms()

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        ferry_loc = next((a.split()[1] for a in atoms if a.startswith("at-ferry ")), None)
        on_cars = [a.split()[1] for a in atoms if a.startswith("on ")]

        if on_cars:
            car = on_cars[0]
            target = next((g.split()[2] for g in unachieved_goals if g.startswith(f"at {car} ")), None)
            if target:
                sail_action = f"sail {ferry_loc} {target}"
                if sail_action in actions:
                    return sail_action
                debark_action = f"debark {car} {target}"
                if debark_action in actions:
                    return debark_action

        else:
            current_candidates = []
            for atom in atoms:
                if atom.startswith("at "):
                    parts = atom.split()
                    car, loc = parts[1], parts[2]
                    if loc == ferry_loc and any(g.startswith(f"at {car} ") and g.split()[2] != loc for g in unachieved_goals):
                        current_candidates.append(car)

            if current_candidates:
                for car in current_candidates:
                    board_action = f"board {car} {ferry_loc}"
                    if board_action in actions:
                        return board_action

            target_locs = set()
            for goal in unachieved_goals:
                if goal.startswith("at "):
                    parts = goal.split()
                    car, dest = parts[1], parts[2]
                    curr = next((a.split()[2] for a in atoms if a.startswith(f"at {car} ")), None)
                    if curr and curr != dest:
                        target_locs.add(curr)

            for action in actions:
                if action.startswith(f"sail {ferry_loc} "):
                    to_loc = action.split()[2]
                    if to_loc in target_locs:
                        return action

        return random.choice(actions)
