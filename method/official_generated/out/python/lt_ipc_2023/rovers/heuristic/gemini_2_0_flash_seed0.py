### LLM time = 3.1912190914154053

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value


class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        self.task = task
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms
        self.goal_communicated_soil_data = set()
        self.goal_communicated_rock_data = set()
        self.goal_communicated_image_data = set()
        for goal in self._goal_atoms:
            if "communicated_soil_data" in goal:
                self.goal_communicated_soil_data.add(goal)
            elif "communicated_rock_data" in goal:
                self.goal_communicated_rock_data.add(goal)
            elif "communicated_image_data" in goal:
                self.goal_communicated_image_data.add(goal)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        h = 0
        soil_data_needed = len(self.goal_communicated_soil_data.difference(atoms))
        rock_data_needed = len(self.goal_communicated_rock_data.difference(atoms))
        image_data_needed = len(self.goal_communicated_image_data.difference(atoms))
        h = soil_data_needed + rock_data_needed + image_data_needed
        return h
