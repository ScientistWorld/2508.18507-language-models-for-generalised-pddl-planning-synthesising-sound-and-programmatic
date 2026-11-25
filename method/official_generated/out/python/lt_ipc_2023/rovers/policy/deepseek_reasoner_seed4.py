### LLM time = 446.61582827568054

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
        self._init_values: Values
        self._goal_atoms: Atoms
        self.lander_waypoint = None
        for atom in self._init_atoms:
            if atom.startswith("at_lander "):
                self.lander_waypoint = atom.split()[2]
                break

    def select(self, state: State, actions: list[str]) -> str:
        atoms = self.get_atoms(state.atoms)
        unachieved_goals = self.get_unachieved_goals(state)

        soil_goals = {g.split()[2] for g in unachieved_goals if g.startswith("communicated_soil_data ")}
        rock_goals = {g.split()[2] for g in unachieved_goals if g.startswith("communicated_rock_data ")}
        image_goals = {(g.split()[2], g.split()[3]) for g in unachieved_goals if g.startswith("communicated_image_data ")}

        for action in actions:
            parts = action.split()
            if parts[0] == 'communicate_soil_data' and parts[3] in soil_goals:
                return action
            elif parts[0] == 'communicated_rock_data' and parts[3] in rock_goals:
                return action
            elif parts[0] == 'communicate_image_data' and (parts[3], parts[4]) in image_goals:
                return action

        for action in actions:
            parts = action.split()
            if parts[0] == 'sample_soil' and parts[3] in soil_goals:
                rover = parts[1]
                wp = parts[3]
                if f"have_soil_analysis {rover} {wp}" not in atoms:
                    return action
            elif parts[0] == 'sample_rock' and parts[3] in rock_goals:
                rover = parts[1]
                wp = parts[3]
                if f"have_rock_analysis {rover} {wp}" not in atoms:
                    return action

        for action in actions:
            parts = action.split()
            if parts[0] == 'take_image':
                o, m = parts[3], parts[5]
                if (o, m) in image_goals and f"have_image {parts[1]} {o} {m}" not in atoms:
                    return action

        for action in actions:
            parts = action.split()
            if parts[0] == 'calibrate':
                camera = parts[2]
                supported_modes = {m for atom in atoms if atom.startswith(f"supports {camera} ") for m in atom.split()[2:]}
                if any(m in supported_modes for (_, m) in image_goals):
                    return action

        target_waypoints = set()
        target_waypoints.update(soil_goals)
        target_waypoints.update(rock_goals)
        for (o, _) in image_goals:
            target_waypoints.update(wp.split()[2] for wp in atoms if wp.startswith(f"visible_from {o} "))
        if self.lander_waypoint:
            target_waypoints.update(wp.split()[1] for wp in atoms if wp.startswith(f"visible {self.lander_waypoint} "))
            target_waypoints.update(wp.split()[2] for wp in atoms if wp.startswith("visible ") and wp.split()[2] == self.lander_waypoint)

        navigate_actions = []
        for action in actions:
            parts = action.split()
            if parts[0] == 'navigate' and parts[3] in target_waypoints:
                navigate_actions.append(action)
        if navigate_actions:
            return random.choice(navigate_actions)

        navigate_all = [a for a in actions if a.startswith('navigate')]
        return random.choice(navigate_all) if navigate_all else random.choice(actions)
