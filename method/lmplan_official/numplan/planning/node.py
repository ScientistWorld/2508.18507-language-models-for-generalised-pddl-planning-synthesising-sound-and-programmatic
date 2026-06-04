from dataclasses import dataclass
from typing import Optional

from _numplan.planning import Node as SearchNode
from numplan.planning.state import State

__all__ = ["SearchNode"]


@dataclass
class SearchNode:
    state: State
    achieving_action: Optional[str]
    s_id: int
    parent_s_id: Optional[int]
    g: int
