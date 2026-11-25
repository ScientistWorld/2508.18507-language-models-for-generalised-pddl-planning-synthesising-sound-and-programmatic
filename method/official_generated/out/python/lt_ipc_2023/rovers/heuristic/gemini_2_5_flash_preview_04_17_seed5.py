### LLM time = 153.82913947105408

##############################################################################
# Do NOT import anything else besides the following
##############################################################################
from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
##############################################################################

Atoms = set[str]  # "predicate arg1 ... argn"

class H(TaskHelper, Heuristic):
    def __init__(self, task):
        super().__init__(task)

        ###### These variables are given in TaskHelper, no need to compute them ######
        # self._init_atoms: Atoms
        # self._init_values: Values # Not used in this domain
        # self._goal_atoms: Atoms
        ##############################################################################

        # Pre-process any static information from the initial state/task if needed
        # This heuristic is simple and extracts needed info on the fly in evaluate.
        pass


    def _extract_state_info(self, atoms: Atoms):
        """Extracts relevant information from the set of atoms."""
        rover_has_soil = {} # rover -> set of waypoints
        rover_has_rock = {} # rover -> set of waypoints
        rover_has_image = {} # rover -> set of (objective, mode)
        rover_equipped_imaging = set() # set of rovers
        camera_on_board = {} # camera -> rover
        camera_supports = {} # camera -> set of modes
        camera_calibrated = set() # This will store (camera, rover) tuples

        for atom in atoms:
            parts = atom.split()
            predicate = parts[0]

            if predicate == "have_soil_analysis":
                rover, waypoint = parts[1], parts[2]
                if rover not in rover_has_soil: rover_has_soil[rover] = set()
                rover_has_soil[rover].add(waypoint)
            elif predicate == "have_rock_analysis":
                rover, waypoint = parts[1], parts[2]
                if rover not in rover_has_rock: rover_has_rock[rover] = set()
                rover_has_rock[rover].add(waypoint)
            elif predicate == "have_image":
                rover, objective, mode = parts[1], parts[2], parts[3]
                if rover not in rover_has_image: rover_has_image[rover] = set()
                rover_has_image[rover].add((objective, mode))
            elif predicate == "equipped_for_imaging":
                rover_equipped_imaging.add(parts[1])
            elif predicate == "on_board":
                camera, rover = parts[1], parts[2]
                camera_on_board[camera] = rover
            elif predicate == "supports":
                camera, mode = parts[1], parts[2]
                if camera not in camera_supports: camera_supports[camera] = set()
                camera_supports[camera].add(mode)
            elif predicate == "calibrated":
                # Calibration status is specific to a camera on a rover
                camera, rover = parts[1], parts[2]
                camera_calibrated.add((camera, rover))

        return (rover_has_soil, rover_has_rock, rover_has_image,
                rover_equipped_imaging, camera_on_board, camera_supports,
                camera_calibrated)


    def evaluate(self, state: State) -> float:
        """A domain-dependent heuristic for the Rover domain.

        Estimates the cost based on unachieved goals, counting necessary actions
        (sample/image/calibrate/communicate) and adding a simple proxy cost for
        required navigation steps for each goal type.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        if not unachieved_goals:
            return 0

        (rover_has_soil, rover_has_rock, rover_has_image,
         rover_equipped_imaging, camera_on_board, camera_supports,
         camera_calibrated) = self._extract_state_info(atoms)

        h = 0

        # Store which goals of each type are unachieved
        unachieved_soil_waypoints = set()
        unachieved_rock_waypoints = set()
        unachieved_image_goals_set = set() # Set of (objective, mode) tuples

        for goal in unachieved_goals:
            parts = goal.split()
            predicate = parts[0]
            if predicate == "communicated_soil_data":
                unachieved_soil_waypoints.add(parts[1])
            elif predicate == "communicated_rock_data":
                unachieved_rock_waypoints.add(parts[1])
            elif predicate == "communicated_image_data":
                unachieved_image_goals_set.add((parts[1], parts[2]))

        # --- Soil Goals ---
        for waypoint in unachieved_soil_waypoints:
            # To communicate, we need the sample data.
            h += 1 # communicate action is needed

            # Check if sample is already collected by any rover
            sample_collected = False
            for r, waypoints in rover_has_soil.items():
                if waypoint in waypoints:
                    sample_collected = True
                    break

            if not sample_collected:
                # If sample is not collected, we need to sample it.
                h += 1 # sample_soil action is needed
                # Sampling requires navigating to the waypoint.
                h += 1 # nav proxy for sample (go to waypoint)

            # Communication requires navigating to the lander.
            h += 1 # nav proxy for communicate (go to lander)


        # --- Rock Goals ---
        for waypoint in unachieved_rock_waypoints:
            # To communicate, we need the rock data.
            h += 1 # communicate action is needed

            # Check if sample is already collected
            sample_collected = False
            for r, waypoints in rover_has_rock.items():
                 if waypoint in waypoints:
                      sample_collected = True
                      break
            if not sample_collected:
                 # If sample is not collected, we need to sample it.
                 h += 1 # sample_rock action is needed
                 # Sampling requires navigating to the waypoint.
                 h += 1 # nav proxy for sample (go to waypoint)

            # Communication requires navigating to the lander.
            h += 1 # nav proxy for communicate (go to lander)


        # --- Image Goals ---
        for objective, mode in unachieved_image_goals_set:
             # To communicate, we need the image data.
             h += 1 # communicate action is needed

             # Check if image is already taken
             image_taken = False
             for r, images in rover_has_image.items():
                  if (objective, mode) in images:
                       image_taken = True
                       break

             if not image_taken:
                  # If image is not taken, we need to take it.
                  h += 1 # take_image action is needed
                  # Taking an image requires navigating to a visible_from waypoint.
                  h += 1 # nav proxy for image (go to visible_from waypoint)

                  # Check if calibration is needed for this mode 'm'.
                  # Calibration is needed if no *suitable* camera on *any* suitable rover is calibrated.
                  # Suitable camera on suitable rover: rover is equipped for imaging, camera is on board that rover, camera supports mode.
                  suitable_calibrated_camera_found = False
                  # Iterate through calibrated camera-rover pairs (camera, rover)
                  for camera, rover in camera_calibrated:
                       # Check if this calibrated camera is on a rover that can image AND supports the required mode
                       if rover in rover_equipped_imaging and \
                          camera_on_board.get(camera) == rover and \
                          mode in camera_supports.get(camera, set()):
                           suitable_calibrated_camera_found = True
                           break # Found at least one suitable calibrated camera

                  if not suitable_calibrated_camera_found:
                       # If no suitable camera is calibrated, we need to calibrate one.
                       h += 1 # calibrate action is needed
                       # Calibration requires navigating to a visible_from calibration_target waypoint.
                       h += 1 # nav proxy for calibrate (go to visible_from target waypoint)

             # Communication requires navigating to the lander.
             h += 1 # nav proxy for communicate (go to lander)


        return h
