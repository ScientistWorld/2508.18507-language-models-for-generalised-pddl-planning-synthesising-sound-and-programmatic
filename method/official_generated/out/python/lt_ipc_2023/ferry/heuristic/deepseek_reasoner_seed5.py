### LLM time = 238.79328513145447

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
        self.goal_map = {}
        for atom in self._goal_atoms:
            if atom.startswith("at "):
                parts = atom.split()
                self.goal_map[parts[1]] = parts[2]

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        ferry_loc = next((a.split()[1] for a in atoms if a.startswith("at-ferry ")), None)
        h = 0

        for goal in unachieved_goals:
            if not goal.startswith("at "):
                continue
            car = goal.split()[1]
            target = self.goal_map[car]

            if f"on {car}" in atoms:
                h += 1 if ferry_loc == target else 2
            else:
                current = next((a.split()[2] for a in atoms if a.startswith(f"at {car} "), None)
                if current == ferry_loc:
                    h += 3
                else:
                    h += 4

        return h
