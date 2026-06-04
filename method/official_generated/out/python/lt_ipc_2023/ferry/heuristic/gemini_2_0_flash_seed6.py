### LLM time = 2.4342644214630127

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

        cars_not_at_goal = 0
        for atom in unachieved_goals:
            if "at" in atom and "car" in atom:
                cars_not_at_goal += 1

        on_cars = 0
        for atom in atoms:
            if "on" in atom:
                on_cars += 1

        if cars_not_at_goal == 0:
            return 0.0

        return cars_not_at_goal + on_cars
