### LLM time = 46.237436294555664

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

        # The heuristic does not require additional precomputation in __init__

    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Rovers domain.

        Estimates the remaining steps by counting unachieved goals,
        weighted by whether the required data has been collected.
        This is a non-admissible heuristic designed for greedy best-first search.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values (not needed for this heuristic)
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        h = 0.0  # Initialize heuristic value

        # Iterate through all goal conditions that are not yet satisfied
        for goal in unachieved_goals:
            parts = goal.split()
            predicate = parts[0]

            if predicate == "communicated_soil_data":
                # Goal: Communicate soil data for a specific waypoint
                # Goal format: "communicated_soil_data <waypoint>"
                waypoint = parts[1]
                
                # Check if the soil analysis data for this waypoint has been collected by any rover
                have_data = False
                # The predicate indicating collected data is 'have_soil_analysis <rover_name> <waypoint_name>'
                for atom_str in atoms:
                    atom_parts = atom_str.split()
                    # Check if the atom matches the pattern 'have_soil_analysis ?r <waypoint>'
                    if (len(atom_parts) == 3 and
                        atom_parts[0] == "have_soil_analysis" and
                        atom_parts[2] == waypoint):
                        have_data = True
                        break # Found the required data

                # Estimate remaining cost based on whether data is collected
                if have_data:
                    # Data collected, just need to communicate.
                    # Simplified cost: Navigate to lander + Communicate (~2 actions)
                    h += 2.0
                else:
                    # Data not collected, need to collect and communicate.
                    # Simplified cost: Navigate to sample + Sample + Navigate to lander + Communicate (~4 actions)
                    h += 4.0

            elif predicate == "communicated_rock_data":
                # Goal: Communicate rock data for a specific waypoint
                # Goal format: "communicated_rock_data <waypoint>"
                waypoint = parts[1]

                # Check if the rock analysis data for this waypoint has been collected by any rover
                have_data = False
                # The predicate is 'have_rock_analysis <rover_name> <waypoint_name>'
                for atom_str in atoms:
                    atom_parts = atom_str.split()
                     # Check if the atom matches the pattern 'have_rock_analysis ?r <waypoint>'
                    if (len(atom_parts) == 3 and
                        atom_parts[0] == "have_rock_analysis" and
                        atom_parts[2] == waypoint):
                        have_data = True
                        break # Found the required data

                # Estimate remaining cost based on whether data is collected
                if have_data:
                     # Data collected, just need to communicate
                    h += 2.0
                else:
                     # Data not collected, need to collect and communicate
                    h += 4.0

            elif predicate == "communicated_image_data":
                # Goal: Communicate image data for a specific objective and mode
                # Goal format: "communicated_image_data <objective> <mode>"
                objective = parts[1]
                mode = parts[2]

                # Check if the image data for this objective/mode has been taken by any rover
                have_data = False
                 # The predicate is 'have_image <rover_name> <objective_name> <mode_name>'
                for atom_str in atoms:
                    atom_parts = atom_str.split()
                    # Check if the atom matches the pattern 'have_image ?r <objective> <mode>'
                    if (len(atom_parts) == 4 and
                        atom_parts[0] == "have_image" and
                        atom_parts[2] == objective and
                        atom_parts[3] == mode):
                        have_data = True
                        break # Found the required data

                # Estimate remaining cost based on whether data is collected
                if have_data:
                    # Data collected, just need to communicate
                    h += 2.0
                else:
                    # Data not collected, need to calibrate, take image, and communicate.
                    # Simplified cost: Navigate to cal wp + Calibrate + Navigate to img wp + Take image + Navigate to lander + Communicate (~6 actions)
                    h += 6.0 
                    
        return h
