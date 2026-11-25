### LLM time = 124.29367661476135

##############################################################################
# Do NOT import anything else besides the following
##############################################################################
import random

from numplan.domain_specific_class import TaskHelper
from numplan.planning.state import State
from numplan.planning.task import Task
from numplan.policies.policy import Policy

Atoms = set[str]
Values = set[tuple[str, float]]
##############################################################################


class P(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)
        # No domain-specific initialization needed for this policy.
        pass

    def select(self, state: State, actions: list[str]) -> str:
        """A domain-dependent policy for the Rover domain.

        Prioritizes actions that directly achieve goals (communication),
        then actions that generate needed data (sampling, imaging),
        then actions that enable data generation (calibration, dropping samples),
        and finally navigation to locations relevant to achieving goals.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: a selected action string.
        """
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values - not used in Rover domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms

        # --- Parse state atoms ---
        rover_at = {} # rover -> waypoint
        lander_at = {} # lander -> waypoint
        equipped_soil = set() # rover
        equipped_rock = set() # rover
        equipped_imaging = set() # rover
        store_status = {} # store -> status ('empty', 'full')
        store_owner = {} # store -> rover
        soil_samples = set() # waypoint
        rock_samples = set() # waypoint
        has_soil_data = set() # (rover, waypoint)
        has_rock_data = set() # (rover, waypoint)
        has_image_data = set() # (rover, objective, mode)
        camera_calibrated = set() # (camera, rover)
        camera_supports = {} # camera -> set(mode)
        camera_onboard = {} # camera -> rover
        camera_calibration_target = {} # camera -> objective
        visible_waypoints = set() # (waypoint, waypoint)
        can_traverse = set() # (rover, waypoint1, waypoint2)
        objective_view_locations = {} # objective -> set(waypoint)

        for atom in atoms:
            parts = atom.split()
            pred = parts[0]
            args = parts[1:]
            if pred == 'at': rover_at[args[0]] = args[1]
            elif pred == 'at_lander':
                 # Assuming only one lander for simplicity based on examples
                 lander_at[args[0]] = args[1]
            elif pred == 'equipped_for_soil_analysis': equipped_soil.add(args[0])
            elif pred == 'equipped_for_rock_analysis': equipped_rock.add(args[0])
            elif pred == 'equipped_for_imaging': equipped_imaging.add(args[0])
            elif pred == 'empty': store_status[args[0]] = 'empty'
            elif pred == 'full': store_status[args[0]] = 'full'
            elif pred == 'store_of': store_owner[args[0]] = args[1]
            elif pred == 'at_soil_sample': soil_samples.add(args[0])
            elif pred == 'at_rock_sample': rock_samples.add(args[0])
            elif pred == 'have_soil_analysis': has_soil_data.add(tuple(args))
            elif pred == 'have_rock_analysis': has_rock_data.add(tuple(args))
            elif pred == 'have_image': has_image_data.add(tuple(args))
            elif pred == 'calibrated': camera_calibrated.add(tuple(args))
            elif pred == 'supports':
                camera, mode = args
                if camera not in camera_supports: camera_supports[camera] = set()
                camera_supports[camera].add(mode)
            elif pred == 'on_board': camera_onboard[args[0]] = args[1]
            elif pred == 'calibration_target': camera_calibration_target[args[0]] = args[1]
            elif pred == 'visible': visible_waypoints.add(tuple(args))
            elif pred == 'can_traverse': can_traverse.add(tuple(args))
            elif pred == 'visible_from':
                objective, waypoint = args
                if objective not in objective_view_locations: objective_view_locations[objective] = set()
                objective_view_locations[objective].add(waypoint)

        # Parse unachieved goals
        needed_soil_waypoints = set() # waypoint
        needed_rock_waypoints = set() # waypoint
        needed_images = set() # (objective, mode)
        for goal in unachieved_goals:
            parts = goal.split()
            pred = parts[0]
            args = parts[1:]
            if pred == 'communicated_soil_data': needed_soil_waypoints.add(args[0])
            elif pred == 'communicated_rock_data': needed_rock_waypoints.add(args[0])
            elif pred == 'communicated_image_data': needed_images.add(tuple(args))

        # Assuming there is at least one lander
        lander_location = list(lander_at.values())[0] if lander_at else None

        # --- Categorize applicable actions based on priority ---

        communicate_candidates = []
        sample_candidates = []
        take_image_candidates = []
        enabling_candidates = [] # Includes calibrate and drop
        navigate_candidates_useful = []
        navigate_candidates_any = [] # Fallback navigation

        for action in actions:
            parts = action.split()
            action_name = parts[0]

            if action_name == 'communicate_soil_data':
                # ?r ?l ?p ?x ?y
                r, l, p, x, y = parts[1:]
                if p in needed_soil_waypoints and (r, p) in has_soil_data:
                    communicate_candidates.append(action)
            elif action_name == 'communicate_rock_data':
                # ?r ?l ?p ?x ?y
                r, l, p, x, y = parts[1:]
                if p in needed_rock_waypoints and (r, p) in has_rock_data:
                    communicate_candidates.append(action)
            elif action_name == 'communicate_image_data':
                # ?r ?l ?o ?m ?x ?y
                r, l, o, m, x, y = parts[1:]
                if (o, m) in needed_images and (r, o, m) in has_image_data:
                    communicate_candidates.append(action)
            elif action_name == 'sample_soil':
                # ?x ?s ?p (rover, store, waypoint)
                r, s, p = parts[1:]
                # Action applicable implies conditions met (at, has sample, equipped, store_of, empty)
                # Prioritize sampling only if the resulting data is needed for a goal
                if p in needed_soil_waypoints:
                     sample_candidates.append(action)
            elif action_name == 'sample_rock':
                # ?x ?s ?p (rover, store, waypoint)
                r, s, p = parts[1:]
                # Action applicable implies conditions met
                # Prioritize sampling only if the resulting data is needed for a goal
                if p in needed_rock_waypoints:
                     sample_candidates.append(action)
            elif action_name == 'take_image':
                # ?r ?p ?o ?i ?m (rover, waypoint, objective, camera, mode)
                r, p, o, i, m = parts[1:]
                # Action applicable implies conditions met (calibrated, onboard, equipped, supports, visible_from, at)
                # Prioritize taking image only if the resulting data is needed for a goal
                if (o, m) in needed_images:
                     take_image_candidates.append(action)
            elif action_name == 'calibrate':
                # ?r ?i ?t ?w (rover, camera, objective, waypoint)
                r, i, t, w = parts[1:]
                # Action applicable implies conditions met (equipped_imaging, calibration_target, at, visible_from, onboard)
                # Check if this calibration enables taking a needed image that the rover doesn't have yet
                cal_target_obj = camera_calibration_target.get(i)
                # Only calibrate if camera is not calibrated and it helps with a needed image goal
                if (i, r) not in camera_calibrated and cal_target_obj == t:
                     supported_modes = camera_supports.get(i, set())
                     for needed_o, needed_m in needed_images:
                          # Check if calibrating camera i for target t enables getting needed image (needed_o, needed_m) by rover r
                          if needed_o == t and needed_m in supported_modes and (r, needed_o, needed_m) not in has_image_data:
                               enabling_candidates.append(action)
                               break # Found a reason to calibrate
            elif action_name == 'drop':
                # ?x ?y (rover, store)
                r, s = parts[1:]
                # Action applicable implies store_of s r, full s
                # Drop is useful if the rover needs to sample a needed sample but store is full.
                rover_location = rover_at.get(r)
                if rover_location: # Check rover location exists in state (always true for applicable action)
                     # Check if there's a needed sample at the current location that this rover can handle
                     if (rover_location in soil_samples and rover_location in needed_soil_waypoints and r in equipped_soil) or \
                        (rover_location in rock_samples and rover_location in needed_rock_waypoints and r in equipped_rock):
                         enabling_candidates.append(action)
            elif action_name == 'navigate':
                # ?x ?y ?z (rover, from, to)
                r, y, z = parts[1:]
                # Action applicable implies at r y, can_traverse r y z, visible y z
                is_useful_destination = False

                # Case 1: Navigate to sample location for needed data
                if (z in soil_samples and z in needed_soil_waypoints and r in equipped_soil) or \
                   (z in rock_samples and z in needed_rock_waypoints and r in equipped_rock):
                     is_useful_destination = True

                # Case 2: Navigate to image view location for needed image
                # Check if rover r needs to take an image (o, m) and z is a view location for o
                if not is_useful_destination and r in equipped_imaging:
                     for needed_o, needed_m in needed_images:
                          # Check if the image (r, needed_o, needed_m) is not yet acquired by this rover
                          if (r, needed_o, needed_m) not in has_image_data:
                              if needed_o in objective_view_locations and z in objective_view_locations[needed_o]:
                                  # Check if rover has a camera that supports mode m for objective o
                                  for cam, onboard_r in camera_onboard.items():
                                       if onboard_r == r and needed_m in camera_supports.get(cam, set()):
                                            is_useful_destination = True
                                            break
                                  if is_useful_destination: break
                     if is_useful_destination: break # Break outer loop if useful destination found

                # Case 3: Navigate to calibration view location for needed image
                # Check if rover r needs to calibrate a camera cam for target t that helps with a needed image goal
                if not is_useful_destination and r in equipped_imaging:
                    for cam, onboard_r in camera_onboard.items():
                         # Check if this camera needs calibrating for this rover
                         if onboard_r == r and (cam, r) not in camera_calibrated:
                              cal_target = camera_calibration_target.get(cam)
                              if cal_target and cal_target in objective_view_locations and z in objective_view_locations[cal_target]:
                                   # Z is a view location for the calibration target. Check if calibrating helps needed image.
                                   supported_modes = camera_supports.get(cam, set())
                                   for needed_o, needed_m in needed_images:
                                        # Check if this calibration enables getting needed image (needed_o, needed_m) by rover r
                                        if needed_o == cal_target and needed_m in supported_modes and (r, needed_o, needed_m) not in has_image_data:
                                             is_useful_destination = True
                                             break
                                   if is_useful_destination: break
                          if is_useful_destination: break # Break outer loop if useful destination found

                # Case 4: Navigate to lander location to communicate data
                # Check if rover r has any needed data and z is the lander location
                if not is_useful_destination and lander_location and z == lander_location:
                     has_needed_soil = any((r, w) in has_soil_data for w in needed_soil_waypoints)
                     has_needed_rock = any((r, w) in has_rock_data for w in needed_rock_waypoints)
                     has_needed_image = any((r, o, m) in has_image_data for o, m in needed_images)
                     if has_needed_soil or has_needed_rock or has_needed_image:
                          is_useful_destination = True

                if is_useful_destination:
                    navigate_candidates_useful.append(action)
                else:
                    navigate_candidates_any.append(action)

        # --- Select action based on prioritized categories ---

        if communicate_candidates:
            return random.choice(communicate_candidates)
        if sample_candidates:
            return random.choice(sample_candidates)
        if take_image_candidates:
            return random.choice(take_image_candidates)
        if enabling_candidates:
            return random.choice(enabling_candidates)
        if navigate_candidates_useful:
            return random.choice(navigate_candidates_useful)
        if navigate_candidates_any: # Fallback: pick any navigation if useful ones are not available
             return random.choice(navigate_candidates_any)

        # Final Fallback: Pick any action if no heuristic applies.
        # This should only happen if no actions were categorized or if the categorization logic
        # missed some valid path. Given the domain and goal structure, the categories above
        # should cover most goal-directed actions.
        if actions:
            return random.choice(actions)

        # If no actions are applicable at all (should be caught by the planner before calling select)
        return None
