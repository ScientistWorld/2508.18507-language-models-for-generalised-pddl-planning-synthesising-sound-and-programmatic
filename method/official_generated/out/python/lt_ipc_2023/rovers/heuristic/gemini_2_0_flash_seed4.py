### LLM time = 2.665416717529297

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]
Values = set[tuple[str, float]]


class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        self.task = task
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        h = 0

        
        num_uncommunicated_soil = 0
        num_uncommunicated_rock = 0
        num_uncommunicated_image = 0
        for goal in unachieved_goals:
            if "communicated_soil_data" in goal:
                num_uncommunicated_soil += 1
            elif "communicated_rock_data" in goal:
                num_uncommunicated_rock += 1
            elif "communicated_image_data" in goal:
                num_uncommunicated_image += 1
        h = num_uncommunicated_soil + num_uncommunicated_rock + num_uncommunicated_image
        return h
