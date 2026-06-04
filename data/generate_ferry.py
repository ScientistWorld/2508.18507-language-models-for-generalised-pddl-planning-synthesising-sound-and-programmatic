from __future__ import annotations

from pathlib import Path
import random


DOMAIN = """(define (domain ferry)
  (:requirements :strips :typing)
  (:types car location)
  (:predicates
    (at-ferry ?l - location)
    (at-car ?c - car ?l - location)
    (on ?c - car)
  )
  (:action sail
    :parameters (?from - location ?to - location)
    :precondition (and (at-ferry ?from))
    :effect (and (not (at-ferry ?from)) (at-ferry ?to))
  )
  (:action board
    :parameters (?c - car ?l - location)
    :precondition (and (at-ferry ?l) (at-car ?c ?l))
    :effect (and (not (at-car ?c ?l)) (on ?c))
  )
  (:action debark
    :parameters (?c - car ?l - location)
    :precondition (and (at-ferry ?l) (on ?c))
    :effect (and (not (on ?c)) (at-car ?c ?l))
  )
)
"""

SYMBOLIC_DOMAIN = """(define (domain d1)
  (:requirements :strips :typing)
  (:types t1 t2)
  (:predicates
    (p1 ?x - t2)
    (p2 ?x - t1 ?y - t2)
    (p3 ?x - t1)
  )
  (:action a1
    :parameters (?from - t2 ?to - t2)
    :precondition (and (p1 ?from))
    :effect (and (not (p1 ?from)) (p1 ?to))
  )
  (:action a2
    :parameters (?c - t1 ?l - t2)
    :precondition (and (p1 ?l) (p2 ?c ?l))
    :effect (and (not (p2 ?c ?l)) (p3 ?c))
  )
  (:action a3
    :parameters (?c - t1 ?l - t2)
    :precondition (and (p1 ?l) (p3 ?c))
    :effect (and (not (p3 ?c)) (p2 ?c ?l))
  )
)
"""


def problem_text(name: str, n_cars: int, n_locations: int, seed: int) -> str:
    rng = random.Random(seed)
    locations = [f"l{i}" for i in range(n_locations)]
    cars = [f"c{i}" for i in range(n_cars)]
    init = ["(at-ferry l0)"]
    goals = []
    for car in cars:
        start = rng.choice(locations)
        goal = rng.choice([loc for loc in locations if loc != start])
        init.append(f"(at-car {car} {start})")
        goals.append(f"(at-car {car} {goal})")
    return f"""(define (problem {name})
  (:domain ferry)
  (:objects
    {' '.join(cars)} - car
    {' '.join(locations)} - location
  )
  (:init {' '.join(init)})
  (:goal (and {' '.join(goals)}))
)
"""


def symbolic_problem_text(name: str, n_cars: int, n_locations: int, seed: int) -> str:
    rng = random.Random(seed)
    locations = [f"o_l{i}" for i in range(n_locations)]
    cars = [f"o_c{i}" for i in range(n_cars)]
    init = ["(p1 o_l0)"]
    goals = []
    for car in cars:
        start = rng.choice(locations)
        goal = rng.choice([loc for loc in locations if loc != start])
        init.append(f"(p2 {car} {start})")
        goals.append(f"(p2 {car} {goal})")
    return f"""(define (problem {name})
  (:domain d1)
  (:objects
    {' '.join(cars)} - t1
    {' '.join(locations)} - t2
  )
  (:init {' '.join(init)})
  (:goal (and {' '.join(goals)}))
)
"""


def main() -> None:
    specs = {
        "train": [(2, 3), (3, 3), (3, 4), (4, 4)],
        "test": [(4, 4), (5, 5), (6, 5), (7, 6), (8, 6), (9, 7), (10, 7), (12, 8)],
    }
    for root_name, domain_text, problem_fn in [
        ("ferry", DOMAIN, problem_text),
        ("ferry_symbolic", SYMBOLIC_DOMAIN, symbolic_problem_text),
    ]:
        root = Path("data") / root_name
        for split in ["train", "test"]:
            (root / split).mkdir(parents=True, exist_ok=True)
        (root / "domain.pddl").write_text(domain_text)
        for split, entries in specs.items():
            for i, (cars, locs) in enumerate(entries):
                name = f"{root_name}-{split}-{i:02d}"
                seed = 1000 + i + (0 if split == "train" else 100)
                (root / split / f"{name}.pddl").write_text(problem_fn(name, cars, locs, seed))


if __name__ == "__main__":
    main()
