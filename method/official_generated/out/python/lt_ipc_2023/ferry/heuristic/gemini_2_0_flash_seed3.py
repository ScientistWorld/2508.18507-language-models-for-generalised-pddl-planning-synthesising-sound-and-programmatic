### LLM time = 2.986544132232666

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

        board_actions = 0
        debark_actions = 0
        sail_actions = 0

        cars_on_ferry = 0
        for atom in atoms:
            if "on" in atom:
                cars_on_ferry += 1

        cars_at_wrong_location = 0
        for atom in unachieved_goals:
            if "at" in atom:
                cars_at_wrong_location += 1

        if cars_on_ferry > 0:
            debark_actions = cars_on_ferry

        board_actions = cars_at_wrong_location

        current_ferry_location = None
        for atom in atoms:
            if "at-ferry" in atom:
                current_ferry_location = atom.split()[1]
                break

        needed_locations = set()
        for atom in unachieved_goals:
            if "at" in atom:
                needed_locations.add(atom.split()[2])

        if current_ferry_location is not None:
          if current_ferry_location in needed_locations:
            needed_locations.remove(current_ferry_location)

        sail_actions = len(needed_locations)

        h = board_actions + debark_actions + sail_actions

        return h
