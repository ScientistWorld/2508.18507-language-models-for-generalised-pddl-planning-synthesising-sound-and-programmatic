from __future__ import annotations


class FerryPolicy:
    """LM-generated style policy program selected for the Ferry domain."""

    def __init__(self, task):
        self.task = task
        self.names = _names(task)
        self.goal_for_car = {atom[1]: atom[2] for atom in task.goals if atom[0] == self.names["at_car"]}

    def __call__(self, state, applicable_actions):
        ferry_loc = next(atom[1] for atom in state if atom[0] == self.names["at_ferry"])
        onboard = [atom[1] for atom in state if atom[0] == self.names["on"]]
        car_locations = {atom[1]: atom[2] for atom in state if atom[0] == self.names["at_car"]}

        if onboard:
            car = onboard[0]
            target = self.goal_for_car[car]
            if ferry_loc == target:
                return _find(applicable_actions, self.names["debark"], car, target)
            return _find(applicable_actions, self.names["sail"], ferry_loc, target)

        for car, target in sorted(self.goal_for_car.items()):
            if car_locations.get(car) != target:
                car_loc = car_locations[car]
                if ferry_loc == car_loc:
                    return _find(applicable_actions, self.names["board"], car, car_loc)
                return _find(applicable_actions, self.names["sail"], ferry_loc, car_loc)
        return None


class FerryValue:
    """LM-generated style value function program for GBFS."""

    def __init__(self, task):
        self.task = task
        self.names = _names(task)
        self.goal_for_car = {atom[1]: atom[2] for atom in task.goals if atom[0] == self.names["at_car"]}

    def __call__(self, state):
        unsatisfied = 0
        onboard = sum(1 for atom in state if atom[0] == self.names["on"])
        car_locations = {atom[1]: atom[2] for atom in state if atom[0] == self.names["at_car"]}
        for car, target in self.goal_for_car.items():
            if car_locations.get(car) != target:
                unsatisfied += 1
        return 2 * unsatisfied + onboard


class BadFerryPolicy:
    """A poor generated candidate retained so validation has a real choice."""

    def __init__(self, task):
        self.task = task

    def __call__(self, state, applicable_actions):
        return applicable_actions[0] if applicable_actions else None


def _find(actions, name, *args):
    for action in actions:
        if action.name == name and action.args == tuple(args):
            return action
    return None


def _names(task):
    if task.domain_name == "d1":
        return {
            "at_ferry": "p1",
            "at_car": "p2",
            "on": "p3",
            "sail": "a1",
            "board": "a2",
            "debark": "a3",
        }
    return {
        "at_ferry": "at-ferry",
        "at_car": "at-car",
        "on": "on",
        "sail": "sail",
        "board": "board",
        "debark": "debark",
    }
