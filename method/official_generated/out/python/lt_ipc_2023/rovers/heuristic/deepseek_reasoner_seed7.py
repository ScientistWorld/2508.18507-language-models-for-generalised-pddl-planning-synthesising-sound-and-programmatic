### LLM time = 464.98233437538147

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
        self._goal_atoms = self.get_atoms(task.goal)
        self.lander_loc = None
        for atom in self._init_atoms:
            if atom.startswith("at_lander"):
                parts = atom.split()
                self.lander_loc = parts[2]
                break

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)
        h = 0

        for goal in unachieved_goals:
            if goal.startswith("communicated_soil_data"):
                wp = goal.split()[1]
                if any(atom.startswith(f"have_soil_analysis ") and atom.split()[2] == wp for atom in atoms):
                    h += 2
                else:
                    h += 4
            elif goal.startswith("communicated_rock_data"):
                wp = goal.split()[1]
                if any(atom.startswith(f"have_rock_analysis ") and atom.split()[2] == wp for atom in atoms):
                    h += 2
                else:
                    h += 4
            elif goal.startswith("communicated_image_data"):
                obj = goal.split()[1]
                mode = goal.split()[2]
                if any(atom.startswith(f"have_image ") and atom.split()[2] == obj and atom.split()[3] == mode for atom in atoms):
                    h += 2
                else:
                    h += 5
        return h
