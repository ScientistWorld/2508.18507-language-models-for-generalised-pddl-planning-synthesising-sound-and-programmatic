### LLM time = 403.8302733898163

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]
Values = set[tuple[str, float]]

class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        self._init_atoms = self.get_atoms(task.initial_atoms)
        self._init_values = self.get_values(task.initial_values)
        self._goal_atoms = self.get_atoms(task.goal)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)
        h = 0

        for goal in unachieved_goals:
            if goal.startswith("communicated_soil_data "):
                w = goal.split()[1]
                has_analysis = False
                for a in atoms:
                    if a.startswith("have_soil_analysis "):
                        parts = a.split()
                        if len(parts) >= 3 and parts[2] == w:
                            has_analysis = True
                            break
                if has_analysis:
                    h += 2
                else:
                    if f"at_soil_sample {w}" in atoms:
                        h += 4
                    else:
                        h += 2
            elif goal.startswith("communicated_rock_data "):
                w = goal.split()[1]
                has_analysis = False
                for a in atoms:
                    if a.startswith("have_rock_analysis "):
                        parts = a.split()
                        if len(parts) >= 3 and parts[2] == w:
                            has_analysis = True
                            break
                if has_analysis:
                    h += 2
                else:
                    if f"at_rock_sample {w}" in atoms:
                        h += 4
                    else:
                        h += 2
            elif goal.startswith("communicated_image_data "):
                parts_goal = goal.split()
                o = parts_goal[1]
                m = parts_goal[2]
                has_image = False
                for a in atoms:
                    if a.startswith("have_image "):
                        parts = a.split()
                        if len(parts) >= 4 and parts[2] == o and parts[3] == m:
                            has_image = True
                            break
                if has_image:
                    h += 2
                else:
                    calibrated_supports = False
                    for a in atoms:
                        if a.startswith("calibrated "):
                            parts = a.split()
                            if len(parts) < 3:
                                continue
                            camera = parts[1]
                            rover = parts[2]
                            support_atom = f"supports {camera} {m}"
                            if support_atom in atoms:
                                calibrated_supports = True
                                break
                    if calibrated_supports:
                        h += 4
                    else:
                        h += 6
        return h
