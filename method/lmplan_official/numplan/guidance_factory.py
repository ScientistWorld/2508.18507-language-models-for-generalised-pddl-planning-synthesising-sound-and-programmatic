import os
from typing import Optional

from numplan.heuristics.blind_heuristic import BlindHeuristic
from numplan.heuristics.domain_specific.gripper_heuristic import GripperHeuristic
from numplan.heuristics.goal_count import GoalCount
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.task import Task
from numplan.policies.domain_specific.gripper_policy import GripperPolicy
from numplan.policies.policy import Policy


def get_heuristic(task: Task, heuristic_name: str) -> Heuristic:
    match heuristic_name:
        case None:
            return None
        case "blind":
            return BlindHeuristic(task)
        case "gc" | "md":
            return GoalCount(task)
        case "gripper":
            return GripperHeuristic(task)
        case _:
            if not os.path.exists(heuristic_name):
                raise ValueError(f"Unknown heuristic or path to heuristic does not exist: {heuristic_name}")

            namespace = {}
            with open(heuristic_name) as f:
                exec(f.read(), namespace)

            H = namespace["H"]
            return H(task)


def get_policy(task: Task, policy_name: Optional[str]) -> Policy:
    match policy_name:
        case None:
            return None
        case "gripper":
            return GripperPolicy(task)
        case _:
            if not os.path.exists(policy_name):
                raise ValueError(f"Unknown policy or path to policy does not exist: {policy_name}")

            namespace = {}
            with open(policy_name) as f:
                exec(f.read(), namespace)

            P = namespace["P"]
            return P(task)
