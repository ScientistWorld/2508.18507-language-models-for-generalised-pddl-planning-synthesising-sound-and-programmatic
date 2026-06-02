(define (problem ferry-test-01)
  (:domain ferry)
  (:objects
    c0 c1 c2 c3 c4 - car
    l0 l1 l2 l3 l4 - location
  )
  (:init (at-ferry l0) (at-car c0 l2) (at-car c1 l2) (at-car c2 l1) (at-car c3 l1) (at-car c4 l4))
  (:goal (and (at-car c0 l4) (at-car c1 l1) (at-car c2 l2) (at-car c3 l2) (at-car c4 l3)))
)
