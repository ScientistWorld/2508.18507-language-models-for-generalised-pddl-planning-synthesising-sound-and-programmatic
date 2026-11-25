### LLM time = 382.94370126724243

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
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)
        
        h = 0
        
        for goal in unachieved_goals:
            if goal.startswith("communicated_soil_data "):
                p = goal.split()[1]
                if goal not in atoms:
                    has_sample = any(a.startswith("have_soil_analysis") and a.endswith(f" {p}") for a in atoms)
                    if has_sample:
                        h += 2
                    else:
                        if f"at_soil_sample {p}" in atoms:
                            h += 4
                        else:
                            h += 100
            elif goal.startswith("communicated_rock_data "):
                p = goal.split()[1]
                if goal not in atoms:
                    has_sample = any(a.startswith("have_rock_analysis") and a.endswith(f" {p}") for a in atoms)
                    if has_sample:
                        h += 2
                    else:
                        if f"at_rock_sample {p}" in atoms:
                            h += 4
                        else:
                            h += 100
            elif goal.startswith("communicated_image_data "):
                parts = goal.split()
                o = parts[1]
                m = parts[2]
                if goal not in atoms:
                    has_image = any(a.startswith("have_image") and a.endswith(f" {o} {m}") for a in atoms)
                    if has_image:
                        h += 2
                    else:
                        calibrated_cam = False
                        for a in atoms:
                            if a.startswith("calibrated "):
                                cam = a.split()[1]
                                rover = a.split()[2]
                                if f"calibration_target {cam} {o}" not in atoms:
                                    continue
                                if f"supports {cam} {m}" not in atoms:
                                    continue
                                calibrated_cam = True
                                break
                        if calibrated_cam:
                            h += 4
                        else:
                            h += 6
        return h
