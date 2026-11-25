### LLM time = 98.43274688720703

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
        self._init_values: Values # Not used in STRIPS domain
        self._goal_atoms: Atoms
        ##############################################################################

        # Extract all rovers from initial state
        # Assumption: rovers appear as the first argument of the 'at' predicate in the initial state.
        # This is a pragmatic way to identify rovers based on common PDDL structure and available initial data,
        # without explicitly assuming types or accessing the task definition.
        self.all_rovers = set()
        for atom in self._init_atoms:
            parts = atom.split()
            if parts[0] == "at" and len(parts) >= 2:
                self.all_rovers.add(parts[1])

    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Rover domain.

        The heuristic estimates the remaining effort by counting the number of
        pending tasks: acquiring data (sampling/imaging), calibrating cameras
        for imaging, communicating acquired data, and navigating to the lander
        communication range if needed.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state, representing an
                   estimate of the remaining actions.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values - Not used in STRIPS domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        h = 0
        # Sets to track unique data/images that still need to be acquired
        needed_have_soil = set()  # Stores 'waypoint' strings
        needed_have_rock = set()  # Stores 'waypoint' strings
        needed_have_image = set() # Stores tuple ('objective', 'mode') strings

        # Flag to check if any communication action is pending for data that is already acquired
        communication_of_existing_data_needed = False

        # 1. Categorize unachieved goals and identify needed data/images
        for goal in unachieved_goals:
            parts = goal.split()
            
            if parts[0] == "communicated_soil_data" and len(parts) == 2:
                # Goal: communicated_soil_data ?w
                wp = parts[1]
                # Check if (have_soil_analysis ?r wp) exists for any rover ?r in the current state
                soil_data_exists = any(f"have_soil_analysis {r} {wp}" in atoms for r in self.all_rovers)
                
                if soil_data_exists:
                    # Data exists, need the 'communicate_soil_data' action
                    h += 1
                    communication_of_existing_data_needed = True
                else:
                    # Data does not exist, need the 'sample_soil' action to get it
                    needed_have_soil.add(wp)

            elif parts[0] == "communicated_rock_data" and len(parts) == 2:
                # Goal: communicated_rock_data ?w
                wp = parts[1]
                # Check if (have_rock_analysis ?r wp) exists for any rover ?r in the current state
                rock_data_exists = any(f"have_rock_analysis {r} {wp}" in atoms for r in self.all_rovers)
                
                if rock_data_exists:
                    # Data exists, need the 'communicate_rock_data' action
                    h += 1
                    communication_of_existing_data_needed = True
                else:
                    # Data does not exist, need the 'sample_rock' action
                    needed_have_rock.add(wp)

            elif parts[0] == "communicated_image_data" and len(parts) == 3:
                # Goal: communicated_image_data ?o ?m
                obj = parts[1]
                mode = parts[2]
                # Check if (have_image ?r obj mode) exists for any rover ?r in the current state
                image_exists = any(f"have_image {r} {obj} {mode}" in atoms for r in self.all_rovers)
                
                if image_exists:
                    # Image exists, need the 'communicate_image_data' action
                    h += 1
                    communication_of_existing_data_needed = True
                else:
                    # Image does not exist, need the 'take_image' action
                    needed_have_image.add((obj, mode))

        # 2. Add costs for needing to acquire the data/images
        # Each needed soil sample requires a 'sample_soil' action
        h += len(needed_have_soil)
        # Each needed rock sample requires a 'sample_rock' action
        h += len(needed_have_rock)
        # Each needed image requires a 'take_image' action
        h += len(needed_have_image)

        # 3. Add cost for calibration for each needed image
        # The 'take_image' action requires a 'calibrated' camera, and calibration is consumed.
        # Assuming one calibration is needed per image that needs to be taken.
        h += len(needed_have_image)

        # 4. Add cost for navigation to lander range if communication is pending
        # If there's at least one unachieved goal whose data is ready for communication,
        # we need a rover in the lander's communication range.
        if communication_of_existing_data_needed:
            lander_waypoint = None
            # Find lander location in the current state atoms
            # Assuming there is exactly one lander based on example problems
            for atom in atoms:
                if atom.startswith("at_lander"):
                    parts = atom.split()
                    if len(parts) >= 2:
                        lander_waypoint = parts[1]
                        break 

            # Check if any rover is currently at a waypoint visible from the lander waypoint
            rover_in_lander_range = False
            if lander_waypoint:
                 for atom in atoms:
                     if atom.startswith("at ") and len(atom.split()) >= 3:
                         # Atom is "at roverX waypointY"
                         rover_wp = atom.split()[2] 
                         # Check visibility from rover_wp to lander_waypoint according to PDDL communicate precondition
                         # PDDL precondition: (visible ?x ?y) where ?x is rover_wp, ?y is lander_wp
                         if f"visible {rover_wp} {lander_waypoint}" in atoms:
                              rover_in_lander_range = True
                              break # Found a rover in range
            
            if not rover_in_lander_range:
                 h += 1 # Add cost for navigating a rover to lander communication range

        return float(h)
