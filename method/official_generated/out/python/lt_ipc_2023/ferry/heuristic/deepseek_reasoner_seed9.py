### LLM time = 231.47489213943481

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]
Values = set[tuple[str, float]]

class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        self._goal_map = {}
        for atom in self._goal_atoms:
            if atom.startswith("at "):
                parts = atom.split()
                car = parts[1]
                loc = parts[2]
                self._goal_map[car] = loc

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        ferry_loc = None
        current_car_locations = {}
        on_cars = set()
        for atom in atoms:
            if atom.startswith("at-ferry "):
                ferry_loc = atom.split()[1]
            elif atom.startswith("at ") and len(atom.split()) == 3:
                parts = atom.split()
                current_car_locations[parts[1]] = parts[2]
            elif atom.startswith("on "):
                on_cars.add(atom.split()[1])

        h = 0
        for atom in unachieved_goals:
            if not atom.startswith("at "):
                continue
            parts = atom.split()
            car = parts[1]
            target_loc = parts[2]
            if car in on_cars:
                if ferry_loc == target_loc:
                    h += 1
                else:
                    h += 2
            else:
                current_loc = current_car_locations.get(car)
                if current_loc is None:
                    h += 4
                    continue
                if ferry_loc == current_loc:
                    h += 3
                else:
                    h += 4
        return h
