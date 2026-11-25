### LLM time = 82.01931667327881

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
        # No numeric fluents in this domain, so _init_values is not needed

    def _parse_state_atoms(self, atoms: Atoms):
        state_info = {
            "rover_at": {}, # rover -> waypoint
            "lander_at": {}, # lander -> waypoint
            "soil_at": set(), # waypoint
            "rock_at": set(), # waypoint
            "visible": set(), # (w1, w2)
            "can_traverse": set(), # (r, w1, w2)
            "equipped_soil": set(), # rover
            "equipped_rock": set(), # rover
            "equipped_imaging": set(), # rover
            "rover_store": {}, # store -> rover
            "store_status": {}, # store -> "empty" or "full"
            "have_soil": set(), # (rover, waypoint)
            "have_rock": set(), # (rover, waypoint)
            "have_image": set(), # (rover, objective, mode)
            "calibrated": set(), # (camera, rover)
            "supports": set(), # (camera, mode)
            "visible_from_obj": set(), # (objective, waypoint)
            "calibration_target": set(), # (camera, target_objective)
            "on_board": set(), # (camera, rover)
        }

        for atom_str in atoms:
            parts = atom_str.split()
            pred = parts[0]
            args = parts[1:]
            if pred == "at":
                state_info["rover_at"][args[0]] = args[1]
            elif pred == "at_lander":
                state_info["lander_at"][args[0]] = args[1]
            elif pred == "at_soil_sample":
                state_info["soil_at"].add(args[0])
            elif pred == "at_rock_sample":
                state_info["rock_at"].add(args[0])
            elif pred == "visible":
                state_info["visible"].add(tuple(args))
            elif pred == "can_traverse":
                state_info["can_traverse"].add(tuple(args))
            elif pred == "equipped_for_soil_analysis":
                state_info["equipped_soil"].add(args[0])
            elif pred == "equipped_for_rock_analysis":
                state_info["equipped_rock"].add(args[0])
            elif pred == "equipped_for_imaging":
                state_info["equipped_imaging"].add(args[0])
            elif pred == "empty":
                state_info["store_status"][args[0]] = "empty"
            elif pred == "full":
                state_info["store_status"][args[0]] = "full"
            elif pred == "store_of":
                state_info["rover_store"][args[0]] = args[1]
            elif pred == "have_soil_analysis":
                state_info["have_soil"].add(tuple(args))
            elif pred == "have_rock_analysis":
                state_info["have_rock"].add(tuple(args))
            elif pred == "have_image":
                state_info["have_image"].add(tuple(args))
            elif pred == "calibrated":
                state_info["calibrated"].add(tuple(args))
            elif pred == "supports":
                state_info["supports"].add(tuple(args))
            elif pred == "visible_from":
                state_info["visible_from_obj"].add(tuple(args))
            elif pred == "calibration_target":
                state_info["calibration_target"].add(tuple(args))
            elif pred == "on_board":
                state_info["on_board"].add(tuple(args))

        return state_info

    def _parse_unachieved_goals(self, unachieved_goal_atoms: Atoms):
        goal_info = {
            "communicate_soil": set(), # waypoint
            "communicate_rock": set(), # waypoint
            "communicate_image": set(), # (objective, mode)
        }
        for atom_str in unachieved_goal_atoms:
            parts = atom_str.split()
            pred = parts[0]
            args = parts[1:]
            if pred == "communicated_soil_data":
                goal_info["communicate_soil"].add(args[0])
            elif pred == "communicated_rock_data":
                goal_info["communicate_rock"].add(args[0])
            elif pred == "communicated_image_data":
                goal_info["communicate_image"].add(tuple(args))
        return goal_info


    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        values = self.get_values(state.values) # Values are empty in this domain
        unachieved_goals = self.get_unachieved_goals(state)

        state_info = self._parse_state_atoms(atoms)
        goal_info = self._parse_unachieved_goals(unachieved_goals)

        rover_at = state_info["rover_at"]
        lander_at = state_info["lander_at"]
        soil_at = state_info["soil_at"]
        rock_at = state_info["rock_at"]
        visible = state_info["visible"]
        can_traverse = state_info["can_traverse"]
        equipped_soil = state_info["equipped_soil"]
        equipped_rock = state_info["equipped_rock"]
        equipped_imaging = state_info["equipped_imaging"]
        rover_store = state_info["rover_store"]
        store_status = state_info["store_status"]
        have_soil = state_info["have_soil"]
        have_rock = state_info["have_rock"]
        have_image = state_info["have_image"]
        calibrated = state_info["calibrated"]
        supports = state_info["supports"]
        visible_from_obj = state_info["visible_from_obj"]
        calibration_target = state_info["calibration_target"]
        on_board = state_info["on_board"]

        unachieved_communicate_soil = goal_info["communicate_soil"]
        unachieved_communicate_rock = goal_info["communicate_rock"]
        unachieved_communicate_image = goal_info["communicate_image"]

        lander_loc = next(iter(lander_at.values()), None) # Assume one lander


        # 1. Prioritize Communication
        for action in actions:
            parts = action.split()
            action_name = parts[0]
            args = parts[1:]
            if action_name == "communicate_soil_data":
                # ?r ?l ?p ?x ?y
                p = args[2]
                if p in unachieved_communicate_soil:
                    return action
            elif action_name == "communicate_rock_data":
                 # ?r ?l ?p ?x ?y
                p = args[2]
                if p in unachieved_communicate_rock:
                    return action
            elif action_name == "communicate_image_data":
                # ?r ?l ?o ?m ?x ?y
                o, m = args[2], args[3]
                if (o, m) in unachieved_communicate_image:
                    return action

        # 2. Prioritize Sampling (Soil then Rock)
        for action in actions:
            parts = action.split()
            action_name = parts[0]
            args = parts[1:]
            r = args[0]
            if action_name == "sample_soil":
                # ?x ?s ?p
                p = args[2]
                # Applicable action implies rover is at p, equipped for soil, store empty, sample exists.
                # Check if this sample is needed and not already collected by this rover.
                if p in unachieved_communicate_soil and (r, p) not in have_soil:
                     return action
            elif action_name == "sample_rock":
                # ?x ?s ?p
                p = args[2]
                 # Applicable action implies rover is at p, equipped for rock, store empty, sample exists.
                # Check if this sample is needed and not already collected by this rover.
                if p in unachieved_communicate_rock and (r, p) not in have_rock:
                    return action

        # 3. Prioritize Taking Image
        for action in actions:
            parts = action.split()
            action_name = parts[0]
            args = parts[1:]
            if action_name == "take_image":
                # ?r ?p ?o ?i ?m
                r, p, o, i, m = args
                # Applicable action implies calibrated, on_board, equipped_for_imaging, supports, visible_from, at rover.
                # Check if this image (o, m) is needed and not already collected by this rover.
                if (o, m) in unachieved_communicate_image and (r, o, m) not in have_image:
                    return action

        # 4. Prioritize Calibration
        for action in actions:
            parts = action.split()
            action_name = parts[0]
            args = parts[1:]
            if action_name == "calibrate":
                # ?r ?i ?t ?w
                r, i, t, w = args
                # Applicable action implies equipped_for_imaging, calibration_target, at rover, visible_from_target, on_board.
                # Check if this camera is not calibrated and is needed for any unachieved image goal involving this target.
                if (i, r) not in calibrated:
                     is_calibration_useful = False
                     for obj_goal, mode_goal in unachieved_communicate_image:
                         if (i, mode_goal) in supports and obj_goal == t:
                              is_calibration_useful = True
                              break
                     if is_calibration_useful:
                         return action

        # 5. Prioritize Drop (to free store for sampling)
        for action in actions:
             parts = action.split()
             action_name = parts[0]
             args = parts[1:]
             if action_name == "drop":
                 # ?x ?y (rover, store)
                 r, s = args[0], args[1]
                 # Applicable action implies store is full.
                 # Check if dropping is useful for sampling goals for this rover.
                 rover_can_sample_soil = r in equipped_soil and len(unachieved_communicate_soil) > 0
                 rover_can_sample_rock = r in equipped_rock and len(unachieved_communicate_rock) > 0
                 if store_status.get(s) == "full" and (rover_can_sample_soil or rover_can_sample_rock):
                     return action

        # 6. Prioritize Navigation (towards relevant waypoints)

        # Identify relevant target waypoints
        target_wps = set()

        # Waypoints with samples needed for goals
        for w in unachieved_communicate_soil:
            if w in soil_at:
                target_wps.add(w)
        for w in unachieved_communicate_rock:
            if w in rock_at:
                target_wps.add(w)

        # Waypoints visible from objectives needed for goals
        for o_goal, m_goal in unachieved_communicate_image:
             # Find waypoints from which this objective is visible
             for o_v, w_v in visible_from_obj:
                 if o_v == o_goal:
                     target_wps.add(w_v)

        # Waypoints visible from lander if communication is needed by any rover for any goal
        if lander_loc and (unachieved_communicate_soil or unachieved_communicate_rock or unachieved_communicate_image):
            for w1, w2 in visible:
                if w2 == lander_loc:
                     target_wps.add(w1) # w1 is visible from lander_loc


        # Waypoints visible from calibration targets for cameras on rovers needing calibration for goals
        for cam, r in on_board:
             if (cam, r) not in calibrated:
                 # Find the calibration target for this camera
                 for cam_targ, targ_obj in calibration_target:
                     if cam_targ == cam:
                          # Check if this camera/target combo is relevant to an unachieved image goal
                          is_relevant_calib = False
                          for obj_goal, mode_goal in unachieved_communicate_image:
                              if obj_goal == targ_obj and (cam, mode_goal) in supports:
                                  is_relevant_calib = True
                                  break
                          # If relevant, add waypoints visible from the calibration target object
                          if is_relevant_calib:
                              for obj_v, w_v in visible_from_obj:
                                  if obj_v == targ_obj:
                                      target_wps.add(w_v)


        # Filter navigation actions to only those going towards a target waypoint
        nav_actions_to_target = []
        for action in actions:
            parts = action.split()
            action_name = parts[0]
            args = parts[1:]
            if action_name == "navigate":
                # ?x ?y ?z (rover, current_waypoint, target_waypoint)
                r, current_w, target_w = args
                # Check if the rover is at the current_w, which is handled by applicable actions.
                # Check if the destination target_w is one of our goal-relevant waypoints.
                if target_w in target_wps:
                     nav_actions_to_target.append(action)

        if nav_actions_to_target:
             # If multiple navigation actions lead to target waypoints, pick one.
             # Simple: pick the first one.
             return nav_actions_to_target[0]


        # 7. Fallback: If no prioritized action, take any applicable action (e.g., a random one)
        # This means no immediate communication, sample, image, calibrate, drop, or navigation
        # towards a specifically identified goal-relevant waypoint is applicable or useful.
        # Pick a random action to explore.
        if actions:
            return random.choice(actions)

        # Should not happen if applicable actions list is non-empty
        # The problem context implies actions will not be empty if the goal is not reached.
        # If it is empty, the planner would terminate anyway.
        # Returning a random action if any exist covers all cases where select is called.
        raise RuntimeError("Policy failed to select an action from non-empty applicable actions list.")
