### LLM time = 132.97922468185425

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

        # Pre-process goal atoms to easily find goal locations for cars
        # that have an 'at' predicate in the overall task goal.
        # This maps a car object name to its final destination location name.
        # This is needed to know *where* a car needs to go once we identify
        # that it needs moving (based on unachieved_goals).
        self._car_goal_locations = {}
        for goal_atom in self._goal_atoms:
            if goal_atom.startswith("at "):
                parts = goal_atom.split(" ")
                car = parts[1]
                goal_loc = parts[2]
                self._car_goal_locations[car] = goal_loc

    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Ferry domain.

        Estimates the number of actions needed based on the number of cars
        that are not at their goal locations and the ferry's state.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        atoms = self.get_atoms(state.atoms)  # Current state atoms as strings
        unachieved_goals = self.get_unachieved_goals(state) # Unachieved goal atoms as strings

        # Find current ferry state (location, passenger, emptiness)
        ferry_loc = None
        car_on_ferry = None
        is_ferry_empty = False

        for atom in atoms:
            if atom.startswith("at-ferry "):
                ferry_loc = atom.split(" ")[1]
            elif atom.startswith("on "):
                car_on_ferry = atom.split(" ")[1]
            elif atom == "empty-ferry":
                is_ferry_empty = True

        h = 0
        cars_on_ferry_to_move = set()
        cars_off_ferry_to_move = set()
        current_locs_off_ferry = {} # Map car -> current_loc for off-ferry cars needing move

        # Identify cars that have an unachieved 'at' goal
        # These are the cars that need to be moved by the ferry.
        cars_with_unachieved_at_goal = set()
        for goal_atom in unachieved_goals:
             if goal_atom.startswith("at "): # An unachieved 'at' goal means this car needs to move
                  car = goal_atom.split(" ")[1]
                  cars_with_unachieved_at_goal.add(car)

        # Classify cars that need movement (i.e., have an unachieved 'at' goal)
        # based on their current state (on ferry or off ferry).
        for car in cars_with_unachieved_at_goal:
            # Check if car is currently on the ferry
            if car_on_ferry == car:
                 cars_on_ferry_to_move.add(car)
            else:
                 # Car is off the ferry. Find its current location from state atoms.
                 current_loc_car = None
                 for atom in atoms:
                     if atom.startswith(f"at {car} "):
                         current_loc_car = atom.split(" ")[2]
                         break

                 # If the car has an 'at' atom (meaning it's off the ferry)
                 # it needs moving since its 'at' goal is unachieved.
                 # current_loc_car should not be None for a valid state where car is not on ferry.
                 if current_loc_car is not None:
                      cars_off_ferry_to_move.add(car)
                      current_locs_off_ferry[car] = current_loc_car
                 # Else case (car not on ferry and no 'at' atom) should not occur in valid states.


        # --- Cost Contribution Calculation ---

        # Cost for the car currently on the ferry (if it needs to move to an 'at' goal)
        # If there is a car on the ferry AND it's one of the cars with unachieved 'at' goals
        if len(cars_on_ferry_to_move) > 0: # Ferry capacity is 1, so max 1 car
            car = list(cars_on_ferry_to_move)[0] # Get the car name

            # This car needs 1 debark action to get off the ferry.
            h += 1

            # It needs 1 sail action if the ferry isn't already at its goal location.
            # We know the goal location for this car is in self._car_goal_locations
            # because the car is in cars_with_unachieved_at_goal.
            if ferry_loc != self._car_goal_locations[car]:
                h += 1
            # After these estimated actions, this car is assumed to be at its goal location and done.

        # Cost for cars currently off the ferry that need moving
        # These are the cars in cars_off_ferry_to_move.
        # Each needs a full trip cycle: board, sail (pickup to dropoff), debark.
        # This accounts for 3 actions per car trip. This is an optimistic estimate
        # as it doesn't fully account for ferry travel between dropoff and next pickup.
        num_off_ferry_trips = len(cars_off_ferry_to_move)
        h += num_off_ferry_trips * 3

        # Cost for initial ferry move if needed
        # If the ferry is currently empty AND there are cars off-ferry needing a trip,
        # AND the ferry's current location (`ferry_loc`) is not among the pickup locations
        # required for any of these off-ferry cars, add 1 sail action cost.

        # Get the set of locations where off-ferry cars needing a trip are currently located.
        required_pickup_locs_off_ferry = set(current_locs_off_ferry.values())

        # If the ferry is empty and needs to pick up cars, and it's not at a required pickup location,
        # it will need an initial sail to get to the first pickup location.
        if is_ferry_empty and num_off_ferry_trips > 0:
            if ferry_loc not in required_pickup_locs_off_ferry:
                h += 1

        # The heuristic should always return a finite value. The calculated 'h' is always a non-negative integer.
        return float(h)
