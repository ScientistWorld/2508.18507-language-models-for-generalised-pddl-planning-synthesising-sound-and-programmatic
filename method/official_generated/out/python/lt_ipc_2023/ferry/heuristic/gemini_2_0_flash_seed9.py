### LLM time = 2.884380578994751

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
        unachieved_goals = self.get_unachieved_goals(state)

        ferry_location_correct = False
        for atom in atoms:
            if "at-ferry" in atom:
                for goal_atom in self._goal_atoms:
                    if "at-ferry" in goal_atom and atom == goal_atom:
                        ferry_location_correct = True
                        break
                if ferry_location_correct:
                    break

        heuristic_value = 0
        for goal_atom in self._goal_atoms:
            if "at" in goal_atom:
                achieved = False
                for atom in atoms:
                    if "at" in atom and atom == goal_atom:
                        achieved = True
                        break
                if not achieved:
                    heuristic_value += 3

        if not ferry_location_correct:
            heuristic_value += 1

        return heuristic_value
