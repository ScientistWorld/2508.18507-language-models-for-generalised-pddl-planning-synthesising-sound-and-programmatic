(define (problem ferry-test-02)
  (:domain ferry)
  (:objects
    c0 c1 c2 c3 c4 c5 - car
    l0 l1 l2 l3 l4 - location
  )
  (:init (at-ferry l0) (at-car c0 l2) (at-car c1 l4) (at-car c2 l3) (at-car c3 l1) (at-car c4 l1) (at-car c5 l4))
  (:goal (and (at-car c0 l1) (at-car c1 l3) (at-car c2 l1) (at-car c3 l3) (at-car c4 l3) (at-car c5 l3)))
)
