### LLM time = 95.35471510887146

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

        # Precompute relevant information from initial state atoms
        self._rovers = set()
        self._imaging_equipped = set()
        self._rover_cameras = {} # rover -> set(cameras)
        self._camera_supports = {} # camera -> set(modes)
        # Stores relevant (rover, camera) pairs capable of taking images for each mode
        self._relevant_image_pairs_by_mode = {} # mode -> set((rover, camera))

        for atom in self._init_atoms:
            parts = atom.split()
            if not parts:
                continue # Skip empty strings if any

            predicate = parts[0]
            args = parts[1:]

            # Collect all rovers appearing in relevant predicates in init
            if predicate in {"at", "equipped_for_soil_analysis", "equipped_for_rock_analysis", "equipped_for_imaging"}:
                if len(args) > 0:
                    self._rovers.add(args[0]) # e.g., "at rover1 waypoint1" -> rover1
            elif predicate == "store_of":
                if len(args) > 1:
                    self._rovers.add(args[1]) # e.g., "store_of store1 rover1" -> rover1
            elif predicate in {"have_rock_analysis", "have_soil_analysis", "have_image", "calibrated"}:
                 if len(args) > 1:
                      self._rovers.add(args[1]) # e.g., "have_soil_analysis rover1 waypoint4" -> rover1, "calibrated camera1 rover1" -> rover1

            # Collect imaging capabilities
            if predicate == "equipped_for_imaging" and len(args) == 1:
                self._imaging_equipped.add(args[0])
            elif predicate == "on_board" and len(args) == 2:
                camera, rover = args[0], args[1]
                self._rover_cameras.setdefault(rover, set()).add(camera)
            elif predicate == "supports" and len(args) == 2:
                camera, mode = args[0], args[1]
                self._camera_supports.setdefault(camera, set()).add(mode)

        # Build the map of modes to relevant (rover, camera) pairs
        for rover in self._imaging_equipped:
            if rover in self._rover_cameras:
                for camera in self._rover_cameras[rover]:
                    if camera in self._camera_supports:
                        for mode in self._camera_supports[camera]:
                            # Store (rover, camera) pair for this mode
                            self._relevant_image_pairs_by_mode.setdefault(mode, set()).add((rover, camera))

    def evaluate(self, state: State) -> float:
        """Domain-dependent heuristic for the Rover domain.

        Estimates the remaining effort by counting necessary steps for unachieved
        communication goals, relaxing navigation costs and resource constraints
        (like store availability or camera calibration state beyond initial).
        It focuses on the key actions: sampling/taking image, calibrating, and communicating.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values # Not used in this heuristic, but must be obtained
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        h = 0

        # Create sets for quick lookup of relevant predicates in the current state
        present_have_soil = {a for a in atoms if a.startswith("have_soil_analysis ")}
        present_have_rock = {a for a in atoms if a.startswith("have_rock_analysis ")}
        present_have_image = {a for a in atoms if a.startswith("have_image ")}
        present_calibrated = {a for a in atoms if a.startswith("calibrated ")}

        for goal_str in unachieved_goals:
            parts = goal_str.split()
            if not parts:
                continue # Should not happen for goal atoms

            predicate = parts[0]
            args = parts[1:]

            if predicate == "communicated_soil_data" and len(args) == 1:
                waypoint = args[0]
                # Check if have_soil_analysis exists for this waypoint for any rover
                have_soil = False
                if self._rovers: # Avoid iteration if no rovers found in init (unlikely but safe)
                    for rover in self._rovers:
                        # have_soil_analysis atom is like "have_soil_analysis rover1 waypoint4"
                        if f"have_soil_analysis {rover} {waypoint}" in present_have_soil:
                            have_soil = True
                            break
                if have_soil:
                    h += 1 # Need to communicate the data (simplified cost: 1 action)
                else:
                    h += 2 # Need to sample + communicate (simplified cost: 1 sample + 1 communicate = 2 actions)

            elif predicate == "communicated_rock_data" and len(args) == 1:
                waypoint = args[0]
                # Check if have_rock_analysis exists for this waypoint for any rover
                have_rock = False
                if self._rovers:
                    for rover in self._rovers:
                        # have_rock_analysis atom is like "have_rock_analysis rover3 waypoint9"
                        if f"have_rock_analysis {rover} {waypoint}" in present_have_rock:
                            have_rock = True
                            break
                if have_rock:
                    h += 1 # Need to communicate the data (simplified cost: 1 action)
                else:
                    h += 2 # Need to sample + communicate (simplified cost: 1 sample + 1 communicate = 2 actions)

            elif predicate == "communicated_image_data" and len(args) == 2:
                objective, mode = args[0], args[1]
                # Check if have_image exists for this objective/mode for any rover
                have_image = False
                if self._rovers:
                    for rover in self._rovers:
                         # have_image atom is like "have_image rover1 objective1 high_res"
                         if f"have_image {rover} {objective} {mode}" in present_have_image:
                              have_image = True
                              break

                if have_image:
                    h += 1 # Need to communicate the image (simplified cost: 1 action)
                else:
                    # Need to take image first.
                    # Check if any relevant camera/rover for this mode is currently calibrated.
                    # A relevant (rover, camera) pair is one capable of taking an image in this mode.
                    is_calibrated_relevant = False
                    if mode in self._relevant_image_pairs_by_mode:
                         # _relevant_image_pairs_by_mode[mode] gives set of (rover, camera) pairs
                         for rover, camera in self._relevant_image_pairs_by_mode[mode]:
                              # Check if this specific camera on this specific rover is calibrated in the current state
                              if f"calibrated {camera} {rover}" in present_calibrated:
                                   is_calibrated_relevant = True
                                   break

                    if is_calibrated_relevant:
                         h += 2 # Need to Take Image + Communicate (simplified cost: 1 take_image + 1 communicate = 2 actions)
                    else:
                         h += 3 # Need to Calibrate + Take Image + Communicate (simplified cost: 1 calibrate + 1 take_image + 1 communicate = 3 actions)

            # Add more conditions here if other goal types exist,
            # although typical Rover goals are the communicated_* predicates.

        return float(h) # Return as float as required by Heuristic interface
