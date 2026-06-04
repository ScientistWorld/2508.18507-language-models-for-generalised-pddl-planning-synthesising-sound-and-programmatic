### LLM time = 353.28052377700806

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

        cars_on_ferry = set()
        car_locations = {}
        ferry_loc = None
        empty_ferry = False

        for atom in atoms:
            if atom.startswith('on '):
                cars_on_ferry.add(atom.split()[1])
            elif atom.startswith('at '):
                parts = atom.split()
                if parts[1] not in cars_on_ferry:
                    car_locations[parts[1]] = parts[2]
            elif atom.startswith('at-ferry '):
                ferry_loc = atom.split()[1]
            elif atom == 'empty-ferry':
                empty_ferry = True

        h = 0
        for atom in unachieved_goals:
            if not atom.startswith('at '):
                continue
            parts = atom.split()
            if len(parts) != 3:
                continue
            _, car, goal = parts[1], parts[2]
            if car in cars_on_ferry:
                h += 1 if ferry_loc == goal else 2
            else:
                curr = car_locations.get(car, None)
                if curr is None:
                    h += 4
                elif ferry_loc == curr:
                    h += 3 if empty_ferry else 4
                else:
                    h += 4
        return h
