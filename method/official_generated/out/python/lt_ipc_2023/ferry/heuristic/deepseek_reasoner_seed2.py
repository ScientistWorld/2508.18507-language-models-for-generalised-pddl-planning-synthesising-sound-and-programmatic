### LLM time = 283.12190675735474

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]
Values = set[tuple[str, float]]

class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        current_ferry_loc = None
        for atom in atoms:
            if atom.startswith("at-ferry "):
                current_ferry_loc = atom.split()[1]
                break

        h = 0
        for atom in unachieved_goals:
            if not atom.startswith("at "):
                continue
            parts = atom.split()
            if len(parts) != 3:
                continue
            car = parts[1]
            goal_loc = parts[2]

            on_ferry = any(a == f"on {car}" for a in atoms)
            if on_ferry:
                if current_ferry_loc == goal_loc:
                    h += 1
                else:
                    h += 2
            else:
                current_car_loc = None
                for a in atoms:
                    if a.startswith(f"at {car} "):
                        current_car_loc = a.split()[2]
                        break
                if current_car_loc is None:
                    continue
                if current_ferry_loc != current_car_loc:
                    h += 1
                h += 3
        return h
