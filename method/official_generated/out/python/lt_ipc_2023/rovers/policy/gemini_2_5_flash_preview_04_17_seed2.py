### LLM time = 56.30986142158508

##############################################################################
# Do NOT import anything else besides the following
##############################################################################
import random

from numplan.domain_specific_class import TaskHelper
from numplan.planning.state import State
from numplan.planning.task import Task
from numplan.policies.policy import Policy

Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value
##############################################################################


class P(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)

        ###### These variables are given in TaskHelper, no need to compute them ######
        self._init_atoms: Atoms
        self._init_values: Values # Not used in this domain
        self._goal_atoms: Atoms
        ##############################################################################

    def select(self, state: State, actions: list[str]) -> str:
        """A domain-dependent policy for the Rover domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            str: the selected action string.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values # Not used in this domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # Helper function to parse action strings
        def parse_action(action_str):
            parts = action_str.split()
            return parts[0], parts[1:]

        # Helper function to parse atom strings
        def parse_atom(atom_str):
             return atom_str.split()

        # 1. Prioritize communication actions that achieve unachieved goals
        for action_str in actions:
            name, params = parse_action(action_str)
            if name == "communicate_soil_data": # ?r ?l ?p ?x ?y
                if f"communicated_soil_data {params[2]}" in unachieved_goals:
                    return action_str
            elif name == "communicate_rock_data": # ?r ?l ?p ?x ?y
                if f"communicated_rock_data {params[2]}" in unachieved_goals:
                    return action_str
            elif name == "communicate_image_data": # ?r ?l ?o ?m ?x ?y
                if f"communicated_image_data {params[2]} {params[3]}" in unachieved_goals:
                    return action_str

        # 2. Prioritize data collection actions that produce data for unachieved goals
        for action_str in actions:
            name, params = parse_action(action_str)
            if name == "sample_soil": # ?x ?s ?p
                if f"communicated_soil_data {params[2]}" in unachieved_goals:
                    return action_str
            elif name == "sample_rock": # ?x ?s ?p
                if f"communicated_rock_data {params[2]}" in unachieved_goals:
                    return action_str
            elif name == "take_image": # ?r ?p ?o ?i ?m
                if f"communicated_image_data {params[2]} {params[4]}" in unachieved_goals:
                    return action_str

        # Helper: Find cameras/rovers that need calibrating for unachieved image goals
        needed_calibration_pairs = set() # (rover, camera)
        for goal in unachieved_goals:
            if goal.startswith("communicated_image_data"):
                _, _, objective, mode = parse_atom(goal)
                # Find cameras supporting this mode
                supporting_cameras = {parse_atom(atom)[1] for atom in atoms if atom.startswith("supports ") and len(parse_atom(atom)) == 3 and parse_atom(atom)[2] == mode}
                # Find rovers equipped for imaging with these cameras on board
                for camera in supporting_cameras:
                    for atom in atoms:
                         if atom.startswith("on_board ") and len(parse_atom(atom)) == 3 and parse_atom(atom)[1] == camera:
                              rover = parse_atom(atom)[2]
                              # Check if rover is equipped for imaging and camera is not calibrated for this rover
                              if f"equipped_for_imaging {rover}" in atoms and f"calibrated {camera} {rover}" not in atoms:
                                   needed_calibration_pairs.add((rover, camera))


        # 3. Prioritize calibration actions that enable imaging for unachieved goals
        for action_str in actions:
            name, params = parse_action(action_str)
            if name == "calibrate": # ?r ?i ?t ?w
                 rover, camera, target, waypoint = params
                 if (rover, camera) in needed_calibration_pairs:
                    return action_str

        # 4. Prioritize drop actions that enable sampling for unachieved goals
        for action_str in actions:
            name, params = parse_action(action_str)
            if name == "drop": # ?x ?y (rover, store)
                rover, store = params
                # Check if rover's store is full and it's at a sample location for an unachieved goal
                rover_at_waypoint = None
                for atom in atoms:
                    if atom.startswith("at ") and len(parse_atom(atom)) == 3 and parse_atom(atom)[1] == rover:
                        rover_at_waypoint = parse_atom(atom)[2]
                        break

                # Find the store object for this rover
                rover_store = None
                for atom in atoms:
                     if atom.startswith("store_of ") and len(parse_atom(atom)) == 3 and parse_atom(atom)[2] == rover:
                          rover_store = parse_atom(atom)[1]
                          break

                # Check if the drop action is for the correct store and if that store is full
                if rover_at_waypoint and rover_store == store and f"full {store}" in atoms:
                     # Check if there is a sample at the current location needed for a goal
                     needs_soil_sample_goal = f"communicated_soil_data {rover_at_waypoint}" in unachieved_goals and f"at_soil_sample {rover_at_waypoint}" in atoms and f"equipped_for_soil_analysis {rover}" in atoms
                     needs_rock_sample_goal = f"communicated_rock_data {rover_at_waypoint}" in unachieved_goals and f"at_rock_sample {rover_at_waypoint}" in atoms and f"equipped_for_rock_analysis {rover}" in atoms

                     if needs_soil_sample_goal or needs_rock_sample_goal:
                         return action_str


        # Helper: Identify goal-relevant destination waypoints for navigation
        relevant_waypoints = set()
        # Waypoints with uncommunicated soil/rock samples that exist
        for goal in unachieved_goals:
            if goal.startswith("communicated_soil_data"):
                _, _, wp = parse_atom(goal)
                if f"at_soil_sample {wp}" in atoms:
                    relevant_waypoints.add(wp)
            elif goal.startswith("communicated_rock_data"):
                 _, _, wp = parse_atom(goal)
                 if f"at_rock_sample {wp}" in atoms:
                      relevant_waypoints.add(wp)

        # Waypoints from which needed images can be taken for unachieved goals
        for goal in unachieved_goals:
            if goal.startswith("communicated_image_data"):
                _, _, objective, mode = parse_atom(goal)
                for atom in atoms:
                     if atom.startswith("visible_from ") and len(parse_atom(atom)) == 3 and parse_atom(atom)[1] == objective:
                          relevant_waypoints.add(parse_atom(atom)[2]) # Add waypoint visible from

        # Waypoints from which needed calibration targets are visible (for cameras needing calibration for image goals)
        for rover, camera in needed_calibration_pairs:
             for atom in atoms:
                  if atom.startswith("calibration_target ") and len(parse_atom(atom)) == 3 and parse_atom(atom)[1] == camera:
                       target = parse_atom(atom)[2]
                       for vis_atom in atoms:
                            if vis_atom.startswith("visible_from ") and len(parse_atom(vis_atom)) == 3 and parse_atom(vis_atom)[1] == target:
                                 relevant_waypoints.add(parse_atom(vis_atom)[2]) # Add waypoint visible from target


        # Lander locations and waypoints visible from landers (for communication)
        lander_locations = {parse_atom(atom)[2] for atom in atoms if atom.startswith("at_lander ") and len(parse_atom(atom)) == 3}
        relevant_waypoints.update(lander_locations)
        for lander_loc in lander_locations:
             for atom in atoms:
                  if atom.startswith("visible ") and len(parse_atom(atom)) == 3 and parse_atom(atom)[2] == lander_loc:
                       relevant_waypoints.add(parse_atom(atom)[1]) # Add waypoint visible TO lander loc
                  elif atom.startswith("visible ") and len(parse_atom(atom)) == 3 and parse_atom(atom)[1] == lander_loc:
                       relevant_waypoints.add(parse_atom(atom)[2]) # Add waypoint visible FROM lander loc


        # 5. Prioritize navigation towards goal-relevant waypoints
        for action_str in actions:
            name, params = parse_action(action_str)
            if name == "navigate": # ?x ?y ?z (rover, from_wp, to_wp)
                rover, from_wp, to_wp = params
                if to_wp in relevant_waypoints:
                    return action_str

        # 6. If no specific goal-directed action found, return the first applicable action (fallback)
        if actions:
            return actions[0]

        # Should not happen in a solvable problem before goal state
        # return None # Or raise an error
        # The search framework expects an action string
        raise Exception("No applicable actions found in a non-goal state!")

