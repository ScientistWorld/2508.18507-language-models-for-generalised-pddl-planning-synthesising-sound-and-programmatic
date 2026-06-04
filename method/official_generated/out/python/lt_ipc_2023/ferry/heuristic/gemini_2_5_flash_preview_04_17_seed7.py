### LLM time = 59.97143745422363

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
        # self._init_atoms: Atoms
        # self._init_values: Values
        # self._goal_atoms: Atoms
        ##############################################################################

        # The heuristic for this domain focuses on achieving the goal locations for cars.
        # Access to the specific goal atoms is needed, but this is handled
        # by self.get_unachieved_goals(state) during evaluation.
        # No specific initialization is required for this heuristic's state.
        pass


    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Ferry domain.

        This heuristic estimates the cost to reach the goal by counting the number
        of cars that are not at their required goal location and estimating the
        actions needed to move them sequentially.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        # Get the set of goal literals that are not satisfied in the current state.
        # For the Ferry domain, goals are typically (at <car> <location>).
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms

        # The state's full atom set and numeric values (not used in Ferry)
        # are available but not needed for this heuristic calculation.
        # atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values
        ##############################################################################

        # The primary goal in the Ferry domain problems is to move cars
        # to specified locations, expressed as (at car location) predicates.
        # We count how many of these goal predicates are not yet satisfied
        # in the current state. Each such unachieved goal corresponds to
        # a car that is not at its final destination location.

        misplaced_cars_count = 0
        for goal_atom in unachieved_goals:
            # Goal atoms in this domain primarily define car locations,
            # formatted as "at <car-object> <location-object>".
            # We identify these unachieved goal literals by checking their structure.
            parts = goal_atom.split()
            if len(parts) == 3 and parts[0] == "at":
                 # This confirms the literal is an 'at' predicate with two arguments,
                 # consistent with a car location goal.
                 misplaced_cars_count += 1

        # Heuristic value calculation:
        # We need to move 'misplaced_cars_count' cars.
        # A simple, non-admissible estimate assumes a sequential process:
        # For each car, the ferry must potentially:
        # 1. Sail to the car's current location. (1 action)
        # 2. Board the car. (1 action)
        # 3. Sail to the car's goal location. (1 action)
        # 4. Debark the car. (1 action)
        # This is 4 actions per car trip in this simplified model.
        # However, if we transport N cars sequentially, there are N board actions,
        # N debark actions, and N sail actions carrying a car. Total 3*N.
        # Additionally, the ferry may need to sail N-1 times between dropping off
        # one car and picking up the next.
        # Total estimated actions: 3*N + (N-1) = 4*N - 1 for N > 0.
        # If no cars are misplaced (N=0), the goal is met, and the heuristic is 0.

        if misplaced_cars_count == 0:
            # All relevant goal predicates (car locations) are satisfied.
            h = 0
        else:
            # Apply the derived formula for N > 0 misplaced cars.
            # This formula provides a reasonable greedy estimate of the remaining steps.
            h = 4 * misplaced_cars_count - 1

        # The heuristic must return a float. The calculated value is always non-negative.
        return float(h)
