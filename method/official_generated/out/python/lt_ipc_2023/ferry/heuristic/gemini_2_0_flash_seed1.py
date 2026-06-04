### LLM time = 3.1981077194213867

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
        """A heuristic for the Ferry domain.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        cars_at_wrong_location = 0
        for atom in unachieved_goals:
            if "at " in atom:
                cars_at_wrong_location += 1

        ferry_at_wrong_location = 0
        goal_ferry_locations = set()
        current_ferry_locations = set()

        for goal_atom in self._goal_atoms:
            if "at-ferry" in goal_atom:
                goal_ferry_locations.add(goal_atom.split(" ")[1])

        for atom in atoms:
            if "at-ferry" in atom:
                current_ferry_locations.add(atom.split(" ")[1])

        if not goal_ferry_locations.intersection(current_ferry_locations):
            ferry_at_wrong_location = 1

        cars_on_ferry = 0
        for atom in atoms:
            if "on" in atom:
                cars_on_ferry += 1

        h = cars_at_wrong_location + ferry_at_wrong_location + cars_on_ferry

        return h
