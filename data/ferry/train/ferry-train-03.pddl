(define (problem ferry-train-03)
  (:domain ferry)
  (:objects
    c0 c1 c2 c3 - car
    l0 l1 l2 l3 - location
  )
  (:init (at-ferry l0) (at-car c0 l3) (at-car c1 l2) (at-car c2 l3) (at-car c3 l3))
  (:goal (and (at-car c0 l2) (at-car c1 l0) (at-car c2 l1) (at-car c3 l1)))
)
