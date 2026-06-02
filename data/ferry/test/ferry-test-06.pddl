(define (problem ferry-test-06)
  (:domain ferry)
  (:objects
    c0 c1 c2 c3 c4 c5 c6 c7 c8 c9 - car
    l0 l1 l2 l3 l4 l5 l6 - location
  )
  (:init (at-ferry l0) (at-car c0 l3) (at-car c1 l2) (at-car c2 l6) (at-car c3 l1) (at-car c4 l0) (at-car c5 l0) (at-car c6 l1) (at-car c7 l0) (at-car c8 l1) (at-car c9 l3))
  (:goal (and (at-car c0 l4) (at-car c1 l0) (at-car c2 l3) (at-car c3 l5) (at-car c4 l2) (at-car c5 l1) (at-car c6 l3) (at-car c7 l1) (at-car c8 l5) (at-car c9 l4)))
)
