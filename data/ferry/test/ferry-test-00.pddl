(define (problem ferry-test-00)
  (:domain ferry)
  (:objects
    c0 c1 c2 c3 - car
    l0 l1 l2 l3 - location
  )
  (:init (at-ferry l0) (at-car c0 l0) (at-car c1 l1) (at-car c2 l1) (at-car c3 l3))
  (:goal (and (at-car c0 l3) (at-car c1 l3) (at-car c2 l0) (at-car c3 l0)))
)
