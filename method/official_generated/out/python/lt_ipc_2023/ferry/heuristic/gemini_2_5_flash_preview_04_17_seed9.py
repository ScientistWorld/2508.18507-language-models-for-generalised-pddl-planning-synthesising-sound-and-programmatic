### LLM time = 95.43118619918823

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
        # self._init_atoms: Atoms # Not needed in evaluate
        # self._init_values: Values # Not used in this domain
        # self._goal_atoms: Atoms # Not needed directly, use get_unachieved_goals
        ##############################################################################

    def evaluate(self, state: State) -> float:
        """A heuristic for the Ferry domain.

        This heuristic estimates the remaining cost by counting the number
        of cars that are not yet at their goal location, applying a base cost,
        and giving a discount if a car is already on the ferry.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values # Not used in this domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # The goal in this domain is typically to move all specified cars to their
        # destination locations. Unachieved goals are precisely the (at car loc)
        # atoms from the goal that are not true in the current state.

        # Count the number of cars that are not yet at their goal location.
        # Each such car corresponds to an unachieved goal of the form "at car loc_goal".
        num_misplaced_cars = len(unachieved_goals)

        # If all goals are achieved, the heuristic is 0.
        if num_misplaced_cars == 0:
            return 0.0

        # Check if a car is currently on the ferry.
        # The ferry has capacity 1, so at most one car can be "on".
        # The predicate is "on car".
        # We just need to know if any atom starts with "on ".
        is_car_on_ferry = any(atom.startswith("on ") for atom in atoms)
        num_on_ferry = 1 if is_car_on_ferry else 0

        # Estimate the cost for each misplaced car.
        # A car still at a location needs to be picked up, transported, and dropped off.
        # This sequence involves potentially sailing the ferry to the pickup location,
        # boarding, sailing to the dropoff location, and debarking. Min actions ~ 4.
        # A car already on the ferry only needs to be transported and dropped off.
        # This sequence involves sailing to the dropoff location and debarking. Min actions ~ 2.

        # Heuristic = (Number of cars needing full move) * Cost_full_move + (Number of cars on ferry) * Cost_on_ferry
        # Number of cars needing full move = num_misplaced_cars - num_on_ferry (assuming car on ferry is misplaced)
        # Using cost estimates 4 for full move and 2 for on-ferry:
        # h = (num_misplaced_cars - num_on_ferry) * 4 + num_on_ferry * 2
        # h = 4 * num_misplaced_cars - 4 * num_on_ferry + 2 * num_on_ferry
        # h = 4 * num_misplaced_cars - 2 * num_on_ferry

        # This heuristic counts the total number of cars that need to reach their goal
        # and subtracts a discount for the car already on the ferry, as it's closer
        # to being delivered. This also implicitly accounts for the fact that the ferry
        # is occupied and cannot pick up another car until the current one is delivered.

        h_value = 4 * num_misplaced_cars - 2 * num_on_ferry

        # As discussed, this value is guaranteed non-negative
        # for valid states where a car on the ferry must be one of the misplaced cars
        # in order for the state to be on a path towards achieving the goal.
        # It is finite and 0 iff the goal is reached.

        return float(h_value)
