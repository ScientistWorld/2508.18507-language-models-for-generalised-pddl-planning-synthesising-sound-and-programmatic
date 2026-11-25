### LLM time = 3.919158458709717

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
        self.goal_locations = {}
        self.rock_locations = set()
        self.soil_locations = set()
        self.image_locations = {}

        for atom in self._goal_atoms:
            if "communicated_soil_data" in atom:
                waypoint = atom.split()[1]
                self.soil_locations.add(waypoint)
            if "communicated_rock_data" in atom:
                waypoint = atom.split()[1]
                self.rock_locations.add(waypoint)
            if "communicated_image_data" in atom:
                parts = atom.split()
                objective = parts[1]
                mode = parts[2]
                if objective not in self.image_locations:
                    self.image_locations[objective] = set()
                self.image_locations[objective].add(mode)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        rover_locations = {}
        for atom in atoms:
            if "at " in atom and atom.split()[1] not in ["lander"]:
                rover = atom.split()[1]
                location = atom.split()[2]
                rover_locations[rover] = location

        h = 0

        soil_missing = len(self.soil_locations)
        rock_missing = len(self.rock_locations)
        image_missing = 0
        for objective in self.image_locations:
            image_missing += len(self.image_locations[objective])

        soil_communicated = 0
        rock_communicated = 0
        image_communicated = 0
        for atom in atoms:
            if "communicated_soil_data" in atom:
                soil_communicated += 1
            if "communicated_rock_data" in atom:
                rock_communicated += 1
            if "communicated_image_data" in atom:
                image_communicated += 1
        
        h += (soil_missing - soil_communicated) + (rock_missing - rock_communicated) + (image_missing - image_communicated)
        
        return h
