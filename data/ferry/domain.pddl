(define (domain ferry)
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
