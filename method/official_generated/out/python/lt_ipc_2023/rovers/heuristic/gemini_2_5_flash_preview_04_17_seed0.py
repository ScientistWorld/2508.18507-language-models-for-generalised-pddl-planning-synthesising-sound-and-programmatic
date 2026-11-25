### LLM time = 54.53135967254639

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

        # No specific precomputation needed for this heuristic beyond TaskHelper


    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Rover domain.

        Estimates the remaining steps by counting unachieved communication goals
        and estimating the cost based on whether the required data (sample/image)
        has already been collected.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values - not used in this heuristic
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # Sum of estimated costs for each unachieved top-level goal
        total_cost = 0.0

        # Iterate through each goal atom that is not yet achieved
        for goal_atom in unachieved_goals:
            parts = goal_atom.split(' ')
            predicate = parts[0]

            if predicate == "communicated_soil_data":
                # Goal: communicate soil data for a waypoint
                # Example: "communicated_soil_data waypoint10"
                waypoint = parts[1]
                
                # Check if have_soil_analysis for this waypoint exists for any rover
                found_have_soil = False
                # Iterate through the current state atoms
                for state_atom in atoms:
                    state_parts = state_atom.split(' ')
                    # Atom format: "have_soil_analysis <rover> <waypoint>"
                    # We check if the predicate is "have_soil_analysis", it has 3 parts (pred, rover, waypoint),
                    # and the waypoint matches the goal waypoint.
                    if (len(state_parts) == 3 and
                        state_parts[0] == "have_soil_analysis" and
                        state_parts[2] == waypoint):
                        found_have_soil = True
                        break # Found the required data, no need to check other atoms for this goal

                if found_have_soil:
                    # Data is collected, need to navigate to lander and communicate
                    # Estimated minimum cost: navigate_to_lander (1 action) + communicate (1 action) = 2
                    total_cost += 2.0
                else:
                    # Data is not collected. Need to collect (sample), navigate to sample,
                    # navigate to lander, and communicate.
                    # Estimated minimum cost: navigate_to_sample (1) + sample (1) + navigate_to_lander (1) + communicate (1) = 4
                    # This simplifies navigation costs and assumes an equipped rover with an empty store is available.
                    total_cost += 4.0

            elif predicate == "communicated_rock_data":
                # Goal: communicate rock data for a waypoint
                # Example: "communicated_rock_data waypoint3"
                waypoint = parts[1]

                # Check if have_rock_analysis for this waypoint exists for any rover
                found_have_rock = False
                # Iterate through the current state atoms
                for state_atom in atoms:
                    state_parts = state_atom.split(' ')
                    # Atom format: "have_rock_analysis <rover> <waypoint>"
                    # We check if the predicate is "have_rock_analysis", it has 3 parts (pred, rover, waypoint),
                    # and the waypoint matches the goal waypoint.
                    if (len(state_parts) == 3 and
                        state_parts[0] == "have_rock_analysis" and
                        state_parts[2] == waypoint):
                        found_have_rock = True
                        break # Found the required data, no need to check other atoms for this goal

                if found_have_rock:
                    # Data is collected, need to navigate to lander and communicate
                    # Estimated minimum cost: navigate_to_lander (1 action) + communicate (1 action) = 2
                    total_cost += 2.0
                else:
                    # Data is not collected. Need to collect (sample), navigate to sample,
                    # navigate to lander, and communicate.
                    # Estimated minimum cost: navigate_to_sample (1) + sample (1) + navigate_to_lander (1) + communicate (1) = 4
                    # This simplifies navigation costs and assumes an equipped rover with an empty store is available.
                    total_cost += 4.0

            elif predicate == "communicated_image_data":
                # Goal: communicate image data for an objective and mode
                # Example: "communicated_image_data objective9 colour"
                objective = parts[1]
                mode = parts[2]

                # Check if have_image for this objective and mode exists for any rover
                found_have_image = False
                 # Iterate through the current state atoms
                for state_atom in atoms:
                    state_parts = state_atom.split(' ')
                    # Atom format: "have_image <rover> <objective> <mode>"
                    # We check if the predicate is "have_image", it has 4 parts (pred, rover, obj, mode),
                    # and the objective and mode match the goal objective and mode.
                    if (len(state_parts) == 4 and
                        state_parts[0] == "have_image" and
                        state_parts[2] == objective and
                        state_parts[3] == mode):
                        found_have_image = True
                        break # Found the required data, no need to check other atoms for this goal

                if found_have_image:
                    # Image is taken, need to navigate to lander and communicate
                    # Estimated minimum cost: navigate_to_lander (1 action) + communicate (1 action) = 2
                    total_cost += 2.0
                else:
                    # Image is not taken. Need to calibrate, navigate to calibrate,
                    # navigate to image location, take image, navigate to lander, and communicate.
                    # Estimated minimum cost: navigate_to_calibrate (1) + calibrate (1) + navigate_to_image (1) + take_image (1) + navigate_to_lander (1) + communicate (1) = 6
                    # This is a simplified estimate assuming calibration is needed if the final image is not taken,
                    # and assumes an equipped rover with a suitable camera is available and calibration/image waypoints are reachable.
                    total_cost += 6.0

            # Ignore other potential goal predicates if any. The heuristic focuses only on the
            # communication goals specified in the problem. If unachieved_goals contains
            # something else, it won't affect the heuristic value calculation here.

        return total_cost
