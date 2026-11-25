### LLM time = 5.4325110912323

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
        self.waypoint_locations = {}
        self.lander_location = None
        self.rock_samples = set()
        self.soil_samples = set()
        self.objectives = set()
        self.modes = set()
        self.rover_equipped = {}
        self.initial_rover_locations = {}
        self.stores = {}
        self.cameras = set()

        for atom in self._init_atoms:
            if "at_lander" in atom:
                self.lander_location = atom.split()[-1]
            elif "at_rock_sample" in atom:
                self.rock_samples.add(atom.split()[-1])
            elif "at_soil_sample" in atom:
                self.soil_samples.add(atom.split()[-1])
            elif "visible_from" in atom:
                self.objectives.add(atom.split()[1])
            elif "supports" in atom:
                self.modes.add(atom.split()[-1])
            elif "equipped_for_soil_analysis" in atom:
                rover = atom.split()[1]
                if rover not in self.rover_equipped:
                    self.rover_equipped[rover] = {"soil": False, "rock": False, "image": False}
                self.rover_equipped[rover]["soil"] = True
            elif "equipped_for_rock_analysis" in atom:
                rover = atom.split()[1]
                if rover not in self.rover_equipped:
                    self.rover_equipped[rover] = {"soil": False, "rock": False, "image": False}
                self.rover_equipped[rover]["rock"] = True
            elif "equipped_for_imaging" in atom:
                rover = atom.split()[1]
                if rover not in self.rover_equipped:
                    self.rover_equipped[rover] = {"soil": False, "rock": False, "image": False}
                self.rover_equipped[rover]["image"] = True
            elif "at" in atom and "rover" in atom:
                rover = atom.split()[1]
                waypoint = atom.split()[-1]
                self.initial_rover_locations[rover] = waypoint
            elif "store_of" in atom:
                store = atom.split()[1]
                rover = atom.split()[-1]
                self.stores[rover] = store
            elif "on_board" in atom:
                camera = atom.split()[1]
                self.cameras.add(camera)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        h = 0

        soil_data_needed = 0
        rock_data_needed = 0
        image_data_needed = 0

        for goal in unachieved_goals:
            if "communicated_soil_data" in goal:
                soil_data_needed += 1
            elif "communicated_rock_data" in goal:
                rock_data_needed += 1
            elif "communicated_image_data" in goal:
                image_data_needed += 1

        h += soil_data_needed + rock_data_needed + image_data_needed

        return h
