### LLM time = 73.67900657653809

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

        # Data structures can be pre-computed from initial state if needed,
        # but this policy relies on current state information per select call.
        # No specific init processing needed for this simple policy.
        pass

    def select(self, state: State, actions: list[str]) -> str:
        """A domain-dependent policy for the Rover domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: the selected action string.
        """
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values)  # Not used in Rover domain policy
        unachieved_goals = self.get_unachieved_goals(state)

        # Data structures for quick lookup based on current state
        rover_at = {}  # rover -> waypoint
        lander_at = {}  # lander -> waypoint
        rover_equipped = {}  # rover -> set of equipment types ("soil", "rock", "imaging")
        store_status = {}  # store -> "empty" or "full"
        store_owner = {}  # store -> rover
        soil_samples_at = set()  # waypoints with soil samples
        rock_samples_at = set()  # waypoints with rock samples
        have_soil_analysis = set()  # (rover, waypoint)
        have_rock_analysis = set()  # (rover, waypoint)
        have_image = set()  # (rover, objective, mode)
        camera_on_board = {}  # camera -> rover
        camera_supports = {}  # camera -> set of modes
        camera_cal_target = {}  # camera -> objective
        visible_wps = set()  # (wp1, wp2)
        visible_from_obj = {}  # objective -> set of waypoints
        # can_traverse_map is not strictly needed as `navigate` applicability is given

        for atom_str in atoms:
            parts = atom_str.split()
            pred = parts[0]
            args = parts[1:]

            if pred == "at":
                rover, wp = args
                rover_at[rover] = wp
            elif pred == "at_lander":
                lander, wp = args
                lander_at[lander] = wp
            elif pred == "equipped_for_soil_analysis":
                rover = args[0]
                rover_equipped.setdefault(rover, set()).add("soil")
            elif pred == "equipped_for_rock_analysis":
                rover = args[0]
                rover_equipped.setdefault(rover, set()).add("rock")
            elif pred == "equipped_for_imaging":
                rover = args[0]
                rover_equipped.setdefault(rover, set()).add("imaging")
            elif pred == "empty":
                store = args[0]
                store_status[store] = "empty"
            elif pred == "full":
                store = args[0]
                store_status[store] = "full"
            elif pred == "store_of":
                store, rover = args
                store_owner[store] = rover
            elif pred == "at_soil_sample":
                soil_samples_at.add(args[0])
            elif pred == "at_rock_sample":
                rock_samples_at.add(args[0])
            elif pred == "have_soil_analysis":
                rover, wp = args
                have_soil_analysis.add((rover, wp))
            elif pred == "have_rock_analysis":
                rover, wp = args
                have_rock_analysis.add((rover, wp))
            elif pred == "have_image":
                rover, obj, mode = args
                have_image.add((rover, obj, mode))
            # 'calibrated' predicate is a state, not needed for lookup dicts
            elif pred == "supports":
                camera, mode = args
                camera_supports.setdefault(camera, set()).add(mode)
            elif pred == "visible":
                wp1, wp2 = args
                visible_wps.add((wp1, wp2))
            elif pred == "visible_from":
                obj, wp = args
                visible_from_obj.setdefault(obj, set()).add(wp)
            elif pred == "calibration_target":
                camera, obj = args
                camera_cal_target[camera] = obj
            elif pred == "on_board":
                camera, rover = args
                camera_on_board[camera] = rover
            # 'can_traverse' predicate is a state, not needed for lookup dicts beyond rover_at location

        # Parse unachieved goals
        goal_comms_soil = set()  # waypoints
        goal_comms_rock = set()  # waypoints
        goal_comms_image = set()  # (objective, mode)

        for goal_str in unachieved_goals:
            parts = goal_str.split()
            pred = parts[0]
            args = parts[1:]
            if pred == "communicated_soil_data":
                goal_comms_soil.add(args[0])
            elif pred == "communicated_rock_data":
                goal_comms_rock.add(args[0])
            elif pred == "communicated_image_data":
                goal_comms_image.add((args[0], args[1]))  # objective, mode

        # --- Policy Logic ---

        # Assume one lander for simplicity, find its location
        lander_wp = next(iter(lander_at.values())) if lander_at else None

        # 1. Prioritize Communication (if goal achieved locally and comms possible)
        for action in actions:
            parts = action.split()
            name = parts[0]
            args = parts[1:]

            if name == "communicate_soil_data":
                r, l, p, x, y = args
                if p in goal_comms_soil:
                    return action  # Prioritize achieving the goal directly

            elif name == "communicate_rock_data":
                r, l, p, x, y = args
                if p in goal_comms_rock:
                    return action  # Prioritize achieving the goal directly

            elif name == "communicate_image_data":
                r, l, o, m, x, y = args
                if (o, m) in goal_comms_image:
                    return action  # Prioritize achieving the goal directly

        # 2. Prioritize Gathering Data/Images (if needed for goals and applicable)
        for action in actions:
            parts = action.split()
            name = parts[0]
            args = parts[1:]

            if name == "sample_soil":
                r, s, p = args
                # Is soil data from this waypoint a goal?
                if p in goal_comms_soil:
                    return action  # Prioritize getting data needed for goal

            elif name == "sample_rock":
                r, s, p = args
                # Is rock data from this waypoint a goal?
                if p in goal_comms_rock:
                    return action  # Prioritize getting data needed for goal

            elif name == "take_image":
                r, p, o, i, m = args
                # Is this specific image a goal?
                if (o, m) in goal_comms_image:
                    return action  # Prioritize getting image needed for goal

        # 3. Prioritize Enabling Image Gathering (Calibrate)
        for action in actions:
            parts = action.split()
            name = parts[0]
            args = parts[1:]

            if name == "calibrate":
                r, i, t, w = args
                # Does this calibration enable achieving any unachieved image goal?
                is_camera_relevant_for_goal = False
                if camera_on_board.get(i) == r:
                    # Check if camera i supports any mode for an unachieved image goal
                    for goal_o, goal_m in goal_comms_image:
                        if goal_m in camera_supports.get(i, set()):
                            is_camera_relevant_for_goal = True
                            break  # Found a mode supported by this camera that's part of a goal

                if is_camera_relevant_for_goal:
                    return action  # Prioritize calibration if relevant to a goal

        # 4. Prioritize Drop (if store full and sampling is needed for a goal)
        # Prioritize dropping if the rover owns the full store, is equipped for sampling,
        # and there are uncollected samples relevant to a goal.
        for action in actions:
            parts = action.split()
            name = parts[0]
            if name == "drop":
                r, s = parts[1:]
                rover = store_owner.get(s)
                if rover and store_status.get(s) == "full":
                     # Check if rover is equipped for sampling and there are samples needed for goals
                     needs_soil_sampling = ("soil" in rover_equipped.get(rover, set()) and any(wp in soil_samples_at and wp in goal_comms_soil for wp in goal_comms_soil))
                     needs_rock_sampling = ("rock" in rover_equipped.get(rover, set()) and any(wp in rock_samples_at and wp in goal_comms_rock for wp in goal_comms_rock))

                     if needs_soil_sampling or needs_rock_sampling:
                         return action # Prioritize dropping if it unblocks needed sampling


        # 5. Prioritize Navigation towards goals
        target_waypoints = set()

        # Check if any rover has data/images to send for unachieved goals
        any_rover_has_comms_data_for_goal = False
        all_rovers = set(rover_at.keys())
        for r in all_rovers:
            has_soil_to_send = any((r, wp) in have_soil_analysis and wp in goal_comms_soil for wp in soil_samples_at)
            has_rock_to_send = any((r, wp) in have_rock_analysis and wp in goal_comms_rock for wp in rock_samples_at)
            has_image_to_send = any((r, o, m) in have_image and (o, m) in goal_comms_image for o, m in goal_comms_image)

            if has_soil_to_send or has_rock_to_send or has_image_to_send:
                any_rover_has_comms_data_for_goal = True
                break

        # Add waypoints visible from lander if needed for communication by any rover
        if any_rover_has_comms_data_for_goal and lander_wp:
            for wp1, wp2 in visible_wps:
                if wp2 == lander_wp:
                    target_waypoints.add(wp1)

        # Add waypoints with needed soil/rock samples that are uncollected
        for wp in goal_comms_soil:
            if wp in soil_samples_at: # Check if sample still exists
                target_waypoints.add(wp)
        for wp in goal_comms_rock:
            if wp in rock_samples_at: # Check if sample still exists
                target_waypoints.add(wp)

        # Add waypoints visible from needed objectives for imaging
        for obj, mode in goal_comms_image:
            if obj in visible_from_obj:
                target_waypoints.update(visible_from_obj[obj])

        # Add waypoints visible from calibration targets for cameras relevant to goals
        for camera, cal_obj in camera_cal_target.items():
            is_camera_relevant_for_goal = False
            if camera_on_board.get(camera):  # Camera is on some rover
                # Check if camera i supports any mode for an unachieved image goal
                for goal_o, goal_m in goal_comms_image:
                    if goal_m in camera_supports.get(camera, set()):
                        is_camera_relevant_for_goal = True
                        break  # Found a mode supported by this camera that's part of a goal

            if is_camera_relevant_for_goal:
                if cal_obj in visible_from_obj:
                    target_waypoints.update(visible_from_obj[cal_obj])

        # Prioritize navigating to any target waypoint
        for action in actions:
            parts = action.split()
            name = parts[0]
            args = parts[1:]
            if name == "navigate":
                r, y, z = args  # rover, from_wp, to_wp
                # Is the destination a target waypoint?
                if z in target_waypoints:
                    return action  # Prioritize navigating towards a target

        # If no specific target navigation is applicable, take any navigate action
        # This prevents the policy from getting stuck if direct moves to targets aren't possible.
        for action in actions:
            if action.split()[0] == "navigate":
                return action  # Take any navigation if no better option

        # 6. Fallback: Return the first applicable action
        # This should ideally not be reached in a non-goal state with applicable actions,
        # unless the state is unrecoverable towards the goals.
        if actions:
            return actions[0]

        # Should not happen in a non-goal state with applicable actions based on problem setup
        # If no actions are applicable and the state is not the goal, something is wrong.
        return None # Or raise an error, depending on expected behavior.
