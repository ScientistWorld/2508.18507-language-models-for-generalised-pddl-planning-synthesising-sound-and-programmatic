### LLM time = 98.63500618934631

import random

from numplan.domain_specific_class import TaskHelper
from numplan.planning.state import State
from numplan.planning.task import Task
from numplan.policies.policy import Policy

Atoms = set[str]
Values = set[tuple[str, float]]


class P(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)

        # These are available from TaskHelper
        # self._init_atoms: Atoms
        # self._init_values: Values # Not used in this domain
        # self._goal_atoms: Atoms

        # Pre-compute static info from init state for efficiency/clarity
        self._lander_waypoint = None
        for atom in self._init_atoms:
            if atom.startswith("at_lander "):
                _, lander, wp = atom.split()
                self._lander_waypoint = wp # Assume one lander

        self._lander_visible_waypoints = set()
        if self._lander_waypoint:
            for atom in self._init_atoms:
                if atom.startswith("visible "):
                    _, w1, w2 = atom.split()
                    if w2 == self._lander_waypoint:
                        self._lander_visible_waypoints.add(w1)
                    elif w1 == self._lander_waypoint: # visible is symmetric
                         self._lander_visible_waypoints.add(w2)


        self._objective_visible_from_map = {} # objective -> set(waypoints)
        for atom in self._init_atoms:
             if atom.startswith("visible_from "):
                  _, obj, wp = atom.split()
                  if obj not in self._objective_visible_from_map:
                       self._objective_visible_from_map[obj] = set()
                  self._objective_visible_from_map[obj].add(wp)

        self._calibration_targets_map = {} # camera -> target_objective
        for atom in self._init_atoms:
             if atom.startswith("calibration_target "):
                  _, camera, target_obj = atom.split()
                  self._calibration_targets_map[camera] = target_obj

        self._cameras_on_board_map = {} # camera -> rover
        self._camera_supports_map = {} # camera -> set(modes)
        for atom in self._init_atoms:
             if atom.startswith("on_board "):
                  _, camera, rover = atom.split()
                  self._cameras_on_board_map[camera] = rover
             elif atom.startswith("supports "):
                  _, camera, mode = atom.split()
                  if camera not in self._camera_supports_map:
                       self._camera_supports_map[camera] = set()
                  self._camera_supports_map[camera].add(mode)

    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Rover domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: a selected action represented by a string.
        """
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values - not used
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms

        # Map rover locations
        rover_locations = {}
        for atom in atoms:
            if atom.startswith("at "):
                _, r, w = atom.split()
                rover_locations[r] = w

        # Get all rovers currently in the state
        all_rovers = {r for r in rover_locations}

        # 1. Check for immediate goal communication actions
        for action in actions:
            parts = action.split()
            if parts[0] == "communicate_soil_data":
                # action: communicate_soil_data ?r ?l ?p ?x ?y
                waypoint_p = parts[3]
                goal_atom = f"communicated_soil_data {waypoint_p}"
                if goal_atom in unachieved_goals:
                    return action
            elif parts[0] == "communicate_rock_data":
                # action: communicate_rock_data ?r ?l ?p ?x ?y
                waypoint_p = parts[3]
                goal_atom = f"communicated_rock_data {waypoint_p}"
                if goal_atom in unachieved_goals:
                    return action
            elif parts[0] == "communicate_image_data":
                # action: communicate_image_data ?r ?l ?o ?m ?x ?y
                objective_o = parts[3]
                mode_m = parts[4]
                goal_atom = f"communicated_image_data {objective_o} {mode_m}"
                if goal_atom in unachieved_goals:
                    return action

        # 2. Check for immediate goal collection actions
        for action in actions:
            parts = action.split()
            if parts[0] == "sample_soil":
                # action: sample_soil ?x ?s ?p
                rover_x = parts[1]
                waypoint_p = parts[3]
                # Check if soil data from ?p is needed for a goal and not yet collected by this rover
                needed_for_goal = f"communicated_soil_data {waypoint_p}" in unachieved_goals
                already_have = f"have_soil_analysis {rover_x} {waypoint_p}" in atoms
                if needed_for_goal and not already_have:
                    return action
            elif parts[0] == "sample_rock":
                # action: sample_rock ?x ?s ?p
                rover_x = parts[1]
                waypoint_p = parts[3]
                # Check if rock data from ?p is needed for a goal and not yet collected by this rover
                needed_for_goal = f"communicated_rock_data {waypoint_p}" in unachieved_goals
                already_have = f"have_rock_analysis {rover_x} {waypoint_p}" in atoms
                if needed_for_goal and not already_have:
                    return action
            elif parts[0] == "take_image":
                # action: take_image ?r ?p ?o ?i ?m
                rover_r = parts[1]
                # waypoint_p = parts[2] # Not strictly needed here, precond ensures @p
                objective_o = parts[3]
                camera_i = parts[4]
                mode_m = parts[5]
                # Check if this image is needed for a goal and not yet collected
                needed_for_goal = f"communicated_image_data {objective_o} {mode_m}" in unachieved_goals
                # Check if *any* rover already has this image
                already_have_by_any = False
                for rover in all_rovers:
                     if f"have_image {rover} {objective_o} {mode_m}" in atoms:
                          already_have_by_any = True
                          break

                if needed_for_goal and not already_have_by_any:
                    return action

        # 3. Check for immediate calibration actions needed for goals
        for action in actions:
            parts = action.split()
            if parts[0] == "calibrate":
                # action: calibrate ?r ?i ?t ?w
                rover_r = parts[1]
                camera_i = parts[2]
                target_t = parts[3]
                # waypoint_w = parts[4] # Not strictly needed here, precond ensures @w

                # This action calibrates camera_i on rover_r.
                # Is camera_i on rover_r currently uncalibrated?
                is_calibrated = f"calibrated {camera_i} {rover_r}" in atoms
                if not is_calibrated:
                    # Is this camera needed for any unachieved image goal?
                    # This means there is a goal communicated_image_data ?o ?m
                    # such that this camera_i supports mode ?m, and the image ?o ?m
                    # has not been taken by *any* rover yet.
                    is_needed_for_goal_image = False
                    for goal_atom in unachieved_goals:
                         if goal_atom.startswith("communicated_image_data"):
                              _, obj, mode = goal_atom.split()
                              # Check if this camera supports the goal mode
                              if mode in self._camera_supports_map.get(camera_i, set()):
                                   # Check if the goal image has been taken by *any* rover
                                   image_taken_by_any_rover = False
                                   for any_rover in all_rovers:
                                        if f"have_image {any_rover} {obj} {mode}" in atoms:
                                             image_taken_by_any_rover = True
                                             break
                                   # If the image hasn't been taken and the camera supports the mode, it's needed.
                                   if not image_taken_by_any_rover:
                                        # The action is applicable, so calibration_target ?i ?t must be true.
                                        is_needed_for_goal_image = True
                                        break # Found a reason to calibrate this camera

                    if is_needed_for_goal_image:
                        # This action calibrates a camera needed for a goal image. Prioritize it.
                        return action

        # 4. Check for drop actions if sampling is needed and store is full
        for action in actions:
            parts = action.split()
            if parts[0] == "drop":
                # action: drop ?x ?y
                rover_x = parts[1]
                # store_y = parts[2] # Not strictly needed for logic, only rover_x

                rover_at_waypoint = rover_locations.get(rover_x)

                if rover_at_waypoint:
                    # Check if this rover is equipped for sampling (soil or rock)
                    is_equipped_soil = f"equipped_for_soil_analysis {rover_x}" in atoms
                    is_equipped_rock = f"equipped_for_rock_analysis {rover_x}" in atoms

                    # Check if there's an uncollected sample at the rover's current location
                    has_soil_sample_at_loc = f"at_soil_sample {rover_at_waypoint}" in atoms
                    has_rock_sample_at_loc = f"at_rock_sample {rover_at_waypoint}" in atoms

                    # If the rover can sample (equipped) and there is a sample at its location
                    if ((is_equipped_soil and has_soil_sample_at_loc) or
                        (is_equipped_rock and has_rock_sample_at_loc)):
                        # This drop action enables sampling at the current location. Prioritize it.
                        # Drop action precond (full ?y) is already met if it's in 'actions'.
                        return action


        # 5. Check for navigation actions towards target waypoints
        target_waypoints = set()

        # Targets for Communication
        has_uncommunicated_goal_data = False
        for rover in all_rovers:
            # Check soil goals
            for goal_atom in unachieved_goals:
                if goal_atom.startswith("communicated_soil_data"):
                    _, soil_wp = goal_atom.split()
                    if f"have_soil_analysis {rover} {soil_wp}" in atoms:
                        has_uncommunicated_goal_data = True
                        break
            if has_uncommunicated_goal_data: break
            # Check rock goals
            for goal_atom in unachieved_goals:
                 if goal_atom.startswith("communicated_rock_data"):
                      _, rock_wp = goal_atom.split()
                      if f"have_rock_analysis {rover} {rock_wp}" in atoms:
                          has_uncommunicated_goal_data = True
                          break
            if has_uncommunicated_goal_data: break
            # Check image goals
            for goal_atom in unachieved_goals:
                 if goal_atom.startswith("communicated_image_data"):
                      _, obj, mode = goal_atom.split()
                      if f"have_image {rover} {obj} {mode}" in atoms:
                          has_uncommunicated_goal_data = True
                          break
            if has_uncommunicated_goal_data: break

        if has_uncommunicated_goal_data:
             target_waypoints.update(self._lander_visible_waypoints)

        # Targets for Sampling
        for goal_atom in unachieved_goals:
            if goal_atom.startswith("communicated_soil_data"):
                _, soil_wp = goal_atom.split()
                # Check if there is an uncollected sample at this waypoint in the current state
                if f"at_soil_sample {soil_wp}" in atoms:
                    # Check if any rover is equipped for soil and doesn't have the data yet
                    for rover in all_rovers:
                         if f"equipped_for_soil_analysis {rover}" in atoms and f"have_soil_analysis {rover} {soil_wp}" not in atoms:
                              target_waypoints.add(soil_wp)
                              break # This waypoint is a target if *any* rover needs to go there

            elif goal_atom.startswith("communicated_rock_data"):
                _, rock_wp = goal_atom.split()
                # Check if there is an uncollected sample at this waypoint in the current state
                if f"at_rock_sample {rock_wp}" in atoms:
                    # Check if any rover is equipped for rock and doesn't have the data yet
                    for rover in all_rovers:
                         if f"equipped_for_rock_analysis {rover}" in atoms and f"have_rock_analysis {rover} {rock_wp}" not in atoms:
                              target_waypoints.add(rock_wp)
                              break # This waypoint is a target if *any* rover needs to go there

        # Targets for Imaging and Calibration
        needed_images = set() # set of (objective, mode)
        for goal_atom in unachieved_goals:
            if goal_atom.startswith("communicated_image_data"):
                _, obj, mode = goal_atom.split()
                # Check if the image has not been taken by *any* rover
                image_taken_by_any = False
                for rover in all_rovers:
                    if f"have_image {rover} {obj} {mode}" in atoms:
                        image_taken_by_any = True
                        break
                if not image_taken_by_any:
                    needed_images.add((obj, mode))

        if needed_images:
            for obj, mode in needed_images:
                # Any waypoint visible from this objective is a potential target for imaging
                if obj in self._objective_visible_from_map:
                    target_waypoints.update(self._objective_visible_from_map[obj])

                # Check if calibration is needed for this image goal by a relevant camera/rover
                calibration_needed = False
                camera_for_this_mode = None

                # Find a camera/rover combo that *could* take this image (equipped, has camera supporting mode)
                rovers_with_imaging = {atom.split()[1] for atom in atoms if atom.startswith("equipped_for_imaging ")}
                for camera, rover in self._cameras_on_board_map.items():
                     if rover in rovers_with_imaging and mode in self._camera_supports_map.get(camera, set()):
                           # Found a potential camera/rover. Check if it's calibrated.
                           if f"calibrated {camera} {rover}" not in atoms:
                                calibration_needed = True
                                camera_for_this_mode = camera # Store one such camera that needs calibration
                                # We found one, that's enough to make the calibration waypoint a target
                                break

            # If calibration is needed for a goal image, add calibration waypoints as targets
            if calibration_needed and camera_for_this_mode is not None:
                 # Find calibration target for this camera
                 cal_target_obj = self._calibration_targets_map.get(camera_for_this_mode)
                 if cal_target_obj:
                     # Find waypoints visible from the calibration target
                     if cal_target_obj in self._objective_visible_from_map:
                          target_waypoints.update(self._objective_visible_from_map[cal_target_obj])


        # Now filter navigate actions based on target_waypoints
        # Prioritize navigating a rover *to* a target waypoint it is not currently at.
        for action in actions:
            parts = action.split()
            if parts[0] == "navigate":
                # action: navigate ?x ?y ?z
                rover_x = parts[1]
                from_wp = parts[2]
                to_wp = parts[3]

                # Ensure the action is for a rover that is actually at 'from_wp' (precondition met)
                # and is moving *to* a target waypoint, and is not already at that target.
                if rover_locations.get(rover_x) == from_wp: # Check rover is at start waypoint
                    if to_wp in target_waypoints and from_wp != to_wp: # Check destination is a target and not current location
                         return action


        # 6. Fallback Navigation: If no direct move to a target was prioritized, take any navigate action.
        # This helps explore or get out of a potentially stuck state if targeted moves aren't applicable.
        for action in actions:
             if action.startswith("navigate "):
                  return action # Return the first applicable navigate action found

        # 7. Final Fallback: Return the first applicable action if none of the above matched.
        # This should ideally not be reached if the problem is solvable and the state is not goal,
        # as navigate or drop actions should almost always be available if others aren't.
        if actions:
            return actions[0]

        # If actions is empty, the problem is likely unsolvable from this state,
        # or it is the goal state (which the planner detects before calling select).
        # Returning the first action here as a safety measure, assuming actions is not empty.
        # If actions is truly empty and not goal, it indicates an issue elsewhere.
        # The problem statement implies a valid action will be chosen.
        # If we reach here, and actions was empty, it will implicitly return None or raise error
        # depending on how the calling framework handles it.


