### LLM time = 144.0838680267334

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

    def evaluate(self, state: State) -> float:
        """A heuristic for the Ferry domain.

        Estimates the number of actions (board, debark, sail) required to reach
        the goal state from the current state.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values (Not needed in this domain)
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # If goal is achieved, heuristic is 0.
        if not unachieved_goals:
            return 0.0

        # Find current ferry location and car on ferry
        loc_ferry = None
        car_on_ferry = None

        for atom in atoms:
            if atom.startswith("at-ferry "):
                loc_ferry = atom.split()[1]
            elif atom.startswith("on "):
                car_on_ferry = atom.split()[1]

        # Find cars that need to reach their goal location
        # Map car -> goal_loc for cars needing move
        cars_to_move_goal = {}
        # Map car -> current_loc for cars on land that need moving
        car_current_loc_on_land = {}

        for goal_atom in self._goal_atoms:
            if goal_atom.startswith("at "):
                parts = goal_atom.split()
                if len(parts) == 3: # Atom format is "at car loc"
                     car, goal_loc = parts[1], parts[2]
                     # Check if this goal is unachieved
                     if goal_atom in unachieved_goals:
                          cars_to_move_goal[car] = goal_loc

                          # Find current location in state atoms
                          is_on_ferry = False
                          for atom in atoms:
                              if atom == f"on {car}":
                                  is_on_ferry = True
                                  break
                              if atom.startswith(f"at {car} "):
                                  parts = atom.split()
                                  car_current_loc_on_land[car] = parts[2] # Store location only if car is currently on land
                                  break
                          # Note: If car is not on ferry and not found on land, the state might be invalid
                          # or the car's initial location was not specified in _init_atoms for cars that need moving.
                          # We assume valid states arising from plan execution will have the car either 'on' or 'at' a location.


        h = 0.0

        # Identify if the car currently on the ferry is one that needs moving
        car_on_ferry_needs_move = None
        if car_on_ferry is not None and car_on_ferry in cars_to_move_goal:
            car_on_ferry_needs_move = car_on_ferry

        # Cost for the car currently on the ferry, if it needs moving
        ferry_loc_after_on_ferry = loc_ferry # Where the ferry is left after handling the car on board (initially is current ferry loc)
        if car_on_ferry_needs_move is not None:
            goal_loc = cars_to_move_goal[car_on_ferry_needs_move]
            h += 1.0 # This car needs a Debark action
            if loc_ferry != goal_loc:
                h += 1.0 # Ferry needs to Sail to its goal location
            ferry_loc_after_on_ferry = goal_loc # Ferry will be at the goal location after debarking

        # Identify cars on land that need moving
        # These are cars in cars_to_move_goal that are not the car currently on the ferry (if any).
        cars_on_land_to_move = [c for c in cars_to_move_goal if c != car_on_ferry_needs_move]
        num_land_cars = len(cars_on_land_to_move)

        # Cost for board and debark actions for cars on land
        h += num_land_cars * 1.0 # Each land car needs a Board action
        h += num_land_cars * 1.0 # Each land car needs a Debark action

        # Cost for sail actions for cars on land
        # Each land car trip (pickup location -> dropoff location) minimally requires 2 sails
        # in sequence: Sail to pickup, Board, Sail to dropoff, Debark.
        # Assuming sequential trips due to capacity 1, the ferry needs to visit:
        # (ferry_loc_after_on_ferry) -> L1 -> G1 -> L2 -> G2 -> ... -> Ln -> Gn
        # The number of sails is the number of segments in this path.
        # There are num_land_cars pairs of (L_i, G_i).
        # The path is Start -> L1 (1 sail), L1 -> G1 (1 sail), G1 -> L2 (1 sail), L2 -> G2 (1 sail), ... Gn-1 -> Ln (1 sail), Ln -> Gn (1 sail).
        # This is 1 + 2 * num_land_cars sails, assuming L_i+1 != G_i.
        # A simpler count is just 2 sails per land car trip: L->G and G->next_L (or L->G and Start->L for the first).
        # Total sails = 2 * num_land_cars.
        h += num_land_cars * 2.0 # 2 sails per land car trip

        # Potential saving on the first sail for land cars phase
        # If the ferry (at ferry_loc_after_on_ferry) is already at a pickup location
        # for one of the land cars, the first sail (ferry_loc_after_on_ferry -> L1) is saved.
        # We can save at most 1 such sail.
        PickupLocs = set(car_current_loc_on_land.get(c) for c in cars_on_land_to_move if c in car_current_loc_on_land) # Get pickup locs for cars on land that need moving

        if num_land_cars > 0 and ferry_loc_after_on_ferry in PickupLocs:
             # Save 1 sail because the ferry is already at a required pickup location.
             # The sequence essentially starts from L1, G1, L2, G2... needing 2*N_land sails.
             h -= 1.0


        return max(0.0, h) # Ensure heuristic is non-negative (should be already)
