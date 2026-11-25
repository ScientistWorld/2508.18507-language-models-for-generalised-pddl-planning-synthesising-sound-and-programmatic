### LLM time = 2.5171384811401367

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value


class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        rover_at = {}
        for atom in atoms:
            if "at " in atom and "lander" not in atom:
                parts = atom.split()
                rover = parts[1]
                waypoint = parts[2]
                rover_at[rover] = waypoint

        soil_samples_needed = 0
        rock_samples_needed = 0
        image_data_needed = 0

        for goal in unachieved_goals:
            if "communicated_soil_data" in goal:
                soil_samples_needed += 1
            elif "communicated_rock_data" in goal:
                rock_samples_needed += 1
            elif "communicated_image_data" in goal:
                image_data_needed += 1

        h = soil_samples_needed + rock_samples_needed + image_data_needed

        return h
