### LLM time = 163.99394011497498

# Standard imports
from collections import deque
import sys

# numplan specific imports
from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task

# Type hints
Atoms = set[str]  # "predicate arg1 ... argn"
Values = set[tuple[str, float]]  # "function arg1 ... argn", value

class H(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)

        # Access initial state facts for precomputation
        initial_atoms = self._init_atoms

        self.waypoint_graph = {}
        self.all_wps = set()
        self.lander_wps = set()
        self.comm_wps = set()
        self.initial_soil_wps = set()
        self.initial_rock_wps = set()
        self.visible_from_o = {} # {objective: set of wps visible from it}
        self.cal_target = {} # {camera: target_objective}
        self.visible_from_t = {} # {target_objective: set of wps visible from it}
        self.supports_mode = {} # {camera: set of modes}

        # Collect initial state information
        for atom in initial_atoms:
            parts = atom.split()
            pred = parts[0]
            args = parts[1:]

            # Collect all potential waypoints by looking at arguments of relevant predicates
            waypoint_args = []
            if pred == "at" and len(args) >= 2: waypoint_args.append(args[1])
            elif pred == "at_lander" and len(args) >= 2: waypoint_args.append(args[1])
            elif pred == "can_traverse" and len(args) >= 3:
                # can_traverse rover wp1 wp2
                waypoint_args.extend([args[1], args[2]])
            elif pred == "visible" and len(args) >= 2: waypoint_args.extend(args)
            elif pred in {"at_soil_sample", "at_rock_sample"} and len(args) >= 1: waypoint_args.append(args[0])
            elif pred == "visible_from" and len(args) >= 2: waypoint_args.append(args[1]) # The waypoint is the second arg

            self.all_wps.update(waypoint_args)

            # Build waypoint graph (undirected from visible)
            if pred == "visible" and len(args) >= 2:
                wp1, wp2 = args[0], args[1]
                self.waypoint_graph.setdefault(wp1, set()).add(wp2)
                self.waypoint_graph.setdefault(wp2, set()).add(wp1)

            # Collect specific initial facts
            if pred == "at_lander" and len(args) >= 2:
                self.lander_wps.add(args[1])
            elif pred == "at_soil_sample" and len(args) >= 1:
                self.initial_soil_wps.add(args[0])
            elif pred == "at_rock_sample" and len(args) >= 1:
                self.initial_rock_wps.add(args[0])
            elif pred == "visible_from" and len(args) >= 2:
                 obj, wp = args[0], args[1]
                 self.visible_from_o.setdefault(obj, set()).add(wp)
            elif pred == "calibration_target" and len(args) >= 2:
                 cam, target = args[0], args[1]
                 self.cal_target[cam] = target
            elif pred == "supports" and len(args) >= 2:
                 cam, mode = args[0], args[1]
                 self.supports_mode.setdefault(cam, set()).add(mode)

        # Ensure all collected waypoints are keys in the graph even if isolated
        for wp in self.all_wps:
             self.waypoint_graph.setdefault(wp, set())

        # Identify communication waypoints (visible from any lander waypoint)
        # A waypoint is a comm_wp if it is visible from a lander location OR it is a lander location itself.
        for lander_wp in self.lander_wps:
            if lander_wp in self.waypoint_graph:
                self.comm_wps.update(self.waypoint_graph[lander_wp])
            self.comm_wps.add(lander_wp) # Lander location itself is a potential comm spot

        # Populate visible_from_t based on collected cal_target and visible_from_o
        cal_targets_set = set(self.cal_target.values())
        for obj, wps in self.visible_from_o.items():
             if obj in cal_targets_set:
                  self.visible_from_t[obj] = wps

        # Compute all-pairs shortest paths using BFS
        self.dist = {}
        large_finite = sys.maxsize # Use sys.maxsize for unreachable distances

        for start_wp in self.all_wps:
            self.dist[start_wp] = {}
            q = deque([(start_wp, 0)])
            visited = {start_wp: 0}
            
            while q:
                current_wp, d = q.popleft()
                self.dist[start_wp][current_wp] = d

                if current_wp in self.waypoint_graph:
                    for neighbor in self.waypoint_graph.get(current_wp, set()):
                        if neighbor not in visited:
                            visited[neighbor] = d + 1
                            q.append((neighbor, d + 1))

            # Fill in unreachable waypoints with large_finite
            for other_wp in self.all_wps:
                 if other_wp not in self.dist[start_wp]:
                      self.dist[start_wp][other_wp] = large_finite


    def evaluate(self, state: State) -> float:
        """A heuristic for the Rover domain.

        Estimates the remaining cost to reach the goal by summing up contributions
        for each unachieved goal predicate. The cost for each goal includes
        estimated actions (sampling/imaging, communication) and estimated travel
        costs based on shortest paths in the waypoint graph.

        Args:
            state (State): the current state of the world.

        Returns:
            float: a heuristic value for the current state.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        # values = self.get_values(state.values)  # Values # Not used in this heuristic
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        h = 0
        large_finite = sys.maxsize # Use sys.maxsize for unreachable distances

        # Get current rover locations
        rover_locations = {}
        for atom in atoms:
            parts = atom.split()
            if parts[0] == "at" and len(parts) >= 3:
                # Atom is "at rover_name waypoint_name"
                rover_locations[parts[1]] = parts[2]

        for goal in unachieved_goals:
            parts = goal.split()
            if not parts: continue # Skip empty goal strings

            pred = parts[0]

            if pred == "communicated_soil_data" and len(parts) >= 2:
                W = parts[1]
                
                # Check if any rover currently has the required soil sample data
                needs_sample = True
                for rover in rover_locations:
                    if f"have_soil_analysis {rover} {W}" in atoms:
                        needs_sample = False
                        break

                # Base cost: 1 action for communication
                cost = 1

                if needs_sample:
                    # Additional cost: 1 action for sampling
                    cost += 1
                    # Travel cost estimate: Minimum distance from the sample location W to any communication waypoint.
                    # This ignores the travel cost from the current rover location to W.
                    min_dist_w_to_comm = large_finite
                    if W in self.dist: # Ensure W is a known waypoint from initial state
                        min_dist_w_to_comm = min((self.dist[W].get(comm_wp, large_finite) for comm_wp in self.comm_wps) if self.comm_wps else [large_finite], default=large_finite)
                    
                    # Add the travel cost if reachable, otherwise add 0 (to keep heuristic finite)
                    if min_dist_w_to_comm != large_finite:
                        cost += min_dist_w_to_comm

                else: # A rover already has the soil analysis data
                    # Travel cost estimate: Minimum distance from the location of a rover having the sample to any communication waypoint.
                    min_travel_rover_to_comm = large_finite
                    for rover_with_sample in [R for R in rover_locations if f"have_soil_analysis {R} {W}" in atoms]:
                         wp_r = rover_locations[rover_with_sample]
                         if wp_r in self.dist: # Ensure rover's location is a known waypoint
                            min_travel_rover_to_comm = min(min_travel_rover_to_comm, min((self.dist[wp_r].get(comm_wp, large_finite) for comm_wp in self.comm_wps) if self.comm_wps else [large_finite], default=large_finite))

                    if min_travel_rover_to_comm != large_finite:
                         cost += min_travel_rover_to_comm

                h += cost

            elif pred == "communicated_rock_data" and len(parts) >= 2:
                W = parts[1]

                # Check if any rover currently has the required rock sample data
                needs_sample = True
                for rover in rover_locations:
                    if f"have_rock_analysis {rover} {W}" in atoms:
                        needs_sample = False
                        break

                # Base cost: 1 action for communication
                cost = 1

                if needs_sample:
                    # Additional cost: 1 action for sampling
                    cost += 1
                    # Travel cost estimate: Minimum distance from the sample location W to any communication waypoint.
                    min_dist_w_to_comm = large_finite
                    if W in self.dist: # Ensure W is a known waypoint from initial state
                         min_dist_w_to_comm = min((self.dist[W].get(comm_wp, large_finite) for comm_wp in self.comm_wps) if self.comm_wps else [large_finite], default=large_finite)

                    if min_dist_w_to_comm != large_finite:
                         cost += min_dist_w_to_comm
                    # Ignore travel cost from current rover location to W

                else: # A rover already has the rock analysis data
                    # Travel cost estimate: Minimum distance from the location of a rover having the sample to any communication waypoint.
                    min_travel_rover_to_comm = large_finite
                    for rover_with_sample in [R for R in rover_locations if f"have_rock_analysis {R} {W}" in atoms]:
                         wp_r = rover_locations[rover_with_sample]
                         if wp_r in self.dist: # Ensure rover's location is a known waypoint
                            min_travel_rover_to_comm = min(min_travel_rover_to_comm, min((self.dist[wp_r].get(comm_wp, large_finite) for comm_wp in self.comm_wps) if self.comm_wps else [large_finite], default=large_finite))

                    if min_travel_rover_to_comm != large_finite:
                         cost += min_travel_rover_to_comm

                h += cost

            elif pred == "communicated_image_data" and len(parts) >= 3:
                O = parts[1]
                M = parts[2]

                # Check if any rover currently has the required image data
                needs_imaging = True
                for rover in rover_locations:
                    if f"have_image {rover} {O} {M}" in atoms:
                        needs_imaging = False
                        break

                # Base cost: 1 action for communication
                cost = 1

                if needs_imaging:
                    # Additional cost: 2 actions (calibrate + take_image)
                    cost += 2
                    
                    # Travel cost estimate 1: Minimum distance from any waypoint visible from O (potential image spot)
                    # to any communication waypoint.
                    min_dist_image_spot_to_comm = large_finite
                    if O in self.visible_from_o:
                        for p in self.visible_from_o.get(O, set()):
                             if p in self.dist: # Ensure P is a known waypoint
                                min_dist_p = min((self.dist[p].get(comm_wp, large_finite) for comm_wp in self.comm_wps) if self.comm_wps else [large_finite], default=large_finite)
                                min_dist_image_spot_to_comm = min(min_dist_image_spot_to_comm, min_dist_p)

                    if min_dist_image_spot_to_comm != large_finite:
                         cost += min_dist_image_spot_to_comm

                    # Travel cost estimate 2: Minimum distance from any waypoint visible from any calibration target
                    # (for a camera supporting mode M) to any communication waypoint.
                    min_dist_cal_spot_to_comm = large_finite
                    suitable_cal_wps = set()
                    for cam in self.cal_target:
                         # Find cameras that support mode M
                         if cam in self.supports_mode and M in self.supports_mode[cam]:
                              target = self.cal_target.get(cam)
                              # Find waypoints visible from that target
                              if target and target in self.visible_from_t:
                                   suitable_cal_wps.update(self.visible_from_t[target])

                    if suitable_cal_wps:
                         for w_cal in suitable_cal_wps:
                              if w_cal in self.dist: # Ensure W_cal is a known waypoint
                                   min_dist_wcal = min((self.dist[w_cal].get(comm_wp, large_finite) for comm_wp in self.comm_wps) if self.comm_wps else [large_finite], default=large_finite)
                                   min_dist_cal_spot_to_comm = min(min_dist_cal_spot_to_comm, min_dist_wcal)

                    if min_dist_cal_spot_to_comm != large_finite:
                         cost += min_dist_cal_spot_to_comm

                    # Note: This heuristic simplifies travel by summing minimum distances
                    # from required locations (image spot, cal spot) to a comm spot,
                    # ignoring the rover's current location and sequential nature of visits.
                    # It also ignores the travel cost from the current rover location to P and W_cal.

                else: # A rover already has the image data
                    # Travel cost estimate: Minimum distance from the location of a rover having the image to any communication waypoint.
                    min_travel_rover_to_comm = large_finite
                    for rover_with_image in [R for R in rover_locations if f"have_image {R} {O} {M}" in atoms]:
                         wp_r = rover_locations[rover_with_image]
                         if wp_r in self.dist: # Ensure rover's location is a known waypoint
                            min_travel_rover_to_comm = min(min_travel_rover_to_comm, min((self.dist[wp_r].get(comm_wp, large_finite) for comm_wp in self.comm_wps) if self.comm_wps else [large_finite], default=large_finite))

                    if min_travel_rover_to_comm != large_finite:
                         cost += min_travel_rover_to_comm
                
                h += cost

        # Ensure the heuristic value is finite and non-negative.
        # Adding 0 when distance is large_finite (unreachable) ensures finiteness.
        # The minimum possible value is 0 (when all goals are achieved).
        return float(h)
