### LLM time = 63.761253118515015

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
        self._init_values: Values # This domain has no numeric fluents, so this will be empty
        self._goal_atoms: Atoms
        ##############################################################################

        # No complex initialization needed for this heuristic as it primarily
        # operates on the current state and unachieved goals, which are accessed
        # via methods accepting the state object.

    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Ferry domain.

        Estimates the cost by summing up required conceptual actions per ungoaled car,
        distinguishing between cars on the ferry and cars at a location.

        The heuristic value is calculated as:
        3 * (number of ungoaled cars currently at a location)
        + 2 * (number of ungoaled cars currently on the ferry)

        This loosely estimates:
        - 3 actions (board, sail, debark) needed for each ungoaled car not on the ferry.
        - 2 actions (sail, debark) needed for each ungoaled car already on the ferry.
        Sail is counted as 1 action, regardless of distance. This is a simple relaxation.
        The heuristic assumes ferry capacity is effectively 1, as implied by the domain structure.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        # For the Ferry domain, there are no numeric fluents, so state.values
        # and the resulting 'values' set will be empty.
        values = self.get_values(state.values)  # Values
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        n_on_ferry = 0
        n_at_loc = 0

        # Iterate through unachieved goal atoms.
        # In this domain, goal atoms specify the final location of cars.
        # An unachieved goal "at car loc_goal" means 'car' is not at 'loc_goal'
        # in the current state, but needs to be.
        for goal_atom in unachieved_goals:
            # goal_atom is a string representation like "at car1 loc2"
            parts = goal_atom.split()
            # We are interested in the car object name, which is the second part.
            car = parts[1] # This is the car object name (string)
            # parts[0] is "at", parts[2] is the goal location name (string)

            # Check the current state's atoms to see if this specific ungoaled car
            # is currently on the ferry. The predicate for this is "on car".
            on_ferry_atom = f"on {car}"
            if on_ferry_atom in atoms:
                # This ungoaled car is currently on the ferry.
                # It needs to be sailed to its destination and then debarked.
                # We assign a conceptual cost of 2 actions (sail + debark).
                n_on_ferry += 1
            else:
                # This ungoaled car is not on the ferry.
                # It must be at some location.
                # It needs to be boarded, sailed to its destination, and debarked.
                # We assign a conceptual cost of 3 actions (board + sail + debark).
                n_at_loc += 1

        # Calculate the heuristic value based on the counts.
        # The coefficients reflect the minimum number of conceptual steps needed
        # for a car in each state to reach its goal, ignoring dependencies like
        # the ferry being empty or exact sail distances.
        h_value = 3 * n_at_loc + 2 * n_on_ferry

        # The number of ungoaled cars is finite. The counts n_at_loc and n_on_ferry
        # are thus finite and non-negative. The heuristic value will always be
        # a finite, non-negative float.
        return float(h_value)
