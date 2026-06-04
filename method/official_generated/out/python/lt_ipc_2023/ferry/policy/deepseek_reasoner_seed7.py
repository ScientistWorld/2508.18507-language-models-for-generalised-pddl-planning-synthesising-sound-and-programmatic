### LLM time = 188.90071392059326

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
            if atom.startswith("at "):
                parts = atom.split()
                self.goal_map[parts[1]] = parts[2]

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        current_ferry_loc = next(atom.split()[1] for atom in atoms if atom.startswith("at-ferry "))
        empty_ferry = "empty-ferry" in atoms

        if empty_ferry:
            candidates = [car.split()[1] for car in atoms
                         if car.startswith(f"at ") and car.endswith(f" {current_ferry_loc}")
                         and self.goal_map.get(car.split()[1], None) != current_ferry_loc]
            if candidates:
                board_action = f"board {candidates[0]} {current_ferry_loc}"
                if board_action in actions:
                    return board_action

            sail_actions = [a for a in actions if a.startswith("sail ")]
            for action in sail_actions:
                _, to_loc = action.split()[1], action.split()[2]
                if any(atom.startswith(f"at {car} {to_loc}") and self.goal_map[car] != to_loc
                   for car in self.goal_map for atom in atoms):
                    return action
            return random.choice(sail_actions) if sail_actions else actions[0]
        else:
            on_car = next(atom.split()[1] for atom in atoms if atom.startswith("on "))
            target_loc = self.goal_map[on_car]
            if current_ferry_loc == target_loc:
                return f"debark {on_car} {target_loc}"
            else:
                sail_action = f"sail {current_ferry_loc} {target_loc}"
                return sail_action if sail_action in actions else actions[0]
