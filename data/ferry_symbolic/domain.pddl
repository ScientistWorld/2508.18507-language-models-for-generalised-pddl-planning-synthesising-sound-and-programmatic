(define (domain d1)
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
