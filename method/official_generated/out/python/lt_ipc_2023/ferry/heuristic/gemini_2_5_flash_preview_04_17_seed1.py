### LLM time = 76.6742115020752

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


class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)

        ###### These variables are given in TaskHelper, no need to compute them ######
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms
        ##############################################################################

        # Domain-specific initialization if needed
        # No specific initialization needed for this simple heuristic

    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Ferry domain.

        Estimates the number of actions required to reach the goal.
        A simple greedy heuristic that counts cars not at their goal
        and multiplies by an estimated cost per car movement.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state. Always finite.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # In the Ferry domain, the goal is typically a conjunction of (at car loc)
        # predicates.
        # The `unachieved_goals` set contains exactly these (at car loc) predicates
        # from the goal that are not currently true in the `state.atoms`.
        # The number of unachieved goal atoms directly corresponds to the number of
        # cars that are not yet at their final destination, assuming each car
        # has a unique goal location and the goal only concerns car locations.

        num_cars_not_at_goal = len(unachieved_goals)

        # To move a car from its current location to its goal location typically
        # involves the following core sequence of actions:
        # 1. Board the car onto the ferry.
        # 2. Sail the ferry to the goal location.
        # 3. Debark the car at the goal location.
        # This sequence requires a minimum of 3 actions per car movement,
        # plus potentially additional actions (like sailing the ferry to the
        # pickup location or debarking another car) depending on the current state.
        # A simple heuristic can estimate the remaining cost by multiplying the
        # number of cars still needing to reach their goal by this minimum/average
        # cost per car movement.

        estimated_actions_per_car = 3

        # The heuristic value is the estimated total actions required, which is
        # the sum of estimated actions for each car that needs to reach its goal.

        h = estimated_actions_per_car * num_cars_not_at_goal

        # The number of unachieved goals is always finite (bounded by the total
        # number of cars). Therefore, the heuristic value h will always be finite.

        return float(h)
