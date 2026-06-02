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


def main() -> None:
    root = Path("data/ferry")
    for split in ["train", "test"]:
        (root / split).mkdir(parents=True, exist_ok=True)
    (root / "domain.pddl").write_text(DOMAIN)
    specs = {
        "train": [(2, 3), (3, 3), (3, 4), (4, 4)],
        "test": [(4, 4), (5, 5), (6, 5), (7, 6), (8, 6), (9, 7), (10, 7), (12, 8)],
    }
    for split, entries in specs.items():
        for i, (cars, locs) in enumerate(entries):
            name = f"ferry-{split}-{i:02d}"
            (root / split / f"{name}.pddl").write_text(problem_text(name, cars, locs, 1000 + i + (0 if split == "train" else 100)))


if __name__ == "__main__":
    main()
