### LLM time = 310.6495237350464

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
                if len(parts) == 3:
                    self.goal_map[parts[1]] = parts[2]

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        current_car_locations = {}
        on_cars = set()
        ferry_loc = None

        for atom in atoms:
            parts = atom.split()
            if len(parts) < 2:
                continue
            if parts[0] == "at" and len(parts) == 3:
                current_car_locations[parts[1]] = parts[2]
            elif parts[0] == "on":
                on_cars.add(parts[1])
            elif parts[0] == "at-ferry":
                ferry_loc = parts[1]

        h = 0
        for atom in unachieved_goals:
            if not atom.startswith("at "):
                continue
            parts = atom.split()
            if len(parts) != 3:
                continue
            car, goal_loc = parts[1], parts[2]

            if car in on_cars:
                h += 1 if ferry_loc == goal_loc else 2
            else:
                current_loc = current_car_locations.get(car)
                if current_loc == ferry_loc:
                    h += 3
                else:
                    h += 4
        return h
