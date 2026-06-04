### LLM time = 2.9807748794555664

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

        sail_cost = 1
        board_cost = 1
        debark_cost = 1

        cars_in_wrong_location = 0
        for goal in self._goal_atoms:
            if goal.startswith("at "):
                car = goal.split()[1]
                location = goal.split()[2]
                current_location = None
                for atom in atoms:
                    if atom.startswith("at ") and atom.split()[1] == car:
                        current_location = atom.split()[2]
                        break
                if current_location != location:
                    cars_in_wrong_location += 1

        heuristic = cars_in_wrong_location * (board_cost + sail_cost + debark_cost)

        return heuristic
