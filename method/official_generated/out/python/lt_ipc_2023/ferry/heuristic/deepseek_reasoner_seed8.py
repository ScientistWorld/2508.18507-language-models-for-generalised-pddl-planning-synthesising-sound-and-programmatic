### LLM time = 264.0263979434967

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

        ferry_loc = None
        cars_on_ferry = set()
        car_locations = {}

        for atom in atoms:
            parts = atom.split()
            if parts[0] == "at-ferry":
                ferry_loc = parts[1]
            elif parts[0] == "on":
                cars_on_ferry.add(parts[1])
            elif parts[0] == "at" and len(parts) == 3:
                car_locations[parts[1]] = parts[2]

        h = 0
        for goal in unachieved_goals:
            if not goal.startswith("at "):
                continue
            _, car, target = goal.split()
            if car in cars_on_ferry:
                h += 1 if ferry_loc == target else 2
            else:
                current = car_locations.get(car, None)
                if current is None:
                    h += 4
                elif ferry_loc == current:
                    h += 3
                else:
                    h += 4
        return h
