### LLM time = 2.870504379272461

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value


class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)

        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        cars_at_wrong_location = 0
        cars_on_ferry = 0
        sail_needed = 0
        current_ferry_location = None

        for atom in atoms:
            if "on" in atom:
                cars_on_ferry += 1
            if "at-ferry" in atom:
                current_ferry_location = atom.split()[1]

        for goal in unachieved_goals:
            if "at" in goal:
                car, location = goal.split()[1], goal.split()[2]
                cars_at_wrong_location += 1


                car_initial_location = None
                for atom in self._init_atoms:
                    if "at" in atom and car in atom:
                        car_initial_location = atom.split()[2]
                        break

                if car_initial_location != location:
                    sail_needed+=1

        return cars_at_wrong_location + sail_needed
