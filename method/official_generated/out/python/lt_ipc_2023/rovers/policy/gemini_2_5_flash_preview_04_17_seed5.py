### LLM time = 137.65084886550903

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
        self._init_values: Values
        self._goal_atoms: Atoms
        ##############################################################################

        # Infer objects from initial state and goal atoms
        self.rovers = set()
        self.waypoints = set()
        self.stores = set()
        self.cameras = set()
        self.modes = set()
        self.objectives = set()
        self.landers = set()

        all_atoms = self._init_atoms.union(self._goal_atoms) # Include goal atoms to find all objects

        # Heuristic object extraction based on typical predicate structures in this domain
        for atom in all_atoms:
            parts = atom.split()
            predicate = parts[0]
            args = parts[1:]

            if not args: continue # Skip predicates without arguments

            if predicate == "at": self.rovers.add(args[0]); self.waypoints.add(args[1])
            elif predicate == "at_lander": self.landers.add(args[0]); self.waypoints.add(args[1])
            elif predicate == "can_traverse": self.rovers.add(args[0]); self.waypoints.add(args[1]); self.waypoints.add(args[2])
            elif predicate in ["equipped_for_soil_analysis", "equipped_for_rock_analysis", "equipped_for_imaging"]: self.rovers.add(args[0])
            elif predicate in ["empty", "full"]: self.stores.add(args[0])
            elif predicate in ["have_rock_analysis", "have_soil_analysis"]: self.rovers.add(args[0]); self.waypoints.add(args[1])
            elif predicate == "calibrated": self.cameras.add(args[0]); self.rovers.add(args[1])
            elif predicate == "supports": self.cameras.add(args[0]); self.modes.add(args[1])
            elif predicate == "visible": self.waypoints.add(args[0]); self.waypoints.add(args[1])
            elif predicate == "have_image": self.rovers.add(args[0]); self.objectives.add(args[1]); self.modes.add(args[2])
            elif predicate in ["communicated_soil_data", "communicated_rock_data"]: self.waypoints.add(args[0])
            elif predicate == "communicated_image_data": self.objectives.add(args[0]); self.modes.add(args[1])
            elif predicate in ["at_soil_sample", "at_rock_sample"]: self.waypoints.add(args[0])
            elif predicate == "visible_from": self.objectives.add(args[0]); self.waypoints.add(args[1])
            elif predicate == "store_of": self.stores.add(args[0]); self.rovers.add(args[1])
            elif predicate == "calibration_target": self.cameras.add(args[0]); self.objectives.add(args[1])
            elif predicate == "on_board": self.cameras.add(args[0]); self.rovers.add(args[1])


    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Rover domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            tuple[str, tuple[str]]: a selected action represented by a tuple of the action name
                and a tuple of the action arguments.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values # Not used in this domain
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # If goal is empty, return ""
        if not unachieved_goals:
             return ""

        # 1. Find relevant unachieved goals
        unachieved_soil_goals = {w for w in self.waypoints if f"communicated_soil_data {w}" in unachieved_goals}
        unachieved_rock_goals = {w for w in self.waypoints if f"communicated_rock_data {w}" in unachieved_goals}
        unachieved_image_goals = {(o, m) for o in self.objectives for m in self.modes if f"communicated_image_data {o} {m}" in unachieved_goals}

        # 2. Find collected data not yet communicated for a goal
        collected_soil_data = {(r, w) for r in self.rovers for w in self.waypoints if f"have_soil_analysis {r} {w}" in atoms and w in unachieved_soil_goals}
        collected_rock_data = {(r, w) for r in self.rovers for w in self.waypoints if f"have_rock_analysis {r} {w}" in atoms and w in unachieved_rock_goals}
        collected_image_data = {(r, o, m) for r in self.rovers for o in self.objectives for m in self.modes if f"have_image {r} {o} {m}" in atoms and (o, m) in unachieved_image_goals}

        # 3. Find what needs collecting (samples/images that are goals but not yet collected by *any* rover)
        needed_soil_samples = {w for w in unachieved_soil_goals if f"at_soil_sample {w}" in atoms and not any(f"have_soil_analysis {r} {w}" in atoms for r in self.rovers)}
        needed_rock_samples = {w for w in unachieved_rock_goals if f"at_rock_sample {w}" in atoms and not any(f"have_rock_analysis {r} {w}" in atoms for r in self.rovers)}
        needed_images = {(o, m) for (o, m) in unachieved_image_goals if not any(f"have_image {r} {o} {m}" in atoms for r in self.rovers)}

        # 4. Find relevant waypoints
        lander_waypoint = next((w for atom in atoms if atom.startswith("at_lander ") for l, w in [atom.split()[1:]]), None)

        # Waypoints visible from lander (communication points)
        comm_wps = {w for w in self.waypoints if lander_waypoint and f"visible {w} {lander_waypoint}" in atoms}
        # Sample locations for needed samples
        sample_wps = needed_soil_samples.union(needed_rock_samples)
        # Image locations for needed images
        image_wps = {w for w in self.waypoints for (o, m) in needed_images if f"visible_from {o} {w}" in atoms}

        # Rover store status (needed for sampling)
        rover_stores = {r: s for r in self.rovers for s in self.stores if f"store_of {s} {r}" in atoms}
        rover_store_full = {r for r in self.rovers if rover_stores.get(r) and f"full {rover_stores[r]}" in atoms}


        # 5. Action Selection Logic (Prioritized)

        # Prioritize communication actions for goals where data is collected
        for action in actions:
            parts = action.split()
            name = parts[0]
            # Check if action matches a communication type and its data is collected for a goal
            if name == "communicate_soil_data": # communicate_soil_data ?r ?l ?p ?x ?y
                r, l, p, x, y = parts[1:]
                if (r, p) in collected_soil_data: return action
            if name == "communicate_rock_data": # communicate_rock_data ?r ?l ?p ?x ?y
                r, l, p, x, y = parts[1:]
                if (r, p) in collected_rock_data: return action
            if name == "communicate_image_data": # communicate_image_data ?r ?l ?o ?m ?x ?y
                r, l, o, m, x, y = parts[1:]
                if (r, o, m) in collected_image_data: return action


        # Prioritize sample/take_image actions for goals where data is needed and not collected
        for action in actions:
            parts = action.split()
            name = parts[0]
            if name == "sample_soil": # sample_soil ?x ?s ?p
                 r, s, p = parts[1:]
                 if p in needed_soil_samples: return action
            if name == "sample_rock": # sample_rock ?x ?s ?p
                 r, s, p = parts[1:]
                 if p in needed_rock_samples: return action
            if name == "take_image": # take_image ?r ?p ?o ?i ?m
                 r, p, o, i, m = parts[1:]
                 if (o, m) in needed_images: return action


        # Prioritize calibrate actions if calibration is needed for a goal image
        for action in actions:
             parts = action.split()
             name = parts[0]
             if name == "calibrate": # calibrate ?r ?i ?t ?w
                  r, i, _, _ = parts[1:]
                  # Action preconditions (equipped, cal_target, at, visible_from target, on_board) are assumed met as it's in `actions`
                  # Check if the camera is currently NOT calibrated AND is relevant for a goal
                  if f"calibrated {i} {r}" not in atoms:
                      # Check if this camera i on rover r is relevant to any unachieved image goal
                      # Relevance: exists (o, m) in unachieved goals s.t. camera i on rover r supports mode m and is on board.
                      # Action applicability already ensures on_board.
                      is_relevant_for_goal = any(
                           (o_needed, m_needed) in unachieved_image_goals and
                           f"supports {i} {m_needed}" in atoms
                           for o_needed in self.objectives for m_needed in self.modes
                      )
                      if is_relevant_for_goal:
                          return action


        # --- Navigation Prioritization ---
        sample_navs = []
        image_navs = []
        comm_navs = []

        for action in actions:
            parts = action.split()
            name = parts[0]
            if name == "navigate": # navigate ?x ?y ?z
                r, current_wp, dest_wp = parts[1:]

                # Check if destination is a sample location for a needed sample (and rover is equipped)
                if dest_wp in sample_wps:
                     if (dest_wp in needed_soil_samples and f"equipped_for_soil_analysis {r}" in atoms) or \
                        (dest_wp in needed_rock_samples and f"equipped_for_rock_analysis {r}" in atoms):
                            sample_navs.append(action)
                            continue

                # Check if destination is an image location for a needed image (and rover is equipped)
                if dest_wp in image_wps:
                    if f"equipped_for_imaging {r}" in atoms:
                        # Check if any needed image goal is visible from this waypoint
                        if any(f"visible_from {o} {dest_wp}" in atoms for (o, m) in needed_images):
                             image_navs.append(action)
                             continue

                # Check if destination is a communication location and rover has data to communicate
                if dest_wp in comm_wps:
                     # Check if this rover has any collected data for an unachieved goal
                     has_data_to_comm = any((r, w) in collected_soil_data for w in self.waypoints) or \
                                        any((r, w) in collected_rock_data for w in self.waypoints) or \
                                        any((r, o, m) in collected_image_data for o in self.objectives for m in self.modes)
                     if has_data_to_comm:
                          comm_navs.append(action)
                          continue


        # Return preferred navigation action
        if sample_navs:
             return sample_navs[0]
        if image_navs:
             return image_navs[0]
        if comm_navs:
             return comm_navs[0]


        # Prioritize dropping data if the store is full and sampling might be needed for a goal
        # This is a weak heuristic due to the domain not tracking store contents precisely
        for action in actions:
            parts = action.split()
            name = parts[0]
            if name == "drop": # drop ?x ?y
                r, store = parts[1:]
                # Check if rover r has a full store
                if r in rover_store_full:
                    # Check if there are any unachieved soil/rock goals requiring a sample anywhere
                    # AND the rover is equipped for sampling
                    if (needed_soil_samples or needed_rock_samples) and \
                       (f"equipped_for_soil_analysis {r}" in atoms or f"equipped_for_rock_analysis {r}" in atoms):
                             return action


        # Default: Return the first applicable action if no goal-specific action is chosen
        # This includes any remaining navigate actions not prioritized above.
        if actions:
            return actions[0]

        # Should not happen in a solvable problem before goal is reached, but good practice
        return ""
