### LLM time = 497.33118200302124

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

        self.lander_pos = None
        for atom in self._init_atoms:
            if atom.startswith('at_lander '):
                parts = atom.split()
                self.lander_pos = parts[2]
                break

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        h = 0

        for goal in unachieved_goals:
            parts = goal.split()
            if not parts:
                continue

            if parts[0] == 'communicated_soil_data' and len(parts) >= 2:
                w = parts[1]
                has_analysis = any(atom.startswith(f'have_soil_analysis ') and atom.endswith(f' {w}') for atom in atoms)
                if has_analysis:
                    h += 2
                else:
                    if f'at_soil_sample {w}' in atoms:
                        h += 4

            elif parts[0] == 'communicated_rock_data' and len(parts) >= 2:
                w = parts[1]
                has_analysis = any(atom.startswith(f'have_rock_analysis ') and atom.endswith(f' {w}') for atom in atoms)
                if has_analysis:
                    h += 2
                else:
                    if f'at_rock_sample {w}' in atoms:
                        h += 4

            elif parts[0] == 'communicated_image_data' and len(parts) >= 3:
                o = parts[1]
                m = parts[2]
                has_image = any(atom.startswith(f'have_image ') and f' {o} {m}' in atom for atom in atoms)
                if has_image:
                    h += 2
                else:
                    min_steps = float('inf')
                    for atom in atoms:
                        if atom.startswith('on_board '):
                            cam_rover = atom.split()
                            if len(cam_rover) < 3:
                                continue
                            cam = cam_rover[1]
                            rover = cam_rover[2]
                            if f'equipped_for_imaging {rover}' not in atoms:
                                continue
                            if f'supports {cam} {m}' not in atoms:
                                continue
                            if f'calibration_target {cam} {o}' not in atoms:
                                continue
                            calibrated = f'calibrated {cam} {rover}' in atoms
                            steps = 4 if calibrated else 5
                            if steps < min_steps:
                                min_steps = steps
                    if min_steps != float('inf'):
                        h += min_steps

        return h
