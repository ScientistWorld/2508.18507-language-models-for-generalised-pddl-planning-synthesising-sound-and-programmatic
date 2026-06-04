from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = tuple[str, set[tuple[str]]]
Values = tuple[str, dict[tuple[str], float]]


class GripperHeuristic(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)

        self._init_atoms: Atoms
        self._init_values: Values
        self.max_capacity = sum(v for _, v in self._init_values["gripper-capacity"].items())

    def evaluate(self, state: State) -> float:
        """A heuristic for the Numeric Gripper domain.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###### These lines must remain unchanged ######
        atoms = self.atoms_dict(state.atoms)  # Atoms
        values = self.values_dict(state.values)  # Values
        unachieved_goals = self.get_unachieved_pos_goals(state)  # Atoms
        achieved_goals = self.get_achieved_pos_goals(state)  # Atoms
        ###############################################

        balls_carrying = len(atoms["carry"])
        balls_in_room_a = len([0 for ball, loc in atoms["at"] if loc == "rooma"])

        h = 2 * balls_in_room_a + balls_carrying + (2 * balls_in_room_a // self.max_capacity)

        return h
