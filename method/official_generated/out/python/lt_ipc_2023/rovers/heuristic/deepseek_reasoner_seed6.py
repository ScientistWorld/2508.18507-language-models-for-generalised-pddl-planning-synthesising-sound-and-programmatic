### LLM time = 266.9179723262787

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
        h = 0

        for goal in unachieved_goals:
            parts = goal.split()
            if parts[0] == 'communicated_soil_data':
                wp = parts[1]
                has_analysis = any(a for a in atoms if a.startswith(f'have_soil_analysis ') and a.endswith(f' {wp}'))
                if has_analysis:
                    h += 2
                else:
                    if f'at_soil_sample {wp}' in atoms:
                        h += 4
            elif parts[0] == 'communicated_rock_data':
                wp = parts[1]
                has_analysis = any(a for a in atoms if a.startswith(f'have_rock_analysis ') and a.endswith(f' {wp}'))
                if has_analysis:
                    h += 2
                else:
                    if f'at_rock_sample {wp}' in atoms:
                        h += 4
            elif parts[0] == 'communicated_image_data':
                obj, mode = parts[1], parts[2]
                has_image = any(a for a in atoms if a.startswith('have_image ') and f' {obj} {mode}' in a)
                if has_image:
                    h += 2
                else:
                    calibrated = False
                    for a in atoms:
                        if a.startswith('calibrated '):
                            cam, rover = a.split()[1], a.split()[2]
                            supports = f'supports {cam} {mode}' in atoms
                            on_board = f'on_board {cam} {rover}' in atoms
                            if supports and on_board:
                                calibrated = True
                                break
                    h += 3 if calibrated else 6
        return h
