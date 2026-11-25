### LLM time = 77.46857738494873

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

        # Store initial state capabilities and structure needed for heuristic
        self._all_rovers = set()
        self._rover_capabilities = {} # rover -> set of task types ('soil', 'rock', 'imaging')
        self._rover_cameras = {} # rover -> set of cameras onboard
        self._camera_supports = {} # camera -> set of modes supported

        # Extract capabilities and rovers from initial atoms
        for atom in self._init_atoms:
            parts = atom.split()
            pred = parts[0]
            args = parts[1:]

            if pred == 'at' and len(args) == 2:
                # Assuming 'at rover waypoint' form
                self._all_rovers.add(args[0])
            elif pred.startswith('equipped_for_') and len(args) == 1:
                rover = args[0]
                task_type = pred.split('_')[-2] # 'soil', 'rock', 'imaging'
                self._rover_capabilities.setdefault(rover, set()).add(task_type)
                self._all_rovers.add(rover)
            elif pred == 'on_board' and len(args) == 2:
                camera, rover = args
                self._rover_cameras.setdefault(rover, set()).add(camera)
                self._all_rovers.add(rover)
            elif pred == 'supports' and len(args) == 2:
                camera, mode = args
                self._camera_supports.setdefault(camera, set()).add(mode)
            # Note: calibration_target and store_of are not directly used in heuristic calculation logic
            # but rovers involved in these predicates might also be added to _all_rovers if necessary.
            # The above predicates (at, equipped, on_board) usually cover all rovers in a valid problem.


    def evaluate(self, state: State) -> float:
        """A heuristic for the Rovers domain.

        Estimates the remaining actions by summing costs for unachieved goals.
        Cost is based on whether data is collected/image taken, and calibration status for images.
        Approximates navigation cost as 1 action.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values # Not used but required structure
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # Cache state info for efficient lookup
        soil_collected_waypoints = set()
        rock_collected_waypoints = set()
        images_taken = set() # Store as tuples (objective, mode)
        # Store modes (m) for which a suitable camera (c) on an imaging-equipped rover (r)
        # is calibrated (calibrated c r is in atoms) in the current state.
        calibrated_imaging_modes = set()

        for atom in atoms:
            parts = atom.split()
            if parts[0] == 'have_soil_analysis' and len(parts) == 3:
                soil_collected_waypoints.add(parts[2]) # waypoint
            elif parts[0] == 'have_rock_analysis' and len(parts) == 3:
                rock_collected_waypoints.add(parts[2]) # waypoint
            elif parts[0] == 'have_image' and len(parts) == 4:
                images_taken.add((parts[2], parts[3])) # (objective, mode)
            elif parts[0] == 'calibrated' and len(parts) == 3:
                c, r = parts[1:]
                # Check if this rover is equipped for imaging (from init capabilities)
                if 'imaging' in self._rover_capabilities.get(r, set()):
                    # Check if this camera is on board this rover (from init capabilities)
                    if c in self._rover_cameras.get(r, set()):
                         # Find modes supported by this camera (from init capabilities)
                         for mode in self._camera_supports.get(c, set()):
                             calibrated_imaging_modes.add(mode)

        Heuristic = 0

        # Estimate cost for each unachieved goal
        for goal in unachieved_goals:
            parts = goal.split()
            predicate = parts[0]

            if predicate == 'communicated_soil_data' and len(parts) == 2:
                w = parts[1]
                # If soil data not yet collected, estimate cost to collect it
                if w not in soil_collected_waypoints:
                    # Estimated cost: NavSample (1) + Sample (1) = 2
                    Heuristic += 2
                # Estimate cost to communicate data (whether just collected or previously held)
                # Estimated cost: NavComm (1) + Communicate (1) = 2
                Heuristic += 2

            elif predicate == 'communicated_rock_data' and len(parts) == 2:
                w = parts[1]
                # If rock data not yet collected, estimate cost to collect it
                if w not in rock_collected_waypoints:
                    # Estimated cost: NavSample (1) + Sample (1) = 2
                    Heuristic += 2
                # Estimate cost to communicate data
                # Estimated cost: NavComm (1) + Communicate (1) = 2
                Heuristic += 2

            elif predicate == 'communicated_image_data' and len(parts) == 3:
                o, m = parts[1:]
                # If image not yet taken, estimate cost to take it
                if (o, m) not in images_taken:
                    # Need to take image. Cost depends on calibration state.
                    if m in calibrated_imaging_modes:
                         # A suitable camera is already calibrated.
                         # Estimated cost: NavImg (1) + TakeImage (1) = 2
                         Heuristic += 2
                    else:
                         # No suitable camera is calibrated. Needs recalibration.
                         # Estimated cost: NavCalib (1) + Calib (1) + NavImg (1) + TakeImage (1) = 4
                         # Assuming a suitable camera exists but is not calibrated.
                         Heuristic += 4
                    # Estimate cost to communicate image
                    # Estimated cost: NavComm (1) + Communicate (1) = 2
                    Heuristic += 2

        # The calculation naturally produces non-negative integer values.
        # Since we only add finite costs for a finite number of goals, the result is finite.
        return float(Heuristic) # Return as float
