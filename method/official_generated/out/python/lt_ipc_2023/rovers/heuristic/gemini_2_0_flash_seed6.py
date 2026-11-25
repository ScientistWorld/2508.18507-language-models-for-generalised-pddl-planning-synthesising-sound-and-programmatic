### LLM time = 4.652986526489258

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

        rover_locations = {}
        lander_location = None
        soil_samples = set()
        rock_samples = set()
        images_needed = set(self._goal_atoms)

        for atom in atoms:
            if "at " in atom and "lander" not in atom:
                rover, location = atom.split()[1], atom.split()[-1]
                rover_locations[rover] = location
            elif "at_lander" in atom:
                lander_location = atom.split()[-1]
            elif "have_soil_analysis" in atom:
                soil_samples.add(atom.split()[-1])
            elif "have_rock_analysis" in atom:
                rock_samples.add(atom.split()[-1])
            elif "communicated_image_data" in atom:
                images_needed.discard(atom)

        for atom in self._init_atoms:
            if "at_soil_sample" in atom:
                soil_samples.add(atom.split()[-1])
            if "at_rock_sample" in atom:
                rock_samples.add(atom.split()[-1])

        soil_needed = 0
        rock_needed = 0

        for goal in self._goal_atoms:
            if "communicated_soil_data" in goal and goal.split()[-1] not in soil_samples:
                soil_needed += 1
            if "communicated_rock_data" in goal and goal.split()[-1] not in rock_samples:
                rock_needed += 1

        total_distance = 0

        for rover, location in rover_locations.items():
            if lander_location:
                total_distance += 1 if self.visible(location, lander_location) else 2
                
        image_data_actions_needed = len(images_needed)

        return soil_needed + rock_needed + image_data_actions_needed + total_distance

    def visible(self, loc1, loc2):
        for atom in self._init_atoms:
            if "visible " + loc1 + " " + loc2 in atom or "visible " + loc2 + " " + loc1 in atom:
                return True
        return False
