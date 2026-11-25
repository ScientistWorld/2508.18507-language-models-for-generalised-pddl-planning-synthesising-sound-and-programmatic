### LLM time = 50.79057717323303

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

        # No complex precomputation needed for this simple heuristic

    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Rover domain.

        Estimates the remaining steps based on whether required intermediate
        data (soil/rock sample, image) has been collected for each
        unachieved communication goal.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values) # No numeric fluents in this domain in this domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        h = 0.0

        # Pre-split atoms for easier checking
        atom_parts_list = [atom.split() for atom in atoms]

        for goal_string in unachieved_goals:
            goal_parts = goal_string.split()
            predicate = goal_parts[0]
            args = goal_parts[1:]

            if predicate == "communicated_soil_data":
                # Goal: (communicated_soil_data ?w)
                # Intermediate: (have_soil_analysis ?r ?w)
                w = args[0]
                # Check if (have_soil_analysis ?r w) exists for any rover ?r
                # Look for atoms ["have_soil_analysis", ?, w]
                has_sample = any(
                    parts[0] == "have_soil_analysis" and len(parts) == 3 and parts[2] == w
                    for parts in atom_parts_list
                )
                # Cost estimate:
                # - If sample not collected: Navigate to waypoint, sample (est 3 actions), navigate to lander visible waypoint, communicate (est 2 actions). Total = 5
                # - If sample collected: Navigate to lander visible waypoint, communicate (est 2 actions). Total = 2
                h += 2 if has_sample else 5
            elif predicate == "communicated_rock_data":
                # Goal: (communicated_rock_data ?w)
                # Intermediate: (have_rock_analysis ?r ?w)
                w = args[0]
                # Check if (have_rock_analysis ?r w) exists for any rover ?r
                 # Look for atoms ["have_rock_analysis", ?, w]
                has_sample = any(
                    parts[0] == "have_rock_analysis" and len(parts) == 3 and parts[2] == w
                    for parts in atom_parts_list
                )
                # Cost estimate: Similar to soil data
                # - If sample not collected: Est 5 actions
                # - If sample collected: Est 2 actions
                h += 2 if has_sample else 5
            elif predicate == "communicated_image_data":
                # Goal: (communicated_image_data ?o ?m)
                # Intermediate: (have_image ?r ?o ?m)
                o = args[0]
                m = args[1]
                # Check if (have_image ?r o m) exists for any rover ?r
                # Look for atoms ["have_image", ?, o, m]
                has_image = any(
                    parts[0] == "have_image" and len(parts) == 4 and parts[2] == o and parts[3] == m
                    for parts in atom_parts_list
                )
                # Cost estimate:
                # - If image not taken: Navigate to calibration waypoint, calibrate (est 2), navigate to image waypoint, take image (est 2), navigate to lander visible waypoint, communicate (est 2). Total = 6
                # - If image taken: Navigate to lander visible waypoint, communicate (est 2 actions). Total = 2
                h += 2 if has_image else 6
            # Assuming all unachieved goals are communication predicates as per the domain structure.

        return h
