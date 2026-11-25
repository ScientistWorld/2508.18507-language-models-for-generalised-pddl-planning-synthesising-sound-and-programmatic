"""Admissible plan-length lower bounds for the IPC-style plan-quality score.

``plan_quality`` of a run = mean over the experiment's problems of
``q = LB / len(plan)`` for a solved problem and 0 otherwise, where LB is a lower
bound on the length of *any* valid plan, computed here from the PDDL problem
alone (so it is fixed by the evaluator and needs no reference planner). A plan
can only reach q = 1 if it is provably optimal; random-walk-like plans that
reach the goal after thousands of steps get q close to 0.

Each bound counts actions of distinct action schemas that every plan must
contain, so their sum never exceeds the optimal plan length.
"""
from __future__ import annotations


def ferry_lower_bound(init: set, goals: list) -> int:
    """board+debark per misplaced car (debark only if already on board), plus one
    sail into every location the ferry must visit other than its current one."""
    ferry_at = next((a[1] for a in init if a[0] == "at-ferry"), None)
    car_at = {a[1]: a[2] for a in init if a[0] == "at"}
    on_board = {a[1] for a in init if a[0] == "on"}
    bound, visit = 0, set()
    for g in goals:
        if g[0] != "at" or len(g) != 3:
            continue
        car, dest = g[1], g[2]
        if car in on_board:
            bound += 1
            visit.add(dest)
        elif car_at.get(car) != dest:
            bound += 2
            visit.update({car_at.get(car), dest})
    visit.discard(ferry_at)
    visit.discard(None)
    return bound + len(visit)


def rovers_lower_bound(init: set, goals: list) -> int:
    """communicate per unachieved goal + sample per soil/rock waypoint not yet held
    + take_image per image not yet held + calibrations beyond those already held
    + drops beyond the empty stores + one navigate into every sample waypoint that
    no rover occupies."""
    unachieved = [g for g in goals if g not in init]
    have_soil = {a[2] for a in init if a[0] == "have_soil_analysis"}
    have_rock = {a[2] for a in init if a[0] == "have_rock_analysis"}
    have_image = {(a[2], a[3]) for a in init if a[0] == "have_image"}
    soil = {g[1] for g in unachieved if g[0] == "communicated_soil_data" and g[1] not in have_soil}
    rock = {g[1] for g in unachieved if g[0] == "communicated_rock_data" and g[1] not in have_rock}
    images = {(g[1], g[2]) for g in unachieved if g[0] == "communicated_image_data" and (g[1], g[2]) not in have_image}
    calibrated = sum(1 for a in init if a[0] == "calibrated")
    empty_stores = sum(1 for a in init if a[0] == "empty")
    occupied = {a[2] for a in init if a[0] == "at" and len(a) == 3}
    samples = len(soil) + len(rock)
    return (len(unachieved) + samples + len(images) + max(0, len(images) - calibrated)
            + max(0, samples - empty_stores) + len((soil | rock) - occupied))


BOUNDS = {"ferry": ferry_lower_bound, "rovers": rovers_lower_bound}


def lower_bound(domain_folder: str, init: set, goals: list) -> int:
    fn = BOUNDS.get(domain_folder)
    unachieved = sum(1 for g in goals if g not in init)
    return fn(init, goals) if fn else unachieved


def quality(bound: int, plan_length: int) -> float:
    if plan_length <= 0:
        return 1.0
    return min(1.0, bound / plan_length)
