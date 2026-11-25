### LLM time = 103.60360455513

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

        # Pre-process initial state atoms for quick lookups
        self._visible_from = set() # (objective, waypoint)
        self._calibration_target = set() # (camera, objective)
        self._on_board = set() # (camera, rover)
        self._supports = set() # (camera, mode)
        self._at_soil_sample_init = set() # waypoint
        self._at_rock_sample_init = set() # waypoint

        for atom in self._init_atoms:
            parts = atom.split()
            if not parts:
                continue
            predicate = parts[0]
            args = parts[1:]

            if predicate == "visible_from" and len(args) == 2:
                self._visible_from.add(tuple(args)) # (objective, waypoint)
            elif predicate == "calibration_target" and len(args) == 2:
                self._calibration_target.add(tuple(args)) # (camera, objective)
            elif predicate == "on_board" and len(args) == 2:
                self._on_board.add(tuple(args)) # (camera, rover)
            elif predicate == "supports" and len(args) == 2:
                self._supports.add(tuple(args)) # (camera, mode)
            elif predicate == "at_soil_sample" and len(args) == 1:
                self._at_soil_sample_init.add(args[0]) # waypoint
            elif predicate == "at_rock_sample" and len(args) == 1:
                self._at_rock_sample_init.add(args[0]) # waypoint

    def evaluate(self, state: State) -> float:
        """A heuristic for the Rovers domain.

        Counts the number of unachieved communication goals, plus intermediate
        steps (sampling, taking images, calibrating), and unique locations
        needed for samples, images, and calibration targets that haven't been
        visited yet (inferred).

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values # Not used in this domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        h = 0

        # Keep track of unique requirements for locations
        needed_sample_waypoints = set()
        needed_image_objectives = set() # Objectives whose images are needed
        needed_calib_targets = set() # Calibration targets whose locations are needed

        # Look for required 'have_X' facts and sample locations in the current state for quick checks
        have_soil_analysis = set() # (rover, waypoint)
        have_rock_analysis = set() # (rover, waypoint)
        have_image = set() # (rover, objective, mode)
        current_at_soil_sample = set() # waypoint
        current_at_rock_sample = set() # waypoint

        for atom in atoms:
            parts = atom.split()
            if not parts:
                continue
            predicate = parts[0]
            args = parts[1:]

            if predicate == "have_soil_analysis" and len(args) == 2:
                have_soil_analysis.add(tuple(args)) # (rover, waypoint)
            elif predicate == "have_rock_analysis" and len(args) == 2:
                have_rock_analysis.add(tuple(args)) # (rover, waypoint)
            elif predicate == "have_image" and len(args) == 3:
                have_image.add(tuple(args)) # (rover, objective, mode)
            elif predicate == "at_soil_sample" and len(args) == 1:
                 current_at_soil_sample.add(args[0]) # waypoint
            elif predicate == "at_rock_sample" and len(args) == 1:
                 current_at_rock_sample.add(args[0]) # waypoint


        # Calculate heuristic based on unachieved communication goals
        for goal_atom in unachieved_goals:
            parts = goal_atom.split()
            if not parts:
                continue
            predicate = parts[0]
            args = parts[1:]

            if predicate == "communicated_soil_data" and len(args) == 1:
                waypoint = args[0]
                h += 1 # Cost for the final communication step

                # Check if the sample data has been acquired by any rover
                sample_acquired = any(wp == waypoint for _, wp in have_soil_analysis)

                if not sample_acquired:
                    h += 1 # Cost for the sampling step
                    # Check if the sample is still at the location (was there initially and not yet sampled)
                    if waypoint in self._at_soil_sample_init and waypoint in current_at_soil_sample:
                        needed_sample_waypoints.add(waypoint) # Need to visit this location

            elif predicate == "communicated_rock_data" and len(args) == 1:
                waypoint = args[0]
                h += 1 # Cost for the final communication step

                # Check if the sample data has been acquired by any rover
                sample_acquired = any(wp == waypoint for _, wp in have_rock_analysis)

                if not sample_acquired:
                    h += 1 # Cost for the sampling step
                     # Check if the sample is still at the location (was there initially and not yet sampled)
                    if waypoint in self._at_rock_sample_init and waypoint in current_at_rock_sample:
                        needed_sample_waypoints.add(waypoint) # Need to visit this location

            elif predicate == "communicated_image_data" and len(args) == 2:
                objective = args[0]
                mode = args[1]
                h += 1 # Cost for the final communication step

                # Check if the image has been acquired by any rover
                image_acquired = any(obj == objective and m == mode for _, obj, m in have_image)

                if not image_acquired:
                    h += 1 # Cost for the take_image step
                    h += 1 # Cost for the calibrate step (needed right before take_image)

                    # Need to visit a location visible from this objective
                    needed_image_objectives.add(objective) # Mark objective needs a location visit

                    # Need to visit a calibration location for a camera capable of taking this image
                    # Find *any* camera I that supports mode M.
                    # We don't need to check if it's on board or if the rover is equipped,
                    # as the problem guarantees reachability. Just find a camera+mode+target chain.
                    calib_target_for_mode_found = False
                    for cam, supported_mode in self._supports:
                        if supported_mode == mode:
                             # Find its calibration target T
                             calib_target = None
                             for cam_ct, obj_ct in self._calibration_target:
                                if cam_ct == cam:
                                     calib_target = obj_ct
                                     break # Found target for this camera

                             if calib_target:
                                 # Add the target to the set of needed calibration targets
                                 needed_calib_targets.add(calib_target)
                                 calib_target_for_mode_found = True
                                 # No need to find more targets for *this* image goal (o, m), one calibration location is enough.
                                 break # Stop searching for cameras for this image goal

        # Add costs for unique locations that need visiting
        # Cost for visiting unique sample waypoints
        h += len(needed_sample_waypoints)

        # Cost for visiting unique image waypoints (one per objective that needs imaging)
        # Find *a* waypoint for each objective in needed_image_objectives from initial facts
        unique_image_waypoints_needed = set()
        for obj in needed_image_objectives:
            # Find the first waypoint visible from this objective in initial facts
            for obj_vf, wp_vf in self._visible_from:
                if obj_vf == obj:
                    unique_image_waypoints_needed.add(wp_vf)
                    break # Just need one waypoint per objective

        h += len(unique_image_waypoints_needed)

        # Cost for visiting unique calibration waypoints (one per calibration target needed)
        # Find *a* waypoint visible from each calibration target in needed_calib_targets from initial facts
        unique_calib_waypoints_needed = set()
        for target in needed_calib_targets:
            # Find the first waypoint visible from this target in initial facts
            for obj_vf, wp_vf in self._visible_from:
                if obj_vf == target:
                    unique_calib_waypoints_needed.add(wp_vf)
                    break # Just need one waypoint per target

        h += len(unique_calib_waypoints_needed)

        return float(h)

