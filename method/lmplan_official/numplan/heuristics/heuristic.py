from abc import ABC, abstractmethod

from pddl.core import Domain, Problem

from numplan.planning.state import State
from numplan.planning.task import Task


class Heuristic(ABC):
    def __init__(self, task: Task):
        self._task = task

    @abstractmethod
    def evaluate(self, state: State) -> float:
        """
        Evaluate the heuristic value for a given state.

        Args:
            state (State): The state to evaluate.

        Returns:
            float: The heuristic value for the state.
        """
        raise NotImplementedError("Heuristic evaluation not implemented.")
