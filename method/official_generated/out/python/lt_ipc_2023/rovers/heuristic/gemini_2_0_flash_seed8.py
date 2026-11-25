### LLM time = 5.46666145324707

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
        self.lander = next(obj for obj in task.objects if "lander" in obj)
        self.rovers = [obj for obj in task.objects if "rover" in obj]
        self.objectives = [obj for obj in task.objects if "objective" in obj]
        self.stores = [obj for obj in task.objects if "store" in obj]
        self.cameras = [obj for obj in task.objects if "camera" in obj]
        self.modes = [obj for obj in task.objects if "mode" in obj]

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        
        h = 0
        
        # Penalize uncommunicated data
        for goal in unachieved_goals:
            if "communicated_" in goal:
                h += 5
        
        # Penalize not having images
        for goal in unachieved_goals:
            if "have_image" in goal:
                h += 4

        # Penalize not having rock or soil samples
        for goal in unachieved_goals:
            if "have_rock_analysis" in goal or "have_soil_analysis" in goal:
                h += 3

        # Penalize empty stores when analysis is needed
        for rover in self.rovers:
            store = next((s for s in self.stores if rover in s), None)
            if store and f"empty {store}" in atoms:
                need_sample = False
                for goal in unachieved_goals:
                    if ("have_rock_analysis" in goal or "have_soil_analysis" in goal) and rover in goal:
                        need_sample = True
                        break
                if need_sample:
                    h += 2

        # Penalize rovers not at locations where sampling is needed
        for rover in self.rovers:
            rover_location = next((atom.split()[2] for atom in atoms if "at" in atom and rover in atom), None)
            need_to_be_at_sample = False
            for goal in unachieved_goals:
                if ("have_rock_analysis" in goal or "have_soil_analysis" in goal) and rover in goal:
                    waypoint = goal.split()[3]
                    if rover_location != waypoint:
                        need_to_be_at_sample = True
                        break
            if need_to_be_at_sample:
                h += 1

        # Penalize not calibrated camera
        for camera in self.cameras:
            for rover in self.rovers:
                if f"on_board {camera} {rover}" in atoms and f"calibrated {camera} {rover}" not in atoms:
                    calibration_needed = False
                    for goal in unachieved_goals:
                        if "have_image" in goal and camera in goal and rover in goal:
                            calibration_needed = True
                            break
                    if calibration_needed:
                        h+= 3
        return h
