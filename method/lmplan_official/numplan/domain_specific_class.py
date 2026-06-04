from abc import abstractmethod
from typing import Iterable

from pddl.logic.functions import EqualTo, NumericFunction, NumericValue
from pddl.logic.predicates import Predicate

from numplan.planning.state import State
from numplan.planning.strings import to_value
from numplan.planning.task import Task

Objects = tuple[str]
AtomDict = dict[str, set[Objects]]
ValueDict = dict[str, dict[Objects, float]]


class TaskHelper:
    def __init__(self, task: Task):
        self._task = task
        self._obj_to_i = self._task.obj_to_i
        self._i_to_obj = self._task.i_to_obj

        statics = self._task.statics
        static_atoms = {self._task.i_to_pred[pred]: set() for pred in self._task.static_predicates}
        static_values = {self._task.i_to_func[func]: set() for func in self._task.static_functions}
        for s in statics:
            if isinstance(s, Predicate):
                predicate = s.name
                objects = tuple(term.name for term in s.terms)
                static_atoms[predicate].add(objects)
            else:
                assert isinstance(s, NumericFunction)
                function = s
                value = statics[s]
                assert isinstance(function, NumericFunction)
                objects = tuple(term.name for term in function.terms)
                static_values[function.name].add((objects, value))
        self._static_atoms = static_atoms
        self._static_values = static_values

        self._init_state = task.get_init_state()
        # self._init_atoms = self.atoms_dict(self._init_state.atoms)
        # self._init_values = self.values_dict(self._init_state.values)
        self._init_atoms = self.get_atoms(self._init_state.atoms)
        self._init_values = self.get_values(self._init_state.values)
        self._goal_atoms = self.get_atoms(self._task.goal.pos_goals)
        self._numeric_goals = task.problem.goal

    def get_atoms(self, atoms: Iterable[int]):
        ret = []
        for predicate, args in self.atoms_dict(atoms).items():
            for arg in args:
                ret.append(" ".join([predicate] + list(arg)))
        return set(ret)

    def get_values(self, values: list[float]):
        ret = []
        for function, args in self.values_dict(values).items():
            for arg, value in args.items():
                ret.append((" ".join([function] + list(arg)), value))
        return set(ret)

    def get_unachieved_goals(self, state: State):
        return self.get_atoms(self._task.goal.pos_goals - state.atoms)

    def process_objects(self, objects: Iterable[int]) -> Objects:
        objects = tuple(self._i_to_obj[obj] for obj in objects)
        return objects

    def atoms_dict(self, atoms: Iterable[int]) -> AtomDict:
        atoms_dict = {predicate_name: set() for predicate_name in self._task.pred_to_i}
        for fact in atoms:
            fact = self._task.atom_packer.unpack(fact)

            predicate = self._task.i_to_pred[fact[0]]
            objects = self.process_objects(fact[1])

            atoms_dict[predicate].add(objects)
        # combine with static atoms
        for predicate, objects in self._static_atoms.items():
            atoms_dict[predicate] = atoms_dict[predicate].union(objects)
        return atoms_dict

    def values_dict(self, values: list[float]) -> ValueDict:
        values_dict = {function_name: {} for function_name in self._task.func_to_i}
        for func, i in self._task.fluent_index_map_pyt.items():

            function = self._task.i_to_func[func[0]]
            objects = self.process_objects(func[1])
            value = values[i]

            values_dict[function][objects] = value
        # combine with static values
        for function, items in self._static_values.items():
            for objects, value in items:
                values_dict[function][objects] = value
        return values_dict

    def get_unachieved_pos_goals(self, state: State) -> AtomDict:
        unachieved_pos_goals_dict = self.atoms_dict(self._task.goal.pos_goals - state.atoms)
        return unachieved_pos_goals_dict

    def get_unachieved_neg_goals(self, state: State) -> AtomDict:
        unachieved_neg_goals_dict = self.atoms_dict(self._task.goal.neg_goals & state.atoms)
        return unachieved_neg_goals_dict

    def get_achieved_pos_goals(self, state: State) -> AtomDict:
        achieved_pos_goals_dict = self.atoms_dict(self._task.goal.pos_goals & state.atoms)
        return achieved_pos_goals_dict

    def get_achieved_neg_goals(self, state: State) -> AtomDict:
        achieved_neg_goals_dict = self.atoms_dict(self._task.goal.neg_goals - state.atoms)
        return achieved_neg_goals_dict

    @abstractmethod
    def evaluate(self, state: State) -> float:
        raise NotImplementedError
