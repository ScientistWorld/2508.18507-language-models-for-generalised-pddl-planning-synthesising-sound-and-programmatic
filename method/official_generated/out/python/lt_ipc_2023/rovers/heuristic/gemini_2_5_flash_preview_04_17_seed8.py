### LLM time = 91.90404891967773

# Need to import necessary modules
from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
# The Task class type is implicitly handled by TaskHelper,
# so explicit import is not strictly needed based on the example structure.


Atoms = set[str]  # Represents a set of grounded predicates like "at rover1 waypoint1"
Values = set[tuple[str, float]]  # Represents a set of grounded functions and their values


class H(TaskHelper, Heuristic):
    """
    Domain-dependent heuristic for the Rovers domain.

    This heuristic estimates the remaining cost by summing up costs for each
    unachieved communication goal. The cost depends on whether the required
    data (soil analysis, rock analysis, or image) has already been collected
    by any rover. It adds simplified fixed costs for necessary actions
    (sample, calibrate, take_image, communicate) and implicit navigation stages.
    """
    def __init__(self, task):
        """
        Initializes the heuristic with the planning task.

        Args:
            task: The planning task object. TaskHelper will extract
                  initial state atoms, values, and goal atoms.
        """
        super().__init__(task)

        # TaskHelper automatically provides:
        # self._init_atoms: set of initial state atoms
        # self._init_values: set of initial state numeric fluents (not used in Rovers)
        # self._goal_atoms: set of goal atoms

        # This heuristic uses a simple additive structure based on unachieved goals
        # and their immediate prerequisites. No complex precomputation like graph
        # shortest paths is performed in __init__.

    def evaluate(self, state: State) -> float:
        """
        Calculates the heuristic value for the given state.

        The heuristic estimates the remaining cost to reach the goal by summing
        penalties for each unachieved goal fact. The penalty for a communication
        goal depends on whether the corresponding data (soil/rock analysis, image)
        has already been collected.

        Args:
            state (State): The current state of the world, represented by its
                           set of true atoms.

        Returns:
            float: A non-negative heuristic value. Returns 0.0 if the state
                   is a goal state.
        """
        current_atoms = state.atoms

        # The set of goal atoms is stored in self._goal_atoms.
        # Unachieved goals are the goal atoms that are not present in the current state.
        unachieved_goals = self._goal_atoms - current_atoms

        h = 0

        # If the set of unachieved goals is empty, the current state is a goal state.
        if not unachieved_goals:
            return 0.0

        # Iterate through each goal fact that is not yet achieved.
        for goal_atom in unachieved_goals:
            parts = goal_atom.split()
            predicate = parts[0] # The predicate name is the first part

            # Check the type of the unachieved communication goal
            if predicate == "communicated_soil_data":
                # Goal is to communicate soil data for a specific waypoint
                waypoint = parts[1] # The waypoint is the second part

                # We need 'have_soil_analysis' for this waypoint before communicating.
                # Check if any rover has 'have_soil_analysis' for this waypoint in the current state.
                have_analysis = False
                # Search through all atoms in the current state.
                for atom in current_atoms:
                    atom_parts = atom.split()
                    # An atom representing soil analysis is like "have_soil_analysis <rover_name> <waypoint_name>"
                    # It has 3 parts: predicate, rover, waypoint.
                    if len(atom_parts) == 3 and atom_parts[0] == "have_soil_analysis" and atom_parts[2] == waypoint:
                        have_analysis = True
                        break # Found the required analysis, no need to check other atoms for this goal.

                if not have_analysis:
                    # The soil analysis data has not been collected yet.
                    # Estimated cost includes sampling and communicating.
                    # Stages: (1) Sample action + (1) Nav to sample + (1) Communicate action + (1) Nav to comm location.
                    # Total estimated cost for this goal: 4
                    h += 4
                else:
                    # The soil analysis data has been collected.
                    # Estimated cost includes only communicating.
                    # Stages: (1) Communicate action + (1) Nav to comm location.
                    # Total estimated cost for this goal: 2
                    h += 2

            elif predicate == "communicated_rock_data":
                # Goal is to communicate rock data for a specific waypoint
                waypoint = parts[1]

                # Check if any rover has 'have_rock_analysis' for this waypoint.
                have_analysis = False
                for atom in current_atoms:
                    atom_parts = atom.split()
                     # Atom format: "have_rock_analysis <rover_name> <waypoint_name>" (3 parts)
                    if len(atom_parts) == 3 and atom_parts[0] == "have_rock_analysis" and atom_parts[2] == waypoint:
                        have_analysis = True
                        break

                if not have_analysis:
                    # Need to sample and then communicate rock data.
                    # Estimated cost: Sample (1) + Nav (1) + Communicate (1) + Nav (1) = 4
                    h += 4
                else:
                    # Have rock analysis, just need to communicate.
                    # Estimated cost: Communicate (1) + Nav (1) = 2
                    h += 2

            elif predicate == "communicated_image_data":
                # Goal is to communicate image data for a specific objective and mode
                objective = parts[1] # Objective is the second part
                mode = parts[2]      # Mode is the third part

                # Check if any rover has 'have_image' for this objective and mode.
                have_image_data = False
                for atom in current_atoms:
                     atom_parts = atom.split()
                     # Atom format: "have_image <rover_name> <objective_name> <mode_name>" (4 parts)
                     if len(atom_parts) == 4 and atom_parts[0] == "have_image" and atom_parts[2] == objective and atom_parts[3] == mode:
                         have_image_data = True
                         break

                if not have_image_data:
                    # Need to calibrate, take image, and then communicate.
                    # Estimated cost: Calibrate (1) + Nav (1) + Take image (1) + Nav (1) + Communicate (1) + Nav (1) = 6
                    # This estimation is a simplification and doesn't account for cameras/modes/calibration targets
                    # or whether recalibration is truly needed. It assumes the maximum steps required.
                    h += 6
                else:
                    # Have the image data, just need to communicate.
                    # Estimated cost: Communicate (1) + Nav (1) = 2
                    h += 2

        # The total heuristic value is the sum of estimated costs for all unachieved goals.
        # The heuristic is always a non-negative integer, returned as a float.
        return float(h)
