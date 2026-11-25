### LLM time = 470.24531602859497

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]
Values = set[tuple[str, float]]

class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        self._init_atoms = self.get_atoms(task.init.atoms)
        self.rovers = set()
        self.lander_wp = None
        self.visible_from_lander = set()

        for atom in self._init_atoms:
            parts = atom.split()
            if parts[0] == 'at' and len(parts) >= 3:
                self.rovers.add(parts[1])
            if parts[0] == 'at_lander' and len(parts) >= 3:
                self.lander_wp = parts[2]
            if parts[0] == 'visible' and len(parts) >= 3:
                wp1, wp2 = parts[1], parts[2]
                if wp1 == self.lander_wp:
                    self.visible_from_lander.add(wp2)
                if wp2 == self.lander_wp:
                    self.visible_from_lander.add(wp1)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        h = 0

        for goal in unachieved_goals:
            if goal.startswith('communicated_soil_data '):
                wp = goal.split()[1]
                has_sample = any(f'have_soil_analysis {rover} {wp}' in atoms for rover in self.rovers)
                if has_sample:
                    h += 2
                else:
                    if f'at_soil_sample {wp}' in atoms:
                        h += 4
                        if any(atom.startswith('full ') for atom in atoms):
                            h += 1
                    else:
                        h += 2
            elif goal.startswith('communicated_rock_data '):
                wp = goal.split()[1]
                has_sample = any(f'have_rock_analysis {rover} {wp}' in atoms for rover in self.rovers)
                if has_sample:
                    h += 2
                else:
                    if f'at_rock_sample {wp}' in atoms:
                        h += 4
                        if any(atom.startswith('full ') for atom in atoms):
                            h += 1
                    else:
                        h += 2
            elif goal.startswith('communicated_image_data '):
                parts = goal.split()
                obj, mode = parts[1], parts[2]
                has_image = any(f'have_image {rover} {obj} {mode}' in atoms for rover in self.rovers)
                if has_image:
                    h += 2
                else:
                    h += 5
        return h
