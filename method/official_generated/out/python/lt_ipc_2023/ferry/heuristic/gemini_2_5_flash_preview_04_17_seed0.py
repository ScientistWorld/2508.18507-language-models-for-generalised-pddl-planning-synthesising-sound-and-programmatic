### LLM time = 104.64310812950134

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

        # We don't need to precompute anything substantial here for this simple heuristic.
        # Goal locations for cars can be extracted on the fly if needed,
        # or we can iterate through unachieved goals directly.
        pass


    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Ferry domain.

        Estimates the number of actions required to reach the goal based on
        the number of cars needing transport and the ferry's state.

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

        # Parse current state to find essential elements:
        ferry_loc = None
        car_on_ferry = None
        is_empty = False

        for atom in atoms:
            parts = atom.split()
            if not parts: continue # Skip potential empty strings

            if parts[0] == "at-ferry":
                ferry_loc = parts[1] # Store ferry location (optional, not strictly needed for this heuristic formula)
            elif parts[0] == "empty-ferry":
                is_empty = True
            elif parts[0] == "on":
                # Assuming ferry capacity is 1, this identifies the car currently on the ferry
                car_on_ferry = parts[1]


        h = 0
        N_at_wrong_loc = 0 # Count of cars currently at a location (not on ferry) whose 'at goal_loc' is unachieved
        car_on_ferry_needs_goal = False # Flag if the car currently on the ferry is one whose 'at goal_loc' is unachieved

        # Iterate through the unachieved goal atoms to identify cars that need movement.
        # Assuming goal atoms are primarily of the form "at car loc".
        for goal_atom_str in unachieved_goals:
            parts = goal_atom_str.split()
            if len(parts) == 3 and parts[0] == "at":
                car = parts[1]
                goal_loc = parts[2]

                # Check where this specific car (whose goal 'at' is unachieved) is currently located.
                if car == car_on_ferry:
                    # The car on the ferry is one that needs to reach its goal 'at' location.
                    # This flag ensures we account for debarking this specific car.
                    car_on_ferry_needs_goal = True
                    # Note: If multiple unachieved goals refer to the same car on the ferry,
                    # this flag will just be set to True once, which is correct as it only needs one debark.
                else:
                    # The car is not on the ferry. Since its 'at goal_loc' is unachieved,
                    # it must be located at some *other* location.
                    # This car requires a full transport trip (board, sail, debark).
                    N_at_wrong_loc += 1


        # Heuristic Calculation:

        # 1. Estimate cost for cars starting at a location and needing a full trip.
        # Each such car requires getting boarded, sailed, and debarked.
        # This is roughly 3 actions (board, sail, debark) per car trip.
        h += 3 * N_at_wrong_loc

        # 2. Estimate cost related to the ferry's state.
        if car_on_ferry is not None: # The ferry is not empty (is_empty is False is equivalent)
           if car_on_ferry_needs_goal:
             # The car currently on the ferry is one of the cars whose goal 'at' location is unachieved.
             # This car needs to be debarked at its goal location. This costs 1 action (debark).
             h += 1
             # The necessary sail action to reach the goal location is implicitly covered
             # by the overall cost structure or can be seen as part of the sequence of moves.
           else:
             # The ferry is occupied by a car, but this car is *not* one that needs to reach
             # an unachieved goal 'at' location.
             # If there are other cars waiting on land that need transport (N_at_wrong_loc > 0),
             # the ferry is blocked and must be freed by debarking the current car.
             # This debark action costs 1.
             if N_at_wrong_loc > 0:
               h += 1


        # The heuristic value must be non-negative. Our calculation ensures this.
        # At a goal state, unachieved_goals is empty, so N_at_wrong_loc = 0 and
        # car_on_ferry_needs_goal = False. A typical goal state has empty-ferry=True,
        # so car_on_ferry is None. Thus h=0 at goal.
        # The counts are finite, so h is always finite.

        return float(h)
