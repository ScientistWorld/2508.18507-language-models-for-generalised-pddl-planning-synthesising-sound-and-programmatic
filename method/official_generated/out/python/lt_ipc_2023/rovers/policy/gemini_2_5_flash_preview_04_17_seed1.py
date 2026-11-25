### LLM time = 111.35851669311523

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

def get_args(action_string: str) -> list[str]:
    """Helper to parse action string into list of arguments."""
    return action_string.split()

def get_atoms_with_predicate(atoms: Atoms, predicate: str) -> list[list[str]]:
    """Helper to filter atoms by predicate and return arguments."""
    results = []
    prefix = predicate + " "
    for atom in atoms:
        if atom.startswith(prefix):
            results.append(atom.split()[1:])
    return results

def get_rover_location(atoms: Atoms, rover: str) -> str | None:
    """Helper to get the current waypoint of a rover."""
    prefix = f"at {rover} "
    for atom in atoms:
        if atom.startswith(prefix):
            return atom.split()[2]
    return None

def get_store_of_rover(atoms: Atoms, rover: str) -> str | None:
    """Helper to get the store object for a rover."""
    for atom in atoms:
        parts = atom.split()
        if parts[0] == 'store_of' and len(parts) == 3 and parts[2] == rover:
            return parts[1]
    return None

def get_camera_on_rover(atoms: Atoms, rover: str) -> str | None:
    """Helper to get a camera object on a rover (assuming at most one relevant)."""
    for atom in atoms:
         parts = atom.split()
         if parts[0] == 'on_board' and len(parts) == 3 and parts[2] == rover:
             return parts[1] # return first camera found

def rover_is_equipped(atoms: Atoms, rover: str, equipment_type: str) -> bool:
    """Helper to check if a rover is equipped for something."""
    return f"equipped_for_{equipment_type} {rover}" in atoms

def store_is_empty(atoms: Atoms, store: str) -> bool:
     """Helper to check if a store is empty."""
     return f"empty {store}" in atoms

def store_is_full(atoms: Atoms, store: str) -> bool:
     """Helper to check if a store is full."""
     return f"full {store}" in atoms

def is_camera_calibrated(atoms: Atoms, camera: str, rover: str) -> bool:
    """Helper to check if a camera is calibrated on a rover."""
    return f"calibrated {camera} {rover}" in atoms

def camera_supports_mode(atoms: Atoms, camera: str, mode: str) -> bool:
    """Helper to check if a camera supports a mode."""
    return f"supports {camera} {mode}" in atoms

def get_needed_data(unachieved_goals: Atoms) -> set[str]:
    """Helper to extract the data needed for unachieved communication goals."""
    needed = set()
    for goal in unachieved_goals:
        parts = goal.split()
        if parts[0] == "communicated_soil_data" and len(parts) == 2:
            needed.add(f"have_soil_analysis {parts[1]}")
        elif parts[0] == "communicated_rock_data" and len(parts) == 2:
            needed.add(f"have_rock_analysis {parts[1]}")
        elif parts[0] == "communicated_image_data" and len(parts) == 3:
            needed.add(f"have_image {parts[1]} {parts[2]}")
    return needed

def rover_has_data(atoms: Atoms, rover: str, data_atom_prefix: str) -> bool:
    """Helper to check if a rover has specific data (e.g., have_soil_analysis rover1)."""
    prefix = f"{data_atom_prefix} {rover} "
    for atom in atoms:
        if atom.startswith(prefix):
            return True
    return False

def get_lander_location(atoms: Atoms, lander: str) -> str | None:
    """Helper to get the waypoint of a lander."""
    prefix = f"at_lander {lander} "
    for atom in atoms:
        if atom.startswith(prefix):
            return atom.split()[2]
    return None

def are_visible(atoms: Atoms, w1: str, w2: str) -> bool:
    """Helper to check if two waypoints are visible."""
    return f"visible {w1} {w2}" in atoms

def is_sample_at_waypoint(atoms: Atoms, sample_type: str, waypoint: str) -> bool:
    """Helper to check if a sample exists at a waypoint."""
    if sample_type == 'soil':
        return f"at_soil_sample {waypoint}" in atoms
    elif sample_type == 'rock':
        return f"at_rock_sample {waypoint}" in atoms
    return False

def is_objective_visible_from(atoms: Atoms, objective: str, waypoint: str) -> bool:
    """Helper to check if an objective is visible from a waypoint."""
    return f"visible_from {objective} {waypoint}" in atoms

def get_calibration_target(atoms: Atoms, camera: str) -> str | None:
     """Helper to get the calibration target for a camera."""
     prefix = f"calibration_target {camera} "
     for atom in atoms:
         if atom.startswith(prefix):
             return atom.split()[2]
     return None


class P(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)

        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms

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
        values = self.get_values(state.values)  # Values (Not used in this domain's policy)
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        needed_data = get_needed_data(unachieved_goals)

        # Helper function to check if a data atom corresponds to an unachieved goal
        def is_data_needed(data_atom_string: str) -> bool:
            """Checks if the specific data (e.g., 'have_soil_analysis w1') is needed for an unachieved goal."""
            parts = data_atom_string.split()
            if parts[0] == "have_soil_analysis" and len(parts) == 2:
                return f"communicated_soil_data {parts[1]}" in unachieved_goals
            elif parts[0] == "have_rock_analysis" and len(parts) == 2:
                return f"communicated_rock_data {parts[1]}" in unachieved_goals
            elif parts[0] == "have_image" and len(parts) == 3:
                return f"communicated_image_data {parts[1]} {parts[2]}" in unachieved_goals
            return False

        # 1. Prioritize Communication Actions for Needed Data
        for action in actions:
            parts = get_args(action)
            if parts[0] == "communicate_soil_data" and len(parts) == 6:
                # communicate_soil_data ?r ?l ?p ?x ?y
                rover, lander, sample_w, rover_w, lander_w = parts[1:]
                if f"have_soil_analysis {rover} {sample_w}" in atoms and is_data_needed(f"have_soil_analysis {sample_w}"):
                     return action

            elif parts[0] == "communicate_rock_data" and len(parts) == 6:
                # communicate_rock_data ?r ?l ?p ?x ?y
                rover, lander, sample_w, rover_w, lander_w = parts[1:]
                if f"have_rock_analysis {rover} {sample_w}" in atoms and is_data_needed(f"have_rock_analysis {sample_w}"):
                     return action

            elif parts[0] == "communicate_image_data" and len(parts) == 6:
                # communicate_image_data ?r ?l ?o ?m ?x ?y
                rover, lander, objective, mode, rover_w, lander_w = parts[1:]
                if f"have_image {rover} {objective} {mode}" in atoms and is_data_needed(f"have_image {objective} {mode}"):
                    return action

        # 2. Prioritize Sample/Image Collection Actions for Needed Data
        for action in actions:
            parts = get_args(action)
            if parts[0] == "sample_soil" and len(parts) == 4:
                # sample_soil ?x ?s ?p
                rover, store, sample_w = parts[1:]
                if is_data_needed(f"have_soil_analysis {sample_w}"):
                    return action

            elif parts[0] == "sample_rock" and len(parts) == 4:
                # sample_rock ?x ?s ?p
                rover, store, sample_w = parts[1:]
                if is_data_needed(f"have_rock_analysis {sample_w}"):
                    return action

            elif parts[0] == "take_image" and len(parts) == 6:
                # take_image ?r ?p ?o ?i ?m
                rover, image_w, objective, camera, mode = parts[1:]
                if is_data_needed(f"have_image {objective} {mode}"):
                     return action

        # 3. Prioritize Calibration if Needed for Imaging
        for action in actions:
            parts = get_args(action)
            if parts[0] == "calibrate" and len(parts) == 5:
                # calibrate ?r ?i ?t ?w
                rover, camera, target, cal_w = parts[1:]
                # Check if this calibration enables a needed take_image
                # Find goals requiring this camera/rover combo
                for data_atom in needed_data:
                    if data_atom.startswith("have_image"):
                        _, obj, mode = data_atom.split()
                        # Need to check if this rover + camera can produce this image data
                        # Check camera is on board and supports mode (preconditions of take_image)
                        # and if it's not currently calibrated (precondition of calibrate)
                        if f"on_board {camera} {rover}" in atoms and \
                           f"supports {camera} {mode}" in atoms and \
                           f"calibrated {camera} {rover}" not in atoms:
                            # This calibration enables a needed image
                            return action

        # 4. Prioritize Drop (if sample communicated or not needed)
        for action in actions:
            parts = get_args(action)
            if parts[0] == "drop" and len(parts) == 3:
                 # drop ?x ?y
                 rover, store = parts[1:]
                 # Check if store is full
                 if store_is_full(atoms, store):
                     # Find samples currently held by the rover (heuristic)
                     rover_soil_samples = {p.split()[2] for p in atoms if p.startswith(f"have_soil_analysis {rover} ")}
                     rover_rock_samples = {p.split()[2] for p in atoms if p.startswith(f"have_rock_analysis {rover} ")}

                     # Check if any held soil sample data is NOT needed
                     drop_soil = False
                     for sample_w in rover_soil_samples:
                          if not is_data_needed(f"have_soil_analysis {sample_w}"):
                              drop_soil = True
                              break

                     # Check if any held rock sample data is NOT needed
                     drop_rock = False
                     for sample_w in rover_rock_samples:
                         if not is_data_needed(f"have_rock_analysis {sample_w}"):
                             drop_rock = True
                             break

                     # If the rover has a full store and *some* held data is not needed, drop it.
                     # This covers the case where the data is communicated or wasn't a goal.
                     if drop_soil or drop_rock:
                          return action

        # 5. Prioritize Navigation towards goal-relevant locations
        rover_locations = {}
        for rover_atom_parts in get_atoms_with_predicate(atoms, "at"):
            if len(rover_atom_parts) == 2:
                rover, loc = rover_atom_parts
                rover_locations[rover] = loc

        lander_locations = {}
        for lander_atom_parts in get_atoms_with_predicate(atoms, "at_lander"):
            if len(lander_atom_parts) == 2:
                lander, loc = lander_atom_parts
                lander_locations[lander] = loc

        # Collect relevant target waypoints based on needed data
        target_waypoints = set()

        # Target: Sample locations for needed samples
        for data_atom in needed_data:
            if data_atom.startswith("have_soil_analysis"):
                sample_w = data_atom.split()[1]
                if f"at_soil_sample {sample_w}" in atoms:
                    target_waypoints.add(sample_w)
            elif data_atom.startswith("have_rock_analysis"):
                sample_w = data_atom.split()[1]
                if f"at_rock_sample {sample_w}" in atoms:
                    target_waypoints.add(sample_w)

        # Target: Image locations for needed images
        for data_atom in needed_data:
            if data_atom.startswith("have_image"):
                objective, mode = data_atom.split()[1:]
                for loc_parts in get_atoms_with_predicate(atoms, "visible_from"):
                    if len(loc_parts) == 2 and loc_parts[0] == objective:
                        target_waypoints.add(loc_parts[1])

        # Target: Calibration locations for needed calibrations
        for data_atom in needed_data:
            if data_atom.startswith("have_image"):
                 objective, mode = data_atom.split()[1:]
                 # Find cameras/rovers relevant to this needed image
                 for on_board_parts in get_atoms_with_predicate(atoms, "on_board"):
                      if len(on_board_parts) == 2:
                           camera, rover = on_board_parts
                           if f"equipped_for_imaging {rover}" in atoms and \
                              f"supports {camera} {mode}" in atoms and \
                              f"calibrated {camera} {rover}" not in atoms:
                                # This camera/rover needs calibration for a needed image
                                cal_target = get_calibration_target(atoms, camera)
                                if cal_target:
                                    for vis_parts in get_atoms_with_predicate(atoms, "visible_from"):
                                         if len(vis_parts) == 2 and vis_parts[0] == cal_target:
                                              target_waypoints.add(vis_parts[1])


        # Target: Communication locations for rovers holding needed data
        rovers_with_needed_data = set()
        for data_atom in needed_data:
            if data_atom.startswith("have_soil_analysis"):
                sample_w = data_atom.split()[1]
                for have_parts in get_atoms_with_predicate(atoms, "have_soil_analysis"):
                     if len(have_parts) == 2 and have_parts[1] == sample_w:
                         rovers_with_needed_data.add(have_parts[0])
            elif data_atom.startswith("have_rock_analysis"):
                sample_w = data_atom.split()[1]
                for have_parts in get_atoms_with_predicate(atoms, "have_rock_analysis"):
                     if len(have_parts) == 2 and have_parts[1] == sample_w:
                         rovers_with_needed_data.add(have_parts[0])
            elif data_atom.startswith("have_image"):
                objective, mode = data_atom.split()[1:]
                for have_parts in get_atoms_with_predicate(atoms, "have_image"):
                    if len(have_parts) == 3 and have_parts[1] == objective and have_parts[2] == mode:
                         rovers_with_needed_data.add(have_parts[0])

        if rovers_with_needed_data:
            for lander_w in lander_locations.values():
                # Any waypoint visible from a lander waypoint is a communication point
                 for vis_parts in get_atoms_with_predicate(atoms, "visible"):
                      if len(vis_parts) == 2 and (vis_parts[0] == lander_w or vis_parts[1] == lander_w):
                           target_waypoints.add(vis_parts[0]) # Add both ends if visible

        # Prioritize navigations that move *towards* a target waypoint,
        # provided the rover is capable of doing something useful there.
        for action in actions:
            parts = get_args(action)
            if parts[0] == "navigate" and len(parts) == 4:
                # navigate ?x ?y ?z
                rover, from_w, to_w = parts[1:]
                current_w = get_rover_location(atoms, rover)

                if current_w == from_w and to_w in target_waypoints:
                     # Check if this rover can actually benefit from reaching this target
                     is_equipped_soil = rover_is_equipped(atoms, rover, "soil_analysis")
                     is_equipped_rock = rover_is_equipped(atoms, rover, "rock_analysis")
                     is_equipped_imaging = rover_is_equipped(atoms, rover, "imaging")
                     rover_store = get_store_of_rover(atoms, rover)
                     rover_store_empty = store_is_empty(atoms, rover_store) if rover_store else False

                     can_sample = (is_equipped_soil or is_equipped_rock) and rover_store_empty
                     can_image = is_equipped_imaging

                     holds_needed_sample_data = any(is_data_needed(f"have_soil_analysis {p.split()[2]}") for p in atoms if p.startswith(f"have_soil_analysis {rover} ")) or \
                                                any(is_data_needed(f"have_rock_analysis {p.split()[2]}") for p in atoms if p.startswith(f"have_rock_analysis {rover} "))
                     holds_needed_image_data = any(is_data_needed(f"have_image {p.split()[1]} {p.split()[2]}") for p in atoms if p.startswith(f"have_image {rover} "))


                     if to_w in sample_locations and can_sample:
                         return action # Navigating to sample for a capable rover

                     # Check if navigating to image/cal location benefits imaging rover
                     if can_image:
                        is_image_target = False
                        for data_atom in needed_data:
                             if data_atom.startswith("have_image"):
                                 objective, mode = data_atom.split()[1:]
                                 if f"visible_from {objective} {to_w}" in atoms:
                                      is_image_target = True
                                      break
                        if is_image_target:
                             return action # Navigating to image location

                        is_cal_target = False
                        for on_board_parts in get_atoms_with_predicate(atoms, "on_board"):
                           if len(on_board_parts) == 2:
                                camera, r = on_board_parts
                                if r == rover and f"calibrated {camera} {rover}" not in atoms:
                                     cal_target = get_calibration_target(atoms, camera)
                                     if cal_target and f"visible_from {cal_target} {to_w}" in atoms:
                                          is_cal_target = True
                                          break
                        if is_cal_target:
                             return action # Navigating to calibration location


                     if to_w in communication_locations and (holds_needed_sample_data or holds_needed_image_data):
                         return action # Navigating to communication location for rover with data


        # 6. Fallback: Prioritize any applicable navigate action, then any other action
        navigate_actions = [action for action in actions if action.startswith("navigate ")]
        if navigate_actions:
             return navigate_actions[0]

        # If no navigate and no prioritized action, take any action
        if actions:
            return actions[0] # Take the first applicable action

        # Should ideally not be reached if problem is solvable and not yet at goal
        # but return None or handle appropriately if no actions are applicable
        return random.choice(actions) # Fallback random choice

