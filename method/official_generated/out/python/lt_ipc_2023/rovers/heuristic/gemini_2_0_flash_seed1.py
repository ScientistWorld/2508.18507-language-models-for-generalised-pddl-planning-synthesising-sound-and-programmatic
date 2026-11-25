### LLM time = 3.460792303085327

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
        self.goal_locations = {}
        self.rock_samples = set()
        self.soil_samples = set()

        for atom in self._goal_atoms:
            if "communicated_soil_data" in atom:
                waypoint = atom.split()[1]
                self.goal_locations.setdefault("soil", set()).add(waypoint)
            elif "communicated_rock_data" in atom:
                waypoint = atom.split()[1]
                self.goal_locations.setdefault("rock", set()).add(waypoint)
            elif "communicated_image_data" in atom:
                objective = atom.split()[1]
                mode = atom.split()[2]
                self.goal_locations.setdefault("image", set()).add((objective, mode))

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        rover_locations = {}
        for atom in atoms:
            if "at " in atom and "lander" not in atom:
                parts = atom.split()
                rover = parts[1]
                waypoint = parts[2]
                rover_locations[rover] = waypoint

        soil_goals_left = 0
        rock_goals_left = 0
        image_goals_left = 0

        for atom in unachieved_goals:
            if "communicated_soil_data" in atom:
                soil_goals_left += 1
            elif "communicated_rock_data" in atom:
                rock_goals_left += 1
            elif "communicated_image_data" in atom:
                image_goals_left += 1

        distance_heuristic = 0

        return soil_goals_left + rock_goals_left + image_goals_left
