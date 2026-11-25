### LLM time = 94.83770394325256

import random

from numplan.domain_specific_class import TaskHelper
from numplan.planning.state import State
from numplan.planning.task import Task
from numplan.policies.policy import Policy

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value


class P(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)

        # Precompute useful information from the initial state and goal
        self._init_rover_at = {}
        self._init_lander_at = None
        self._init_soil_samples = set()
        self._init_rock_samples = set()
        self._init_objective_visibility = {} # objective -> set of waypoints
        self._init_calibration_targets = {} # camera -> target objective
        self._init_rover_store = {} # rover -> store
        self._init_rover_equipped_soil = set()
        self._init_rover_equipped_rock = set()
        self._init_rover_equipped_imaging = set()
        self._init_camera_on_board = {} # camera -> rover
        self._init_camera_supports = {} # camera -> set of modes

        for atom in self._init_atoms:
            parts = atom.split()
            if parts[0] == "at":
                # "at rover waypoint"
                self._init_rover_at[parts[1]] = parts[2]
            elif parts[0] == "at_lander":
                # "at_lander lander waypoint"
                self._init_lander_at = parts[2]
            elif parts[0] == "at_soil_sample":
                # "at_soil_sample waypoint"
                self._init_soil_samples.add(parts[1])
            elif parts[0] == "at_rock_sample":
                # "at_rock_sample waypoint"
                self._init_rock_samples.add(parts[1])
            elif parts[0] == "visible_from":
                # "visible_from objective waypoint"
                objective, waypoint = parts[1], parts[2]
                if objective not in self._init_objective_visibility:
                    self._init_objective_visibility[objective] = set()
                self._init_objective_visibility[objective].add(waypoint)
            elif parts[0] == "calibration_target":
                # "calibration_target camera objective"
                self._init_calibration_targets[parts[1]] = parts[2]
            elif parts[0] == "store_of":
                # "store_of store rover"
                self._init_rover_store[parts[2]] = parts[1]
            elif parts[0] == "equipped_for_soil_analysis":
                 self._init_rover_equipped_soil.add(parts[1])
            elif parts[0] == "equipped_for_rock_analysis":
                 self._init_rover_equipped_rock.add(parts[1])
            elif parts[0] == "equipped_for_imaging":
                # "equipped_for_imaging rover"
                self._init_rover_equipped_imaging.add(parts[1])
            elif parts[0] == "on_board":
                # "on_board camera rover"
                self._init_camera_on_board[parts[1]] = parts[2]
            elif parts[0] == "supports":
                 # "supports camera mode"
                 camera, mode = parts[1], parts[2]
                 if camera not in self._init_camera_supports:
                      self._init_camera_supports[camera] = set()
                 self._init_camera_supports[camera].add(mode)


        self._unachieved_soil_wps_in_goal = set()
        self._unachieved_rock_wps_in_goal = set()
        self._unachieved_img_goals = set() # set of (objective, mode)

        # Identify goals that require communication of specific data types
        for goal in self._goal_atoms:
             parts = goal.split()
             if parts[0] == "communicated_soil_data":
                 # "communicated_soil_data waypoint"
                 self._unachieved_soil_wps_in_goal.add(parts[1])
             elif parts[0] == "communicated_rock_data":
                 # "communicated_rock_data waypoint"
                 self._unachieved_rock_wps_in_goal.add(parts[1])
             elif parts[0] == "communicated_image_data":
                 # "communicated_image_data objective mode"
                 self._unachieved_img_goals.add((parts[1], parts[2]))

        # Determine relevant waypoints based on initial state and goals
        self._relevant_wps = set()
        # Sample locations needed for goals
        self._relevant_wps.update(self._init_soil_samples.intersection(self._unachieved_soil_wps_in_goal))
        self._relevant_wps.update(self._init_rock_samples.intersection(self._unachieved_rock_wps_in_goal))
        # Image locations needed for goals
        for obj, mode in self._unachieved_img_goals:
             self._relevant_wps.update(self._init_objective_visibility.get(obj, set()))
        # Calibration locations (simplified: include all waypoints visible from any calibration target in init state)
        for target_obj in self._init_calibration_targets.values():
             self._relevant_wps.update(self._init_objective_visibility.get(target_obj, set()))

        # Lander location for communication
        if self._init_lander_at:
             self._relevant_wps.add(self._init_lander_at)


    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Rover domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: the selected action string.
        """
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values # Not used in this domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms

        # Current rover locations
        rover_at = {}
        # Data held by rovers
        rover_have_soil = {} # rover -> set of waypoints
        rover_have_rock = {} # rover -> set of waypoints
        rover_have_image = {} # rover -> set of (objective, mode)
        # Store status
        store_full = set()
        # Camera status
        camera_calibrated = {} # camera -> rover -> bool (only care about True)

        for atom in atoms:
            parts = atom.split()
            if parts[0] == "at":
                rover_at[parts[1]] = parts[2]
            elif parts[0] == "have_soil_analysis":
                rover, wp = parts[1], parts[2]
                if rover not in rover_have_soil:
                    rover_have_soil[rover] = set()
                rover_have_soil[rover].add(wp)
            elif parts[0] == "have_rock_analysis":
                rover, wp = parts[1], parts[2]
                if rover not in rover_have_rock:
                    rover_have_rock[rover] = set()
                rover_have_rock[rover].add(wp)
            elif parts[0] == "have_image":
                rover, obj, mode = parts[1], parts[2], parts[3]
                if rover not in rover_have_image:
                    rover_have_image[rover] = set()
                rover_have_image[rover].add((obj, mode))
            elif parts[0] == "full":
                store_full.add(parts[1])
            elif parts[0] == "calibrated":
                camera, rover_name = parts[1], parts[2] # Use rover_name to avoid conflict with action param
                if camera not in camera_calibrated:
                     camera_calibrated[camera] = {}
                camera_calibrated[camera][rover_name] = True

        # 1. Prioritize Communication Actions (if they achieve an unachieved goal)
        for action in actions:
            parts = action.split()
            if parts[0] == "communicate_soil_data":
                # communicate_soil_data r l p x y
                soil_wp = parts[3]
                if f"communicated_soil_data {soil_wp}" in unachieved_goals:
                    # Action is applicable and goal is unachieved, take it.
                    # The preconditions (have_soil_analysis, at, at_lander, visible)
                    # are checked by the action applicability filter.
                    return action
            elif parts[0] == "communicate_rock_data":
                # communicate_rock_data r l p x y
                rock_wp = parts[3]
                if f"communicated_rock_data {rock_wp}" in unachieved_goals:
                     return action
            elif parts[0] == "communicate_image_data":
                # communicate_image_data r l o m x y
                obj, mode = parts[3], parts[4]
                if f"communicated_image_data {obj} {mode}" in unachieved_goals:
                     return action

        # 2. Prioritize Data Acquisition Actions (if they produce needed data for an unachieved goal)
        for action in actions:
            parts = action.split()
            if parts[0] == "sample_soil":
                # sample_soil r s p
                rover, store, wp = parts[1], parts[2], parts[3]
                # Check if sampling at this waypoint is needed for an unachieved goal
                # and the rover doesn't already have the sample data
                if wp in self._unachieved_soil_wps_in_goal and \
                   (rover not in rover_have_soil or wp not in rover_have_soil[rover]):
                     return action # Applicable action that samples a needed waypoint

            elif parts[0] == "sample_rock":
                # sample_rock r s p
                rover, store, wp = parts[1], parts[2], parts[3]
                if wp in self._unachieved_rock_wps_in_goal and \
                   (rover not in rover_have_rock or wp not in rover_have_rock[rover]):
                     return action # Applicable action that samples a needed waypoint

            elif parts[0] == "take_image":
                # take_image r p o i m
                rover, wp, obj, camera, mode = parts[1], parts[2], parts[3], parts[4], parts[5]
                # Check if taking this image (obj, mode) is needed for an unachieved goal
                # and the rover doesn't already have the image data
                if (obj, mode) in self._unachieved_img_goals and \
                   (rover not in rover_have_image or (obj, mode) not in rover_have_image[rover]):
                     return action # Applicable action that takes a needed image

        # 3. Prioritize Enabling Actions (if they enable a needed acquisition action)
        for action in actions:
             parts = action.split()
             if parts[0] == "drop":
                  # drop r y (y is store)
                  rover, store = parts[1], parts[2]
                  # Check if the store is full in the current state
                  store_is_full = store in store_full

                  if store_is_full:
                       # The store is full. Is this rover equipped for sampling?
                       is_equipped_soil = rover in self._init_rover_equipped_soil
                       is_equipped_rock = rover in self._init_rover_equipped_rock

                       # Is there any unachieved soil or rock goal?
                       if self._unachieved_soil_wps_in_goal or self._unachieved_rock_wps_in_goal:
                           # Check if the rover is equipped for *any* sample goal that exists
                           if (is_equipped_soil and self._unachieved_soil_wps_in_goal) or \
                              (is_equipped_rock and self._unachieved_rock_wps_in_goal):
                                 # Rover is equipped and there's a corresponding goal. Dropping is useful.
                                 return action

             elif parts[0] == "calibrate":
                  # calibrate r i t w
                  rover, camera, target, wp = parts[1], parts[2], parts[3], parts[4]

                  # Check if camera is already calibrated for this rover in the current state
                  is_calibrated = camera in camera_calibrated and rover in camera_calibrated[camera]

                  if not is_calibrated:
                       # The camera needs calibration. Is it needed for a goal?
                       camera_needed_for_goal = False
                       # Find which modes this camera supports from init state
                       supported_modes = self._init_camera_supports.get(camera, set())

                       for obj, mode in self._unachieved_img_goals:
                            if mode in supported_modes: # This camera can take this image mode
                                # Is the have_image predicate not yet in state for this rover and this image?
                                 if (rover not in rover_have_image) or ((obj, mode) not in rover_have_image[rover]):
                                    camera_needed_for_goal = True
                                    break # Found a reason to calibrate this camera

                       if camera_needed_for_goal:
                            # The camera needs calibration and is useful for a goal. Prioritize.
                             return action


        # 4. Prioritize Navigation Actions (if they move towards a relevant waypoint)
        for action in actions:
             parts = action.split()
             if parts[0] == "navigate":
                  # navigate r x y
                  moving_rover, navigate_from_wp, navigate_dest_wp = parts[1], parts[2], parts[3]

                  # Is the destination waypoint relevant?
                  if navigate_dest_wp in self._relevant_wps:
                       # Found a navigation action towards a relevant waypoint
                       # Simple heuristic: If the destination is in _relevant_wps, take it.
                       return action # Prioritize navigating to any relevant waypoint


        # 5. Fallback: If no prioritized action found, return the first applicable action
        # (or a random one, or None if actions is empty, although the prompt implies actions is not empty if select is called)
        if actions:
            return actions[0] # Return the first applicable action as a fallback
        else:
             # This case should ideally not happen in a solvable problem unless at goal
             return None # No applicable action? Should be handled by the planner loop.
