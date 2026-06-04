### LLM time = 279.20970392227173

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

        current_ferry_loc = next((a.split()[1] for a in atoms if a.startswith("at-ferry ")), None)
        if not current_ferry_loc:
            return float('inf')
        current_ferry_loc = current_ferry_loc[0]

        current_locs = {}
        on_ferry = set()
        for atom in atoms:
            if atom.startswith("at "):
                _, car, loc = atom.split()
                current_locs[car] = loc
            elif atom.startswith("on "):
                on_ferry.add(atom.split()[1])

        h = 0
        for goal in unachieved_goals:
            if not goal.startswith("at "):
                continue
            _, car, target = goal.split()
            if car in on_ferry:
                h += 1 if current_ferry_loc == target else 2
            else:
                curr = current_locs.get(car)
                if not curr:
                    return float('inf')
                if curr != current_ferry_loc:
                    h += 1
                h += 3
        return h
