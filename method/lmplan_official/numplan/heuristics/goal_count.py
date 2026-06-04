from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State


class GoalCount(TaskHelper, Heuristic):
    def evaluate(self, state: State) -> float:
        goal = self._task.goal
        atoms = state.atoms
        values = state.values
        h = 0
        h += len(goal.pos_goals - atoms)
        h += len(goal.neg_goals & atoms)
        h += sum(num_goal.eval_error(values) for num_goal in goal.numeric_goals)

        # print(self.values_dict(values))
        # breakpoint()

        return h
