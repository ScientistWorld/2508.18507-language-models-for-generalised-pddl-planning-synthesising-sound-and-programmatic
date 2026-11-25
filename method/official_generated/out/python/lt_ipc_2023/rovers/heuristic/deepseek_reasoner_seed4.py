### LLM time = 464.39723443984985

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

        self.lander_waypoint = None
        self.visible = set()
        for atom in self._init_atoms:
            if atom.startswith("at_lander "):
                parts = atom.split()
                self.lander_waypoint = parts[2]
            elif atom.startswith("visible "):
                parts = atom.split()
                self.visible.add((parts[1], parts[2]))

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        h = 0.0

        for goal in unachieved_goals:
            parts = goal.split()
            if parts[0] == 'communicated_soil_data':
                w = parts[1]
                found = False
                for atom in atoms:
                    if atom.startswith("have_soil_analysis ") and atom.endswith(f" {w}"):
                        rover = atom.split()[1]
                        for pos_atom in atoms:
                            if pos_atom.startswith(f"at {rover} "):
                                current_pos = pos_atom.split()[2]
                                if (current_pos, self.lander_waypoint) in self.visible:
                                    found = True
                                    break
                        if found:
                            break
                if found:
                    h += 1
                else:
                    if any(atom.startswith("have_soil_analysis ") and atom.endswith(f" {w}") for atom in atoms):
                        h += 2
                    else:
                        if f"at_soil_sample {w}" in atoms:
                            h += 4
                        else:
                            h += 2
            elif parts[0] == 'communicated_rock_data':
                w = parts[1]
                found = False
                for atom in atoms:
                    if atom.startswith("have_rock_analysis ") and atom.endswith(f" {w}"):
                        rover = atom.split()[1]
                        for pos_atom in atoms:
                            if pos_atom.startswith(f"at {rover} "):
                                current_pos = pos_atom.split()[2]
                                if (current_pos, self.lander_waypoint) in self.visible:
                                    found = True
                                    break
                        if found:
                            break
                if found:
                    h += 1
                else:
                    if any(atom.startswith("have_rock_analysis ") and atom.endswith(f" {w}") for atom in atoms):
                        h += 2
                    else:
                        if f"at_rock_sample {w}" in atoms:
                            h += 4
                        else:
                            h += 2
            elif parts[0] == 'communicated_image_data':
                o, m = parts[1], parts[2]
                found = False
                for atom in atoms:
                    if atom.startswith("have_image ") and f" {o} {m}" in atom:
                        rover = atom.split()[1]
                        for pos_atom in atoms:
                            if pos_atom.startswith(f"at {rover} "):
                                current_pos = pos_atom.split()[2]
                                if (current_pos, self.lander_waypoint) in self.visible:
                                    found = True
                                    break
                        if found:
                            break
                if found:
                    h += 1
                else:
                    if any(atom.startswith("have_image ") and f" {o} {m}" in atom for atom in atoms):
                        h += 2
                    else:
                        h += 5
        return h
