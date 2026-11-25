### LLM time = 520.3601145744324

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]
Values = set[tuple[str, float]]

class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        self.lander_waypoint = None
        for atom in self._init_atoms:
            if atom.startswith("at_lander "):
                parts = atom.split()
                self.lander_waypoint = parts[2]
                break

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        h = 0.0

        for goal in unachieved_goals:
            if goal.startswith("communicated_soil_data "):
                wp = goal.split()[1]
                found = any(a.endswith(f" {wp}") and "have_soil_analysis" in a for a in atoms)
                h += 2 if found else 4
            elif goal.startswith("communicated_rock_data "):
                wp = goal.split()[1]
                found = any(a.endswith(f" {wp}") and "have_rock_analysis" in a for a in atoms)
                h += 2 if found else 4
            elif goal.startswith("communicated_image_data "):
                obj, mode = goal.split()[1], goal.split()[2]
                found = any(
                    a.split()[0] == "have_image" and a.split()[2] == obj and a.split()[3] == mode
                    for a in atoms
                )
                h += 2 if found else 5
        return h
