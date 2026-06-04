### LLM time = 4.055382013320923

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value


class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)

        ###### These variables are given in TaskHelper, no need to compute them ######
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms
        ##############################################################################

    def evaluate(self, state: State) -> float:
        """A heuristic for the Ferry domain.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # Count cars not at their goal locations
        cars_to_move = 0
        for goal in self._goal_atoms:
            if 'at' in goal:
                if goal not in atoms:
                    cars_to_move += 1

        # If ferry is not at the location where cars need to be picked up, count +1 move
        ferry_at_correct_location = True
        for goal in self._goal_atoms:
            if 'at' in goal:
                car = goal.split()[1]
                goal_loc = goal.split()[2]

                car_initial_location = None
                for init_atom in self._init_atoms:
                    if 'at' in init_atom and car in init_atom:
                        car_initial_location = init_atom.split()[2]
                        break

                if car_initial_location != goal_loc:
                    car_current_location = None
                    for atom in atoms:
                        if 'at' in atom and car in atom:
                            car_current_location = atom.split()[2]
                            break

                    ferry_present = False
                    for atom in atoms:
                        if 'at-ferry' in atom and car_current_location in atom:
                            ferry_present = True
                            break

        h = cars_to_move * 3  # Each car needs to be boarded, sailed, and debarked

        return h
