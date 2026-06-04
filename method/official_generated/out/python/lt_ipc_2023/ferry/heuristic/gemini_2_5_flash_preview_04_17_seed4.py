### LLM time = 100.64865684509277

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
        self._init_values: Values # Not used in this domain
        self._goal_atoms: Atoms # Used by get_unachieved_goals
        ##############################################################################

        # No specific pre-processing needed for this heuristic strategy.
        # The necessary goal information (unachieved goals) is obtained in evaluate.

    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Ferry domain.

        Estimates the minimum number of actions required to move each car
        that is not at its goal location. It considers the current ferry
        position and state but does not fully model the contention for
        the single ferry. It sums up the minimum actions required for
        each unachieved car goal assuming the ferry becomes available
        as needed.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms in the current state
        # values = self.get_values(state.values)  # Numeric values (not used)
        unachieved_goals = self.get_unachieved_goals(state) # Goal atoms not true in the state
        ##############################################################################

        ferry_location = None
        car_on_ferry = None # Store the name of the car on the ferry, if any
        car_location = {} # Map car_name to location_name for cars currently at locations

        # Parse current state atoms to find ferry position, who is on the ferry, and car locations
        for atom in atoms:
            if atom.startswith("at-ferry "):
                ferry_location = atom.split()[1]
            elif atom.startswith("on "):
                # The PDDL says (on ?c - car), so atom is "on car_name"
                car_on_ferry = atom.split()[1]
            elif atom.startswith("at "):
                # Atom is "at car_name loc_name"
                parts = atom.split()
                if len(parts) == 3:
                    car_name = parts[1]
                    loc_name = parts[2]
                    car_location[car_name] = loc_name

        # Calculate heuristic based on cars whose goal location is not achieved
        h = 0

        # Iterate through unachieved goal atoms of the form "at car_name goal_loc"
        for goal_atom in unachieved_goals:
            parts = goal_atom.split()
            # Ensure the unachieved goal atom is an 'at' predicate for a car
            if len(parts) == 3 and parts[0] == "at":
                car_name = parts[1]
                goal_loc = parts[2]

                # This car_name is not at its goal_loc (because goal_atom is in unachieved_goals).
                # Find its current state (on ferry or at another location).
                is_on_ferry = (car_on_ferry == car_name)
                current_loc = car_location.get(car_name) # Location if at a location, None otherwise

                # Calculate cost contribution for this car
                if is_on_ferry:
                    # Car is on the ferry. It needs to sail to goal_loc and debark.
                    # Cost: 1 (debark) + 1 (sail if ferry is not already at goal_loc)
                    h += 1 # Cost for debark action
                    if ferry_location != goal_loc:
                        h += 1 # Cost for sail action
                elif current_loc is not None:
                     # Car is at a location (current_loc), and since goal_atom is unachieved, current_loc != goal_loc.
                     # Car needs to be boarded, sailed, and debarked.
                     # Cost: 1 (board) + 1 (sail to goal) + 1 (debark) = 3
                     # Plus 1 for initial sail if ferry is not already at current_loc (pickup location)
                     h += 3 # Cost for board, sail (with car), debark actions
                     if ferry_location != current_loc:
                         h += 1 # Cost for initial sail (empty ferry) to pickup location
                # else: Car has an unachieved goal but isn't on ferry or at any location.
                # Based on domain structure and problem generation, cars with goals
                # typically start at some location or on the ferry. Assuming this
                # case doesn't need special handling beyond not contributing to
                # the sum, as it shouldn't occur in valid states.

        return float(h)
