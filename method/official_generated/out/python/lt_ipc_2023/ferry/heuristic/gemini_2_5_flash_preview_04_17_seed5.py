### LLM time = 105.13918137550354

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
        """Initializes the heuristic.

        Args:
            task (Task): the planning task.
        """
        super().__init__(task)

        ###### These variables are given in TaskHelper, no need to compute them ######
        self._init_atoms: Atoms
        self._init_values: Values  # Not used in this domain
        self._goal_atoms: Atoms  # Set of goal literals
        ##############################################################################

        # Precompute goal locations for easy lookup: car -> goal_location
        self._goal_locations = {}
        for goal_atom in self._goal_atoms:
            # goal_atom is a string like "at car1 loc2"
            parts = goal_atom.split()
            if len(parts) == 3 and parts[0] == "at":
                car = parts[1]
                loc = parts[2]
                self._goal_locations[car] = loc
            # Assuming goal atoms are only (at car location) for cars that need moving

    def evaluate(self, state: State) -> float:
        """Evaluates the state using the domain-dependent heuristic.

        The heuristic estimates the remaining actions required to reach the goal.
        It sums up the estimated cost for each car that is not yet at its goal:
        - For the car currently on the ferry (if any) whose goal is unachieved:
          Estimates 1 (Debark) + 1 (Sail if ferry is not at the goal location).
        - For any other car whose goal is unachieved (which must be 'at' some
          location not equal to its goal location): Estimates 3 (Board, Sail, Debark).

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms currently true in the state
        # values = self.get_values(state.values) # Values of numeric fluents (not used)
        unachieved_goals = self.get_unachieved_goals(state)  # Subset of _goal_atoms not true in state
        ##############################################################################

        # If all goals are achieved, heuristic is 0.
        if not unachieved_goals:
            return 0.0

        h = 0

        # 1. Find ferry location
        ferry_loc = None
        for atom in atoms:
            if atom.startswith("at-ferry "):
                ferry_loc = atom.split()[1]
                break
        # In a valid state reachable from init, ferry_loc must exist.

        # 2. Find car on ferry, if any
        car_on_ferry = None
        for atom in atoms:
            if atom.startswith("on "):
                car_on_ferry = atom.split()[1]
                # Assuming only one car can be "on" the ferry based on domain predicates/actions
                break

        # 3. Calculate cost contribution from the car currently on the ferry
        # If a car is on the ferry, its 'at' atom is false according to domain dynamics.
        # If this car is a goal car (has a goal location specified), and its goal is unachieved
        # (which it must be if its 'at' atom is false and it's a goal car), it needs to be
        # debarked at its goal location. This requires sailing to the goal location first if not already there.
        if car_on_ferry and car_on_ferry in self._goal_locations:
            car_on_ferry_goal_loc = self._goal_locations[car_on_ferry]
            # Check if the goal for this car is actually among the unachieved goals.
            # This check is slightly redundant given domain dynamics but makes logic explicit.
            goal_atom_on_ferry = f"at {car_on_ferry} {car_on_ferry_goal_loc}"
            if goal_atom_on_ferry in unachieved_goals:
                 # Car is on ferry and its goal is unachieved.
                 # Needs Debark (1 action).
                 # Needs Sail (1 action) if ferry is not already at its goal location.
                 h += 1 # Cost for Debark
                 if ferry_loc is not None and ferry_loc != car_on_ferry_goal_loc:
                      h += 1 # Cost for Sail

        # 4. Calculate cost contribution from cars at locations (not on ferry and not at goal)
        # These are all other cars whose goal is unachieved. Since they are not 'on'
        # the ferry, they must be 'at' some location (which is not their goal location,
        # because the goal atom "at car goal_loc" is in unachieved_goals).
        for goal_atom in unachieved_goals:
            parts = goal_atom.split()
            if len(parts) == 3 and parts[0] == "at":
                car = parts[1]
                # If this car is not the one currently on the ferry, it's at a location
                # and its goal is unachieved.
                if car != car_on_ferry:
                     # A car 'at' a location needing to reach a different goal location
                     # typically requires the ferry to:
                     # 1. Go to the car's current location (Sail).
                     # 2. Board the car (Board).
                     # 3. Go to the car's goal location (Sail).
                     # 4. Debark the car (Debark).
                     # This is a sequence of at least 3-4 actions per car.
                     # We use a base estimate of 3 actions (Board, Sail, Debark) for each such car.
                     # This is a simplification ignoring ferry movements needed to pick up
                     # the car and potential optimizations from shared locations.
                     h += 3

        # The heuristic value is always a non-negative float.
        return float(h)
