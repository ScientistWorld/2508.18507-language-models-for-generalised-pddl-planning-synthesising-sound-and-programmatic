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


class GripperPolicy(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)

        ###### These variables are given in TaskHelper, no need to compute them ######
        self._init_atoms: Atoms
        self._init_values: Values
        self._goal_atoms: Atoms
        ##############################################################################

        self.max_capacity = 0
        for fluent, value in self._init_values:
            if "gripper-capacity" in fluent:
                self.max_capacity += value

    def select(self, state: State, actions: list[str]) -> str:
        """A policy for the Numeric Gripper domain.

        Args:
            state (State): the current state of the world.
            actions (list[str]): the actions applicable to the current state.

        Returns:
            tuple[str, tuple[str]]: a selected action represented by a tuple of the action name
                and a tuple of the action arguments.
        """
        ###################### These lines must remain unchanged #####################
        atoms = self.get_atoms(state.atoms)  # Atoms
        values = self.get_values(state.values)  # Values
        unachieved_goals = self.get_unachieved_goals(state)  # Atoms
        ##############################################################################

        # An atom has the form "predicate arg1 ... argn". There are not brackets in constrast to PDDL.
        # A function has the form "function arg1 ... argn" and a float value.
        # An action has the form "action arg1 ... argn".
        # For example, the atom (at ball room) is represented as "at ball room".
        # For example, the action (pick ball room gripper) is represented as "pick ball room gripper".

        in_room_a = f"at-robby rooma" in atoms
        unachieved_goal_balls = set()
        for atom in unachieved_goals:
            if "at" in atom:
                # "at ball room"
                _, ball, room = atom.split()
                unachieved_goal_balls.add(ball)

        pick_actions = [action for action in actions if "pick" in action]
        drop_actions = [action for action in actions if "drop" in action]

        if in_room_a and len(pick_actions) > 0:
            for action in pick_actions:
                # "pick ball room gripper"
                _, ball, room, gripper = action.split()
                if ball in unachieved_goal_balls:
                    return action
            return random.choice(pick_actions)
        elif in_room_a:
            return "move rooma roomb"
        elif len(drop_actions) > 0:
            for action in drop_actions:
                # "drop ball room gripper"
                _, ball, room, gripper = action.split()
                if ball in unachieved_goal_balls:
                    return action
            return random.choice(drop_actions)
        else:
            return "move roomb rooma"
