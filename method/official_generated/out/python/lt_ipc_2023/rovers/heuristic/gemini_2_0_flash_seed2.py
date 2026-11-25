### LLM time = 4.047011137008667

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
        self.waypoint_objects = set()
        self.rover_objects = set()
        self.lander_objects = set()
        self.objective_objects = set()
        self.camera_objects = set()
        self.store_objects = set()
        for obj in task.objects:
            if "waypoint" in task.object_types[obj]:
                self.waypoint_objects.add(obj)
            if "rover" in task.object_types[obj]:
                self.rover_objects.add(obj)
            if "lander" in task.object_types[obj]:
                self.lander_objects.add(obj)
            if "objective" in task.object_types[obj]:
                self.objective_objects.add(obj)
            if "camera" in task.object_types[obj]:
                self.camera_objects.add(obj)
            if "store" in task.object_types[obj]:
                self.store_objects.add(obj)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        h = 0.0
        soil_samples_to_communicate = set()
        rock_samples_to_communicate = set()
        image_data_to_communicate = set()
        for goal in unachieved_goals:
            if "communicated_soil_data" in goal:
                waypoint = goal.split()[1]
                soil_samples_to_communicate.add(waypoint)
            if "communicated_rock_data" in goal:
                waypoint = goal.split()[1]
                rock_samples_to_communicate.add(waypoint)
            if "communicated_image_data" in goal:
                objective = goal.split()[1]
                mode = goal.split()[2]
                image_data_to_communicate.add((objective, mode))
        h += len(soil_samples_to_communicate)
        h += len(rock_samples_to_communicate)
        h += len(image_data_to_communicate)
        return h
