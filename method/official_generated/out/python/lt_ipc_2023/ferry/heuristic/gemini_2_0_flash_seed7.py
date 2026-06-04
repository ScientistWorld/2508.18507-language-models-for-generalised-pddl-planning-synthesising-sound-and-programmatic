### LLM time = 4.299635887145996

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value


class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)

        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms

    def evaluate(self, state: State) -> float:
        """A heuristic for the Ferry domain.
        Estimates the number of actions required to reach the goal state.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms

        # Count cars not at their goal locations
        cars_wrong_location = 0
        for goal in self._goal_atoms:
            if "at" in goal:
                if goal not in atoms:
                    cars_wrong_location += 1

        # Check if the ferry is at the correct location for any car that needs to be moved
        ferry_at_correct_location = False
        for goal in self._goal_atoms:
            if "at" in goal:
                car = goal.split()[1]
                goal_location = goal.split()[2]

                initial_location = None
                for initial_atom in self._init_atoms:
                    if "at" in initial_atom and car in initial_atom:
                        initial_location = initial_atom.split()[2]
                        break

                if goal not in atoms:
                    for atom in atoms:
                        if "at-ferry" in atom and goal_location in atom:
                            ferry_at_correct_location = True
                            break
                    if ferry_at_correct_location:
                        break # No need to keep searching

        # If the ferry is not at correct location we need to account for the sail action
        sail_cost = 0
        if not ferry_at_correct_location and cars_wrong_location > 0:
            sail_cost = 1  # Heuristic for sail action

        # Each car needs at least a board and debark action
        board_debark_cost = 2 * cars_wrong_location

        # Combine the costs to estimate the number of actions
        h = board_debark_cost + sail_cost

        return h
