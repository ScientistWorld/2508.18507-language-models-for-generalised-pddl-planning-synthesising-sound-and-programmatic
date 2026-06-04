##############################################################################
# Do NOT import anything else besides the following
##############################################################################
from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value
##############################################################################


class GripperHeuristic(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)

        ###### These variables are given in TaskHelper, no need to compute them ######
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms
        ##############################################################################

        self.max_capacity = 0
        for fluent, value in self._init_values:
            if "gripper-capacity" in fluent:
                self.max_capacity += value

    def evaluate(self, state: State) -> float:
        """A heuristic for the Numeric Gripper domain.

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

        # An atom has the form "predicate arg1 ... argn". There are not brackets in constrast to PDDL.
        # A function has the form "function arg1 ... argn".
        # For example, the atom (at ball room) is represented as "at ball room".

        balls_carrying = 0
        balls_not_at_goal = 0
        for atom in atoms:
            if "carry" in atom:
                balls_carrying += 1
        for atom in unachieved_goals:
            if "at" in atom:
                balls_not_at_goal += 1

        h = 3 * balls_not_at_goal - balls_carrying + (2 * balls_not_at_goal // self.max_capacity)

        return h
