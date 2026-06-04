### LLM time = 323.83984756469727

from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

Atoms = set[str]
Values = set[tuple[str, float]]

class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)

    def evaluate(self, state: State) -> float:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)
        unachieved_goals = self.get_unachieved_goals(state)

        ferry_loc = None
        for a in atoms:
            if a.startswith("at-ferry "):
                ferry_loc = a.split()[1]
                break

        h = 0
        for goal in unachieved_goals:
            if not goal.startswith("at "):
                continue
            parts = goal.split()
            car = parts[1]
            goal_loc = parts[2]

            if f"on {car}" in atoms:
                if ferry_loc == goal_loc:
                    h += 1
                else:
                    h += 2
            else:
                current_loc = None
                for a in atoms:
                    if a.startswith(f"at {car} "):
                        current_loc = a.split()[2]
                        break
                if current_loc is None:
                    continue
                if ferry_loc == current_loc:
                    h += 3
                else:
                    h += 4
        return h
