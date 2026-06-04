from pddl.logic.terms import Term

from _numplan.planning import State as State
from numplan.planning.util import Instantiation


def pddl_terms_to_row(obj_to_i: dict[str, int], terms: list[Term]) -> Instantiation:
    return tuple(obj_to_i[t.name] for t in terms)


__all__ = ["pddl_terms_to_row", "State"]
