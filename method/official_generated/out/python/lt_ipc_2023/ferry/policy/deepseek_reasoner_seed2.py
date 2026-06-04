### LLM time = 302.1698317527771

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
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        current_ferry_loc = next((a.split()[1] for a in atoms if a.startswith("at-ferry")), None)
        current_car = next((a.split()[1] for a in atoms if a.startswith("on ")), None)

        if current_car:
            car_goal = next((g.split()[2] for g in unachieved_goals if g.startswith(f"at {current_car} ")), None)
            if car_goal == current_ferry_loc:
                debark_action = f"debark {current_car} {current_ferry_loc}"
                if debark_action in actions:
                    return debark_action
            else:
                sail_action = f"sail {current_ferry_loc} {car_goal}"
                if sail_action in actions:
                    return sail_action
            return next((a for a in actions if a.startswith("sail")), random.choice(actions))
        else:
            cars_present = [a.split()[1] for a in atoms if a.startswith(f"at ") and a.endswith(f" {current_ferry_loc}")]
            for car in cars_present:
                if any(g.startswith(f"at {car} ") and not g.endswith(f" {current_ferry_loc}") for g in unachieved_goals):
                    board_action = f"board {car} {current_ferry_loc}"
                    if board_action in actions:
                        return board_action

            for action in actions:
                if action.startswith("sail"):
                    _, from_loc, to_loc = action.split()
                    if any(a.startswith(f"at {car} {to_loc}") and any(g.startswith(f"at {car} ") and not g.endswith(f" {to_loc}") for g in unachieved_goals) for a in atoms):
                        return action

            return next((a for a in actions if a.startswith("sail")), random.choice(actions))
