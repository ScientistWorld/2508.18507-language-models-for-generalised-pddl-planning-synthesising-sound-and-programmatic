(define (problem ferry-test-07)
  (:domain ferry)
  (:objects
    c0 c1 c2 c3 c4 c5 c6 c7 c8 c9 c10 c11 - car
    l0 l1 l2 l3 l4 l5 l6 l7 - location
  )
  (:init (at-ferry l0) (at-car c0 l2) (at-car c1 l5) (at-car c2 l2) (at-car c3 l1) (at-car c4 l5) (at-car c5 l6) (at-car c6 l2) (at-car c7 l4) (at-car c8 l2) (at-car c9 l7) (at-car c10 l6) (at-car c11 l1))
  (:goal (and (at-car c0 l4) (at-car c1 l6) (at-car c2 l4) (at-car c3 l0) (at-car c4 l2) (at-car c5 l5) (at-car c6 l6) (at-car c7 l7) (at-car c8 l6) (at-car c9 l6) (at-car c10 l1) (at-car c11 l3)))
)
