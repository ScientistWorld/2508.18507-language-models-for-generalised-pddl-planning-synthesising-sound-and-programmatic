### LLM time = 349.97184467315674

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]
Values = set[tuple[str, float]]

class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        self.lander_waypoint = next((atom.split()[2] for atom in self._init_atoms if atom.startswith("at_lander ")), None)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        h = 0

        for goal in unachieved_goals:
            if goal.startswith("communicated_soil_data "):
                w = goal.split()[1]
                has_soil = any(len(parts := atom.split()) == 3 and parts[0] == "have_soil_analysis" and parts[2] == w for atom in atoms)
                if has_soil:
                    h += 2
                else:
                    if f"at_soil_sample {w}" in atoms:
                        h += 4
                    else:
                        h += 2
            elif goal.startswith("communicated_rock_data "):
                w = goal.split()[1]
                has_rock = any(len(parts := atom.split()) == 3 and parts[0] == "have_rock_analysis" and parts[2] == w for atom in atoms)
                if has_rock:
                    h += 2
                else:
                    if f"at_rock_sample {w}" in atoms:
                        h += 4
                    else:
                        h += 2
            elif goal.startswith("communicated_image_data "):
                _, o, m = goal.split()
                has_img = any(len(parts := atom.split()) == 4 and parts[0] == "have_image" and parts[2] == o and parts[3] == m for atom in atoms)
                h += 2 if has_img else 5
        return h
