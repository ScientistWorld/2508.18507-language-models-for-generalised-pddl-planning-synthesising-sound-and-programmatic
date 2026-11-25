### LLM time = 4.712541580200195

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
        self.goal_waypoints = set()
        self.goal_objectives = set()
        self.goal_modes = set()
        self.init_rover_locations = {}
        self.relevant_rovers = set()

        for atom in self._goal_atoms:
            if "communicated_soil_data" in atom:
                self.goal_waypoints.add(atom.split()[1])
            elif "communicated_rock_data" in atom:
                self.goal_waypoints.add(atom.split()[1])
            elif "communicated_image_data" in atom:
                parts = atom.split()
                self.goal_objectives.add(parts[1])
                self.goal_modes.add(parts[2])

        for atom in self._init_atoms:
            if "at" in atom and "rover" in atom:
                rover = atom.split()[1]
                waypoint = atom.split()[2]
                self.init_rover_locations[rover] = waypoint

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        h = 0

        # Soil and rock data
        uncommunicated_waypoints = set(self.goal_waypoints)
        for atom in atoms:
            if "communicated_soil_data" in atom or "communicated_rock_data" in atom:
                uncommunicated_waypoints.discard(atom.split()[1])
        h += len(uncommunicated_waypoints)

        # Image data
        uncommunicated_images = set()
        for objective in self.goal_objectives:
            for mode in self.goal_modes:
                uncommunicated_images.add((objective, mode))

        for atom in atoms:
            if "communicated_image_data" in atom:
                objective = atom.split()[1]
                mode = atom.split()[2]
                if (objective, mode) in uncommunicated_images:
                    uncommunicated_images.discard((objective, mode))

        h += len(uncommunicated_images)

        # Rover locations relative to goals
        rover_locations = {}
        for atom in atoms:
            if "at" in atom and "rover" in atom:
                rover = atom.split()[1]
                waypoint = atom.split()[2]
                rover_locations[rover] = waypoint

        for rover, location in rover_locations.items():
            closest_goal_waypoint_dist = float('inf')
            for goal_waypoint in self.goal_waypoints:
                if location == goal_waypoint:
                    closest_goal_waypoint_dist = 0
                    break

            h += closest_goal_waypoint_dist
        
        return h
