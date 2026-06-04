### LLM time = 277.6853094100952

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

        self.car_goals = {}
        for atom in self._goal_atoms:
            if atom.startswith("at "):
                parts = atom.split()
                self.car_goals[parts[1]] = parts[2]

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved = self.get_unachieved_goals(state)

        ferry_loc = next(atom.split()[1] for atom in atoms if atom.startswith("at-ferry "))
        h_val = 0

        for atom in unachieved:
            if not atom.startswith("at "):
                continue
            car = atom.split()[1]

            if f"on {car}" in atoms:
                goal_loc = self.car_goals[car]
                h_val += 1 if ferry_loc == goal_loc else 2
            else:
                curr_loc = next((a.split()[2] for a in atoms if a.startswith(f"at {car} ")), None)
                if curr_loc == ferry_loc:
                    h_val += 3
                else:
                    h_val += 4

        return h_val
