### LLM time = 129.60407185554504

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
        self._init_values: Values # Not needed in this domain
        self._goal_atoms: Atoms
        ##############################################################################

        # Pre-process goal atoms to create a mapping from car names to their goal location names.
        # This map is used in evaluate() to determine if a car is at its final destination.
        self.car_goals = {}
        for atom in self._goal_atoms:
            # In the ferry domain, goal conditions for cars are typically of the form (at car location).
            if atom.startswith("at "):
                # Split the atom string into parts: ["predicate", "arg1", "arg2", ...]
                parts = atom.split()
                # Expecting exactly 3 parts for an 'at' predicate: ["at", "car_name", "location_name"]
                if len(parts) == 3:
                    predicate, car, loc = parts
                    self.car_goals[car] = loc
            # Any other types of goal predicates are ignored by this heuristic, as it focuses on moving cars.

    def evaluate(self, state: State) -> float:
        """Calculates a domain-dependent heuristic value for the given state in the Ferry domain.

        This heuristic estimates the remaining actions needed to reach the goal by summing
        estimated costs per car based on its current state (on ferry or at a location)
        and adjusting based on whether the ferry is conveniently located for the first pickup.

        Args:
            state (State): The current state of the world represented as a State object.

        Returns:
            float: A non-negative float representing the estimated number of actions
                   to reach a goal state. Returns 0.0 if the goal is already reached.
        """
        ###################### These lines must remain unchanged #####################
        # Get the set of predicate strings currently true in the state.
        atoms = self.get_atoms(state.atoms)
        # Get the set of fluent tuples (name, value) in the state (not used in the basic ferry domain).
        # values = self.get_values(state.values)
        # Get the set of goal atoms from task definition that are NOT satisfied in the current state.
        unachieved_goals = self.get_unachieved_goals(state)
        ##############################################################################

        # If there are no unachieved goal atoms, the current state is a goal state.
        if not unachieved_goals:
            return 0.0

        # --- Extract relevant information from the current state ---
        ferry_location = None # Store the current location name (str) of the ferry
        # ferry_is_empty = False # Not explicitly needed for the core heuristic logic below
        car_current_locations = {} # Dictionary mapping car name (str) to its current location name (str) if it's at a specific location
        cars_on_ferry = set() # Set of car names (str) currently on the ferry

        for atom in atoms:
            if atom.startswith("at-ferry "):
                parts = atom.split()
                # Expecting atom format: "at-ferry location_name"
                if len(parts) == 2: # Basic validation
                    ferry_location = parts[1]
            # elif atom == "empty-ferry":
            #     ferry_is_empty = True # State of ferry emptiness is implicitly known by checking cars_on_ferry
            elif atom.startswith("at "):
                parts = atom.split()
                # Expecting atom format: "at car_name location_name"
                if len(parts) == 3: # Basic validation
                    predicate, car, loc = parts
                    car_current_locations[car] = loc
            elif atom.startswith("on "):
                 parts = atom.split()
                 # Expecting atom format: "on car_name"
                 if len(parts) == 2: # Basic validation
                    predicate, car = parts
                    cars_on_ferry.add(car)

        # --- Identify cars that still need to be moved to their goal location ---
        # These are the cars whose 'at' goal predicate is in the set of unachieved goals.
        cars_to_move = set()
        for goal_atom in unachieved_goals:
             # Focus only on 'at' predicates as relevant goals for car movement
             if goal_atom.startswith("at "):
                 parts = goal_atom.split()
                 # Ensure the unachieved goal atom has the expected 'at' structure
                 if len(parts) == 3:
                    predicate, car, goal_loc = parts
                    # If this goal predicate is unachieved, the car needs to move.
                    cars_to_move.add(car)

        # If after processing unachieved goals, cars_to_move is empty, it means all relevant car goals are met.
        # This shouldn't happen if unachieved_goals was not empty initially, assuming standard ferry goals.
        # The initial check 'if not unachieved_goals: return 0.0' handles the fully solved state.

        # --- Classify cars needing movement based on their current location state ---
        # 1. Cars needing move that are currently on the ferry.
        # 2. Cars needing move that are currently at a specific location (must be a non-goal location if they need to move).
        moving_cars_on_ferry = cars_on_ferry.intersection(cars_to_move)
        # A car needs moving and is currently at a location if it's in the 'cars_to_move' set AND
        # its location is recorded in 'car_current_locations' (meaning it's not on the ferry).
        moving_cars_at_loc = {car for car in cars_to_move if car in car_current_locations}

        num_moving_cars_on_ferry = len(moving_cars_on_ferry)
        num_moving_cars_at_loc = len(moving_cars_at_loc)
        # The total number of cars that need to reach their goal location is the sum of these two counts.

        # --- Calculate the heuristic value ---
        # This heuristic estimates the number of actions based on the phase each moving car is in:
        # - A car on the ferry needing transfer requires approximately 2 actions (Sail carrying the car + Debark) to reach its goal location.
        # - A car at a location needing transfer requires approximately 4 actions (Sail to pickup + Board + Sail carrying car + Debark).
        # This counts the main actions associated with each car's transport cycle.
        h = num_moving_cars_on_ferry * 2 + num_moving_cars_at_loc * 4

        # Adjustment: Account for the potential saving of the very first 'Sail to pickup' action.
        # The first 'Sail to pickup' action (part of the 4-action cost for a car at a location)
        # is saved if there are cars waiting at locations AND the ferry is already positioned
        # at one of those pickup locations at the start of this state.
        if num_moving_cars_at_loc > 0 and ferry_location is not None:
             # Identify the specific locations where cars needing pickup are currently situated.
             pickup_locations = {car_current_locations[car] for car in moving_cars_at_loc}
             # Check if the ferry's current position matches any of these required pickup locations.
             if ferry_location in pickup_locations:
                 # If the ferry is already at a valid pickup spot for the first pickup action,
                 # subtract 1 from the heuristic value, as that initial sail is not required.
                 h -= 1

        # Ensure the heuristic returns a non-negative value.
        # The calculation should result in a non-negative number given the problem structure,
        # but this max() call serves as a safety measure.
        return max(0.0, float(h))
