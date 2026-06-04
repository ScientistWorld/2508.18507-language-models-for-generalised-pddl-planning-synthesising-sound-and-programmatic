### LLM time = 246.12380623817444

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
        self._init_atoms: Atoms = self.get_atoms(task.init_atoms)
        self._init_values: Values = self.get_values(task.init_values)
        self._goal_atoms: Atoms = self.get_atoms(task.goal_atoms)
        self.goal_map = {}
        for atom in self._goal_atoms:
            if atom.startswith("at "):
                parts = atom.split()
                self.goal_map[parts[1]] = parts[2]

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        ferry_loc = next((a.split()[1] for a in atoms if a.startswith("at-ferry ")), None)

        on_car = next((a.split()[1] for a in atoms if a.startswith("on ")), None)
        if on_car:
            goal_loc = self.goal_map.get(on_car, None)
            if not goal_loc:
                for atom in unachieved_goals:
                    if atom.startswith(f"at {on_car} "):
                        goal_loc = atom.split()[2]
                        break
            if goal_loc:
                if ferry_loc == goal_loc:
                    debark = f"debark {on_car} {ferry_loc}"
                    if debark in actions:
                        return debark
                else:
                    sail = f"sail {ferry_loc} {goal_loc}"
                    if sail in actions:
                        return sail

        for atom in unachieved_goals:
            if not atom.startswith("at "):
                continue
            car = atom.split()[1]
            current_loc = next((a.split()[2] for a in atoms if a.startswith(f"at {car} ")), None)
            if not current_loc:
                continue
            if ferry_loc == current_loc:
                if "empty-ferry" in atoms:
                    board = f"board {car} {current_loc}"
                    if board in actions:
                        return board
            else:
                sail = f"sail {ferry_loc} {current_loc}"
                if sail in actions:
                    return sail

        return actions[0] if actions else ""
