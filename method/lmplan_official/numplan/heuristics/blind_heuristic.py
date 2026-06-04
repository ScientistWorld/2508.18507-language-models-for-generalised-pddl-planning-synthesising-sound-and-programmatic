from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State


class BlindHeuristic(Heuristic):
    def evaluate(self, state: State) -> float:
        return 0
