### LLM time = 78.0074667930603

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

        self._init_atoms: Atoms
        self._init_values: Values # Not used in this domain

        # Pre-process some static info from init state for quicker access
        self._lander_location = None
        self._calibration_targets = {} # camera -> objective

        for atom in self._init_atoms:
            parts = atom.split()
            if parts[0] == "at_lander":
                # Assuming only one lander
                self._lander_location = parts[2]
            elif parts[0] == "calibration_target":
                self._calibration_targets[parts[1]] = parts[2]

        # Also store static supports predicate for quick lookup
        self._camera_supports = {} # camera -> set of modes
        for atom in self._init_atoms:
             parts = atom.split()
             if parts[0] == "supports":
                 camera, mode = parts[1], parts[2]
                 if camera not in self._camera_supports:
                      self._camera_supports[camera] = set()
                 self._camera_supports[camera].add(mode)


    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Rover domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            tuple[str, tuple[str]]: a selected action represented by a tuple of the action name
                and a tuple of the action arguments.
        """
        atoms = self.get_atoms(state.atoms)  # Atoms
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms

        # Helper to check if a predicate is an unachieved goal
        def is_unachieved(pred_str):
            return pred_str in unachieved_goals

        # Helper to check if rover has data
        def has_soil_analysis(rover, waypoint, current_atoms):
            return f"have_soil_analysis {rover} {waypoint}" in current_atoms

        def has_rock_analysis(rover, waypoint, current_atoms):
            return f"have_rock_analysis {rover} {waypoint}" in current_atoms

        def has_image(rover, objective, mode, current_atoms):
            return f"have_image {rover} {objective} {mode}" in current_atoms

        # Helper to check if rover is equipped
        def is_equipped_for_soil(rover, current_atoms):
            return f"equipped_for_soil_analysis {rover}" in current_atoms

        def is_equipped_for_rock(rover, current_atoms):
            return f"equipped_for_rock_analysis {rover}" in current_atoms

        def is_equipped_for_imaging(rover, current_atoms):
            return f"equipped_for_imaging {rover}" in current_atoms

        # Helper for store status
        def is_store_full(store, current_atoms):
            return f"full {store}" in current_atoms

        # Helper for camera status
        def is_camera_calibrated(camera, rover, current_atoms):
             return f"calibrated {camera} {rover}" in current_atoms

        def is_camera_onboard(camera, rover, current_atoms):
             return f"on_board {camera} {rover}" in current_atoms

        def supports_mode(camera, mode):
             # Use pre-processed static info
             return mode in self._camera_supports.get(camera, set())

        def is_visible_from(objective, waypoint, current_atoms):
             return f"visible_from {objective} {waypoint}" in current_atoms

        def is_visible(wp1, wp2, current_atoms):
             return f"visible {wp1} {wp2}" in current_atoms


        # Get lander location (should be static)
        lander_loc = self._lander_location


        # --- Prioritized Action Selection ---

        # Category 1: Communicate actions achieving goals
        # Prioritize communication actions that directly achieve an unachieved goal.
        for action in actions:
            parts = action.split()
            if parts[0] == "communicate_soil_data":
                # communicate_soil_data ?r ?l ?p ?x ?y
                waypoint = parts[3] # ?p is the waypoint with soil data
                if is_unachieved(f"communicated_soil_data {waypoint}"):
                    return action # Found a high-priority communication

            elif parts[0] == "communicate_rock_data":
                 # communicate_rock_data ?r ?l ?p ?x ?y
                waypoint = parts[3] # ?p is the waypoint with rock data
                if is_unachieved(f"communicated_rock_data {waypoint}"):
                    return action # Found a high-priority communication

            elif parts[0] == "communicate_image_data":
                # communicate_image_data ?r ?l ?o ?m ?x ?y
                objective, mode = parts[3], parts[4] # ?o ?m
                if is_unachieved(f"communicated_image_data {objective} {mode}"):
                    return action # Found a high-priority communication


        # Category 2: Sample/Image actions creating needed data
        # Prioritize actions that produce data required for an unachieved communication goal.
        for action in actions:
            parts = action.split()
            if parts[0] == "sample_soil":
                # sample_soil ?x ?s ?p
                waypoint = parts[3] # ?p is the waypoint to sample
                # Check if sampling at this waypoint helps an unachieved goal
                if is_unachieved(f"communicated_soil_data {waypoint}"):
                     # This action samples the soil needed for a goal
                    return action

            elif parts[0] == "sample_rock":
                 # sample_rock ?x ?s ?p
                waypoint = parts[3] # ?p is the waypoint to sample
                 # Check if sampling at this waypoint helps anachieved goal
                if is_unachieved(f"communicated_rock_data {waypoint}"):
                    return action

            elif parts[0] == "take_image":
                # take_image ?r ?p ?o ?i ?m
                objective, mode = parts[3], parts[5] # ?o ?m
                 # Check if taking this image helps an unachieved goal
                if is_unachieved(f"communicated_image_data {objective} {mode}"):
                     # This action takes the image needed for a goal
                    return action


        # Category 3: Calibrate actions enabling needed images
        # Prioritize calibration actions that enable a take_image action needed for an unachieved goal.
        for action in actions:
             parts = action.split()
             if parts[0] == "calibrate":
                 # calibrate ?r ?i ?t ?w
                 rover, camera, target, waypoint = parts[1:]
                 # Check if calibrating *this* camera is a prerequisite for any unachieved image goal
                 # where this rover could potentially take the image using this camera.
                 if not is_equipped_for_imaging(rover, atoms): continue

                 is_needed = False
                 if is_camera_onboard(camera, rover, atoms):
                     # Check against all unachieved image goals
                     for goal_atom in unachieved_goals:
                         parts_g = goal_atom.split()
                         if parts_g[0] == "communicated_image_data":
                             goal_o, goal_m = parts_g[1], parts_g[2]
                             if supports_mode(camera, goal_m): # supports is static
                                 # Found an unachieved image goal this camera+mode *could* achieve.
                                 # Calibrating this camera is relevant.
                                 is_needed = True
                                 break # No need to check other goals for this calibrate action
                     if is_needed:
                         return action # Found a high-priority calibration


        # Category 4: Drop actions enabling needed samples
        # Prioritize drop actions if the rover has a full store and could potentially collect a sample.
        for action in actions:
             parts = action.split()
             if parts[0] == "drop":
                 # drop ?x ?y
                 rover, store = parts[1:]
                 # Check if dropping store on this rover is useful for sampling
                 # Is the rover equipped for soil or rock analysis?
                 if is_equipped_for_soil(rover, atoms) or is_equipped_for_rock(rover, atoms):
                     # Are there any soil/rock samples left *at any waypoint* in the current state?
                     found_sample = False
                     for atom in atoms:
                         if atom.startswith("at_soil_sample ") or atom.startswith("at_rock_sample "):
                             found_sample = True
                             break
                     # If the rover *could* potentially collect a sample (equipped) and samples exist,
                     # dropping the full store is a prerequisite.
                     if found_sample:
                        return action # Found a medium-priority drop


        # Category 5: Navigate actions towards goal-relevant locations
        # Prioritize navigation actions that move the rover towards locations needed for
        # sampling, imaging, calibration, or communication.

        # Subcategory 5a: Navigate towards uncollected sample location for a goal
        for action in actions:
             parts = action.split()
             if parts[0] == "navigate":
                 # navigate ?x ?y ?z
                 rover, from_wp, to_wp = parts[1:]
                 # Is 'to_wp' an uncollected sample location needed for a goal?
                 # Check if "at_soil_sample to_wp" or "at_rock_sample to_wp" is in *current* state atoms,
                 # AND if "communicated_soil_data to_wp" or "communicated_rock_data to_wp" is unachieved.
                 is_soil_sample_needed = is_unachieved(f"communicated_soil_data {to_wp}") and f"at_soil_sample {to_wp}" in atoms
                 is_rock_sample_needed = is_unachieved(f"communicated_rock_data {to_wp}") and f"at_rock_sample {to_wp}" in atoms

                 if is_soil_sample_needed or is_rock_sample_needed:
                     return action # Found a high-sub-priority navigation (sample location)

        # Subcategory 5b: Navigate towards imaging viewpoint for a needed image
        for action in actions:
             parts = action.split()
             if parts[0] == "navigate":
                 # navigate ?x ?y ?z
                 rover, from_wp, to_wp = parts[1:]
                 # Is 'to_wp' a viewpoint for an objective O needed for an unachieved image goal (O, M),
                 # AND can this rover potentially take that image?
                 if not is_equipped_for_imaging(rover, atoms): continue

                 is_needed_viewpoint = False
                 for goal_atom in unachieved_goals:
                     parts_g = goal_atom.split()
                     if parts_g[0] == "communicated_image_data":
                         goal_o, goal_m = parts_g[1], parts_g[2]
                         # Does this rover have a camera I onboard that supports goal_m?
                         for atom in atoms:
                             p_cam = atom.split()
                             if p_cam[0] == "on_board" and p_cam[2] == rover:
                                 camera = p_cam[1]
                                 if supports_mode(camera, goal_m): # supports is static
                                     # Found a camera+mode on this rover for this goal.
                                     # Check if 'to_wp' is a viewpoint for the goal objective O.
                                     if is_visible_from(goal_o, to_wp, atoms):
                                         is_needed_viewpoint = True
                                         break # Found a reason to go to this waypoint
                         if is_needed_viewpoint: break # Found a reason for this goal

                 if is_needed_viewpoint:
                     return action # Found a medium-sub-priority navigation (imaging viewpoint)

        # Subcategory 5c: Navigate towards calibration viewpoint for a needed image
        for action in actions:
             parts = action.split()
             if parts[0] == "navigate":
                 # navigate ?x ?y ?z
                 rover, from_wp, to_wp = parts[1:]
                 # Is 'to_wp' a viewpoint for a calibration target T of a camera I on this rover,
                 # where camera I might be needed for an unachieved image goal?
                 if not is_equipped_for_imaging(rover, atoms): continue

                 is_needed_calibration_viewpoint = False
                 # Find cameras on this rover that might be needed for unachieved image goals
                 cameras_on_rover = {p[1] for p in atoms if p[0] == "on_board" and p[2] == rover}

                 for camera in cameras_on_rover:
                     # Check if this camera's calibration target viewpoint is needed
                     calib_target = self._calibration_targets.get(camera)
                     if calib_target and is_visible_from(calib_target, to_wp, atoms):
                         # 'to_wp' is a viewpoint for this camera's calibration target.
                         # Is this camera potentially needed for an unachieved image goal?
                         # Check if there's any unachieved goal communicated_image_data O M
                         # where this camera supports mode M.
                         for goal_atom in unachieved_goals:
                              parts_g = goal_atom.split()
                              if parts_g[0] == "communicated_image_data":
                                  goal_o, goal_m = parts_g[1], parts_g[2]
                                  if supports_mode(camera, goal_m): # supports is static
                                      # Yes, this camera + mode are relevant to an unachieved goal.
                                      # Navigating to its calibration target viewpoint is useful.
                                      is_needed_calibration_viewpoint = True
                                      break # Found reason for this waypoint
                              if is_needed_calibration_viewpoint: break # Found reason for this camera

                 if is_needed_calibration_viewpoint:
                     return action # Found a medium-sub-priority navigation (calibration viewpoint)


        # Subcategory 5d: Navigate towards communication viewpoint
        # This is useful if the rover *already* has data needed for an unachieved goal
        # but is not currently at a communication waypoint.
        for action in actions:
             parts = action.split()
             if parts[0] == "navigate":
                 # navigate ?x ?y ?z
                 rover, from_wp, to_wp = parts[1] , parts[2], parts[3]

                 # Check if this rover has data needed for any unachieved goal
                 data_needs_comm_on_this_rover = False
                 for goal_atom in unachieved_goals:
                     parts_g = goal_atom.split()
                     if parts_g[0] == "communicated_soil_data":
                         waypoint = parts_g[1]
                         if has_soil_analysis(rover, waypoint, atoms):
                             data_needs_comm_on_this_rover = True
                             break
                     elif parts_g[0] == "communicated_rock_data":
                          waypoint = parts_g[1]
                          if has_rock_analysis(rover, waypoint, atoms):
                              data_needs_comm_on_this_rover = True
                              break
                     elif parts_g[0] == "communicated_image_data":
                          objective, mode = parts_g[1], parts_g[2]
                          if has_image(rover, objective, mode, atoms):
                              data_needs_comm_on_this_rover = True
                              break

                 if data_needs_comm_on_this_rover:
                      # Check if 'to_wp' is visible from the lander location
                      # Need the actual lander location from state (though it's static)
                      current_lander_loc = self._lander_location # Assumed static
                      if current_lander_loc and is_visible(to_wp, current_lander_loc, atoms):
                          return action # Found a low-sub-priority navigation (communication viewpoint)


        # Category 6: Any other action (fallback)
        # Prioritize any navigation over other actions as a general exploration strategy.
        for action in actions:
            if action.split()[0] == "navigate":
                 return action # Prioritize any navigation as a fallback exploration

        # If no navigate action, return the first available action
        if actions:
            return actions[0]

        # This point should theoretically not be reached in a solvable problem
        # where actions are available but goal is not met.
        return None # Should not happen
