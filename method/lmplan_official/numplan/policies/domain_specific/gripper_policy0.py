import random
from typing import override

from numplan.domain_specific_class import TaskHelper
from numplan.planning.state import State
from numplan.planning.task import Task
from numplan.policies.policy import Policy

Atoms = tuple[str, set[tuple[str]]]
Values = tuple[str, dict[tuple[str], float]]


class GripperPolicy(TaskHelper, Policy):
    def __init__(self, task: Task):
        super().__init__(task)

        self._init_atoms: Atoms
        self._init_values: Values
        self.max_capacity = sum(v for _, v in self._init_values["gripper-capacity"].items())

    @override
    def select(self, state: State, actions: dict[str, set[tuple[str, ...]]]) -> tuple[str, tuple[str]]:
        """A policy for the Numeric Gripper domain.

        Args:
            state (State): the current state of the world.
            actions (dict[str, set[tuple[str, ...]]]): the actions applicable to the current state.
                The keys are the action names, and the values are sets of tuples representing all
                possible instantiations of the actions.

        Returns:
            tuple[str, tuple[str]]: a selected action represented by a tuple of the action name
                and a tuple of the action arguments.
        """
        ###### These lines must remain unchanged ######
        atoms = self.atoms_dict(state.atoms)  # Atoms
        values = self.values_dict(state.values)  # Values
        unachieved_goals = self.get_unachieved_pos_goals(state)  # Atoms
        achieved_goals = self.get_achieved_pos_goals(state)  # Atoms
        ###############################################

        in_room_a = ("rooma",) in atoms["at-robby"]
        goal_balls_and_rooms = unachieved_goals["at"]

        if in_room_a and len(actions["pick"]) > 0:
            for instantiation in actions["pick"]:
                if (instantiation[0], "roomb") in goal_balls_and_rooms:
                    return ("pick", instantiation)
            return ("pick", random.choice(list(actions["pick"])))
        elif in_room_a:
            return ("move", ("rooma", "roomb"))
        elif len(actions["drop"]) > 0:
            for instantiation in actions["drop"]:
                if (instantiation[0], "roomb") in goal_balls_and_rooms:
                    return ("drop", instantiation)
            return ("drop", random.choice(list(actions["drop"])))
        else:
            return ("move", ("roomb", "rooma"))
