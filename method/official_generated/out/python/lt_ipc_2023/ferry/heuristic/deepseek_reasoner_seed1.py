### LLM time = 434.5831220149994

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

        self.goal_car_locations = {}
        self.cars = set()

        for atom in self._goal_atoms:
            parts = atom.split()
            if parts[0] == 'at' and len(parts) == 3:
                self.goal_car_locations[parts[1]] = parts[2]

        for atom in self._init_atoms:
            parts = atom.split()
            if parts[0] == 'at' and len(parts) == 3:
                self.cars.add(parts[1])
            elif parts[0] == 'on' and len(parts) == 2:
                self.cars.add(parts[1])

        for car in self.goal_car_locations:
            self.cars.add(car)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        h = 0
        ferry_location = None
        for atom in atoms:
            if atom.startswith("at-ferry "):
                ferry_location = atom.split()[1]
                break

        ferry_empty = "empty-ferry" in atoms

        for car in self.cars:
            if car not in self.goal_car_locations:
                continue
            goal_loc = self.goal_car_locations[car]
            if f"at {car} {goal_loc}" in atoms:
                continue

            is_on = f"on {car}" in atoms
            if is_on:
                if ferry_location == goal_loc:
                    h += 1
                else:
                    h += 2
            else:
                current_loc = None
                for atom in atoms:
                    parts = atom.split()
                    if parts[0] == 'at' and parts[1] == car:
                        current_loc = parts[2]
                        break
                if not current_loc or current_loc == goal_loc:
                    continue

                steps = 0
                if not ferry_empty:
                    steps += 1
                if ferry_location != current_loc:
                    steps += 1
                steps += 3
                h += steps

        return h
