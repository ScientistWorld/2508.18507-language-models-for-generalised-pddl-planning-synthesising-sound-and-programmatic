### LLM time = 144.49388027191162

import random

from numplan.domain_specific_class import TaskHelper
from numplan.planning.state import State
from numplan.planning.task import Task
from numplan.policies.policy import Policy

# Type aliases for clarity
Atoms = set[str] # e.g., {"at rover1 waypoint1", "equipped_for_imaging rover1"}
Values = set[tuple[str, float]] # e.g., {("gripper-capacity g0", 1.0)} # Not used in Rover

##############################################################################
# Do NOT import anything else besides the following
##############################################################################
# Imports are already listed above based on the example and requirements.
##############################################################################


class P(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)
        # __init__ is kept simple, state parsing and goal analysis
        # happen within the select method for the current state.

    def select(self, state: State, actions: list[str]) -> str:
        """
        A policy for the Rover domain. Selects an action based on a greedy strategy
        prioritizing communication, data collection, calibration, dropping, and navigation
        towards goal-relevant locations.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: a selected action represented as a string "action_name arg1 ...".
        """
        atoms = self.get_atoms(state.atoms)
        # values = self.get_values(state.values) # Not used in Rover domain policy logic
        unachieved_goals = self.get_unachieved_goals(state)

        # If the goal is already achieved, there are no unachieved goals.
        # In this case, the policy doesn't need to select an action to make progress.
        # However, the problem setup implies select is called in non-goal states.
        # If actions is empty, it might be a dead end or goal state.
        if not actions:
             # Should not happen in a solvable non-goal state based on typical solver loop.
             # If it happens, there's no action to take.
             raise RuntimeError("Policy P received empty actions list.")


        # --- Parse State into Useful Data Structures ---
        # This is necessary because the state representation is raw atoms/values.
        rover_location = {} # rover -> waypoint
        lander_location = None # waypoint
        rover_equipped = {} # rover -> set of equipment types (soil, rock, imaging)
        rover_store = {} # rover -> store
        store_status = {} # store -> empty/full
        at_soil_sample_locations = set() # {waypoint}
        at_rock_sample_locations = set() # {waypoint}
        have_soil_analysis_data = set() # {(rover, waypoint)}
        have_rock_analysis_data = set() # {(rover, waypoint)}
        have_image_data = set() # {(rover, objective, mode)}
        camera_on_board = {} # camera -> rover
        camera_supports = {} # camera -> set of modes
        camera_calibration_target = {} # camera -> objective
        camera_calibrated = set() # {(camera, rover)} # calibrated is (calibrated camera rover)
        objective_visible_from = {} # objective -> set of waypoints
        waypoint_visible = {} # waypoint -> set of waypoints
        all_rovers_in_state = set() # Keep track of all rovers seen

        for atom in atoms:
            parts = atom.split()
            if not parts: continue
            pred = parts[0]
            args = parts[1:]

            if pred == "at":
                rover_location[args[0]] = args[1]
                all_rovers_in_state.add(args[0])
            elif pred == "at_lander": lander_location = args[1]
            elif pred == "equipped_for_soil_analysis":
                 rover_equipped.setdefault(args[0], set()).add("soil")
                 all_rovers_in_state.add(args[0])
            elif pred == "equipped_for_rock_analysis":
                 rover_equipped.setdefault(args[0], set()).add("rock")
                 all_rovers_in_state.add(args[0])
            elif pred == "equipped_for_imaging":
                 rover_equipped.setdefault(args[0], set()).add("imaging")
                 all_rovers_in_state.add(args[0])
            elif pred == "empty": store_status[args[0]] = "empty"
            elif pred == "full": store_status[args[0]] = "full"
            elif pred == "have_rock_analysis": have_rock_analysis_data.add(tuple(args))
            elif pred == "have_soil_analysis": have_soil_analysis_data.add(tuple(args))
            elif pred == "calibrated": camera_calibrated.add(tuple(args)) # (camera, rover)
            elif pred == "supports": camera_supports.setdefault(args[0], set()).add(args[1])
            elif pred == "visible": waypoint_visible.setdefault(args[0], set()).add(args[1])
            elif pred == "have_image": have_image_data.add(tuple(args)) # (rover, objective, mode)
            elif pred == "at_soil_sample": at_soil_sample_locations.add(args[0])
            elif pred == "at_rock_sample": at_rock_sample_locations.add(args[0])
            elif pred == "visible_from": objective_visible_from.setdefault(args[0], set()).add(args[1])
            elif pred == "store_of": rover_store[args[1]] = args[0] # rover -> store
            elif pred == "calibration_target": camera_calibration_target[args[0]] = args[1]
            elif pred == "on_board": camera_on_board[args[0]] = args[1] # camera -> rover


        # --- Identify Unachieved Goals by Type ---
        unachieved_soil_goals = set() # {waypoint}
        unachieved_rock_goals = set() # {waypoint}
        unachieved_image_goals = set() # {(objective, mode)}

        for goal in unachieved_goals:
            parts = goal.split()
            if not parts: continue
            pred = parts[0]
            args = parts[1:]
            if pred == "communicated_soil_data": unachieved_soil_goals.add(args[0])
            elif pred == "communicated_rock_data": unachieved_rock_goals.add(args[0])
            elif pred == "communicated_image_data": unachieved_image_goals.add(tuple(args)) # (objective, mode)

        # --- Helper Functions based on Parsed State ---
        def get_store(rover):
             return rover_store.get(rover)

        def is_store_full(store):
             return store_status.get(store) == "full"

        def is_calibrated(camera, rover):
             return (camera, rover) in camera_calibrated

        # --- Identify Goal-Relevant Waypoints for Navigation ---
        target_waypoints = set()
        target_waypoints.update(unachieved_soil_goals) # Waypoints whose soil data is needed
        target_waypoints.update(unachieved_rock_goals) # Waypoints whose rock data is needed

        # Waypoints visible from objectives needed for communication
        for obj, mode in unachieved_image_goals:
            if obj in objective_visible_from:
                 target_waypoints.update(objective_visible_from[obj])

        # Lander location for communication
        if lander_location:
            target_waypoints.add(lander_location)

        # Calibration target locations for cameras needed for image goals
        # Find cameras needed for unachieved image goals (any camera supporting the needed mode)
        cameras_relevant_for_goals = set()
        for obj, mode in unachieved_image_goals:
            for cam, modes in camera_supports.items():
                if mode in modes:
                     cameras_relevant_for_goals.add(cam)

        # Find calibration target waypoints for relevant cameras
        for camera in cameras_relevant_for_goals:
            if camera in camera_calibration_target:
                target_obj = camera_calibration_target[camera]
                if target_obj in objective_visible_from:
                     target_waypoints.update(objective_visible_from[target_obj])


        # --- Filter Applicable Actions based on Priority ---
        applicable_actions_by_type = {}
        for action_str in actions:
             action_type = action_str.split()[0]
             applicable_actions_by_type.setdefault(action_type, []).append(action_str)

        # 1. Communicate required image data
        for action in applicable_actions_by_type.get("communicate_image_data", []):
             parts = action.split()
             # communicate_image_data ?r ?l ?o ?m ?x ?y
             # Preconditions checked by applicable actions list, only check goal relevance
             r, l, o, m, x, y = parts[1:]
             if (o, m) in unachieved_image_goals:
                 return action

        # 2. Communicate required soil data
        for action in applicable_actions_by_type.get("communicate_soil_data", []):
             parts = action.split()
             # communicate_soil_data ?r ?l ?p ?x ?y
             # Preconditions checked by applicable actions list, only check goal relevance
             r, l, p, x, y = parts[1:]
             if p in unachieved_soil_goals:
                 return action

        # 3. Communicate required rock data
        for action in applicable_actions_by_type.get("communicate_rock_data", []):
             parts = action.split()
             # communicate_rock_data ?r ?l ?p ?x ?y
             # Preconditions checked by applicable actions list, only check goal relevance
             r, l, p, x, y = parts[1:]
             if p in unachieved_rock_goals:
                 return action

        # 4. Sample soil needed for goal
        for action in applicable_actions_by_type.get("sample_soil", []):
             parts = action.split()
             # sample_soil ?x ?s ?p
             # Preconditions checked by applicable actions list, only check goal relevance
             x, s, p = parts[1:]
             if p in unachieved_soil_goals:
                 return action

        # 5. Sample rock needed for goal
        for action in applicable_actions_by_type.get("sample_rock", []):
             parts = action.split()
             # sample_rock ?x ?s ?p
             # Preconditions checked by applicable actions list, only check goal relevance
             x, s, p = parts[1:]
             if p in unachieved_rock_goals:
                 return action

        # 6. Take image needed for goal
        for action in applicable_actions_by_type.get("take_image", []):
             parts = action.split()
             # take_image ?r ?p ?o ?i ?m
             # Preconditions checked by applicable actions list, only check goal relevance
             r, p, o, i, m = parts[1:]
             if (o, m) in unachieved_image_goals:
                 return action

        # 7. Calibrate camera needed for image goal
        for action in applicable_actions_by_type.get("calibrate", []):
             parts = action.split()
             # calibrate ?r ?i ?t ?w
             # Preconditions checked by applicable actions list
             r, i, t, w = parts[1:]
             # Check if this camera is relevant for *any* unachieved image goal
             # And the action's effect (calibrated ?i ?r) is not already true
             # The second check 'not is_calibrated(i, r)' is redundant if trusting the 'actions' list fully
             # but adds clarity to the policy's intent.
             if i in cameras_relevant_for_goals:
                 return action

        # 8. Drop sample if needed to enable sampling for a goal
        # Identify rovers whose stores are full and *could* sample (equipped, sample present)
        # but are blocked by a full store, and that sample is needed for a goal.
        rovers_potentially_blocked_sampling = set()
        for r in all_rovers_in_state:
            store = get_store(r)
            current_wp = rover_location.get(r)
            if store and current_wp and is_store_full(store):
                # Check if there is a needed soil/rock sample at this location and rover is equipped
                is_equipped_soil = "soil" in rover_equipped.get(r, set())
                is_equipped_rock = "rock" in rover_equipped.get(r, set())
                needs_soil_here = current_wp in unachieved_soil_goals and current_wp in at_soil_sample_locations and is_equipped_soil
                needs_rock_here = current_wp in unachieved_rock_goals and current_wp in at_rock_sample_locations and is_equipped_rock

                if needs_soil_here or needs_rock_here:
                     rovers_potentially_blocked_sampling.add(r)

        if rovers_potentially_blocked_sampling:
             for action in applicable_actions_by_type.get("drop", []):
                 parts = action.split()
                 # drop ?x ?y
                 # Preconditions checked by applicable actions list
                 x, y = parts[1:]
                 # Check if this drop action is for a rover that needs to drop
                 if x in rovers_potentially_blocked_sampling:
                     return action


        # 9. Navigate towards a goal-relevant waypoint
        navigate_actions = applicable_actions_by_type.get("navigate", [])
        prioritized_navigate_actions = []
        other_navigate_actions = []

        for action in navigate_actions:
            parts = action.split()
            # navigate ?x ?y ?z
            # Preconditions checked by applicable actions list
            r, from_wp, to_wp = parts[1:]
            if to_wp in target_waypoints:
                # Prioritize moving any rover towards any target waypoint.
                prioritized_navigate_actions.append(action)
            else:
                other_navigate_actions.append(action)

        if prioritized_navigate_actions:
            # Pick the first prioritized navigate action found
            return prioritized_navigate_actions[0]

        # 10. Any applicable navigate action (fallback if not moving towards a known target in one step)
        if other_navigate_actions:
             # Pick the first found among other navigate actions
             return other_navigate_actions[0]

        # Fallback: If no prioritized action was found, return a random action from the full list.
        # This covers any remaining applicable actions not explicitly handled by the priority list.
        # If actions was empty, we would have raised an error at the beginning.
        return random.choice(actions)
