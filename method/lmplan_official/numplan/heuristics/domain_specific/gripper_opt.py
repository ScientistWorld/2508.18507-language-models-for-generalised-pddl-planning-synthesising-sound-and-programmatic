from numplan.domain_specific_class import TaskHelper
from numplan.heuristics.heuristic import Heuristic
from numplan.planning.state import State
from numplan.planning.task import Task


class GripperHeuristic(TaskHelper, Heuristic):
    def __init__(self, task: Task):
        super().__init__(task)
        # Do NOT use or mention `task` variable in any methods

        """
        print(self._init_atoms)
        > {'at': {(12, 22), (3, 22), (14, 22), (5, 22), (16, 22), (7, 22), (18, 22), (9, 22), (0, 22), (11, 22), (2, 22), (13, 22), (15, 22), (6, 22), (4, 22), (17, 22), (8, 22), (19, 22), (10, 22), (1, 22)}, 'at-robby': {(22,)}, 'carry': set()}
        print(self._init_values)
        > {'gripper-capacity': {((21,), 1.0), ((20,), 1.0)}}
        """

        self.max_capacity = sum(v for _, v in self._init_values["gripper-capacity"])

    def evaluate(self, state: State) -> float:
        """
        # atoms_dict is a dictionary, where the key is the predicate name and the value is a set of tuples of object ids
        # e.g. usage : for ball_id, room_id in atoms_dict["at"]: ...
        print(atoms_dict)
        > {'at': {(12, 22), (3, 22), (14, 22), (5, 22), (16, 22), (7, 22), (18, 22), (9, 22), (0, 22), (11, 22), (2, 22), (13, 22), (15, 22), (6, 22), (4, 22), (17, 22), (8, 22), (19, 22), (10, 22), (1, 22)}, 'at-robby': {(22,)}, 'carry': set()}
        """
        atoms = self.atoms_dict(state.atoms)

        """
        # values_dict is a dictionary, where the key is the function name and the value is a set of tuples of object ids and their values
        # e.g. usage: for gripper_id, capacity in values_dict["gripper-capacity"]: ...
        print(values_dict)
        > {'gripper-capacity': {((21,), 1.0), ((20,), 1.0)}}
        """
        values = self.values_dict(state.values)

        """
        # unachieved_goals is a dictionary, where the key is the predicate name and the value is a set of tuples of object ids
        # e.g. usage: for ball_id, room_id in unachieved_goals["at"]: ...
        print(unachieved_goals)
        > {'at': {(7, 23), (18, 23), (0, 23), (11, 23), (9, 23), (2, 23), (13, 23), (15, 23), (6, 23), (17, 23), (4, 23), (8, 23), (19, 23), (10, 23), (1, 23), (12, 23), (3, 23), (14, 23), (5, 23), (16, 23)}, 'at-robby': set(), 'carry': set()}
        """

        unachieved_goals = self.get_unachieved_pos_goals(state)

        """
        # achieved_goals is a dictionary, where the key is the predicate name and the value is a set of tuples of object ids
        # e.g. usage: for ball_id, room_id in achieved_goals["at"]: ...
        print(achieved_goals)
        > {'at': set(), 'at-robby': set(), 'carry': set()}
        """
        achieved_goals = self.get_achieved_pos_goals(state)

        """
        # self._obj_to_i is a dictionary, where the key is the object name and the value is the object id
        # e.g. usage: for obj, i in self._obj_to_i.items(): ...
        print(self._obj_to_i)
        > {'b0000': 0, 'b0001': 1, 'b0002': 2, 'b0003': 3, 'b0004': 4, 'b0005': 5, 'b0006': 6, 'b0007': 7, 'b0008': 8, 'b0009': 9, 'b0010': 10, 'b0011': 11, 'b0012': 12, 'b0013': 13, 'b0014': 14, 'b0015': 15, 'b0016': 16, 'b0017': 17, 'b0018': 18, 'b0019': 19, 'g0': 20, 'g1': 21, 'rooma': 22, 'roomb': 23}
        """

        """
        # self._i_to_obj is a list of objects, where the index is the object id and the value is the object name
        # e.g. usage: for i, obj in enumerate(self._i_to_obj): ...
        print(self._i_to_obj)
        > ['b0000', 'b0001', 'b0002', 'b0003', 'b0004', 'b0005', 'b0006', 'b0007', 'b0008', 'b0009', 'b0010', 'b0011', 'b0012', 'b0013', 'b0014', 'b0015', 'b0016', 'b0017', 'b0018', 'b0019', 'g0', 'g1', 'rooma', 'roomb']
        """

        rooma = self._obj_to_i["rooma"]
        balls_carrying = len(atoms["carry"])
        balls_in_room_a = len([0 for ball, loc in atoms["at"] if loc == rooma])

        h = 2 * balls_in_room_a + balls_carrying + (2 * balls_in_room_a // self.max_capacity)

        return h
