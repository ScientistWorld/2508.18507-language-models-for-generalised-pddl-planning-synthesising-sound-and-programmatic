### LLM time = 454.99679946899414

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]
Values = set[tuple[str, float]]

class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        self._init_atoms: Atoms = self.get_atoms(self.task.init)
        self.lander_waypoint = None
        self.rovers = set()
        
        for atom in self._init_atoms:
            if atom.startswith("at_lander general "):
                self.lander_waypoint = atom.split()[2]
                break
        
        for atom in self._init_atoms:
            parts = atom.split()
            if not parts:
                continue
            if parts[0] in ['at', 'store_of', 'equipped_for_soil_analysis', 
                            'equipped_for_rock_analysis', 'equipped_for_imaging', 'on_board']:
                rover = parts[2] if parts[0] == 'store_of' else (parts[1] if parts[0] in ['on_board'] else (parts[1] if parts[0] != 'at' else parts[1]))
                self.rovers.add(rover)
        self.rovers = list(self.rovers)
    
    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)
        h = 0.0
        
        for goal in unachieved_goals:
            if goal.startswith("communicated_soil_data "):
                wp = goal.split()[1]
                has_sample = any(f"have_soil_analysis {r} {wp}" in atoms for r in self.rovers)
                h += 2 if has_sample else 4
            elif goal.startswith("communicated_rock_data "):
                wp = goal.split()[1]
                has_sample = any(f"have_rock_analysis {r} {wp}" in atoms for r in self.rovers)
                h += 2 if has_sample else 4
            elif goal.startswith("communicated_image_data "):
                parts = goal.split()
                obj, mode = parts[1], parts[2]
                has_image = any(f"have_image {r} {obj} {mode}" in atoms for r in self.rovers)
                h += 2 if has_image else 5
        
        return h
