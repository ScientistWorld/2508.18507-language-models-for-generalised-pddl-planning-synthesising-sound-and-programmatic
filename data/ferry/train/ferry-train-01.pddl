(define (problem ferry-train-01)
  (:domain ferry)
  (:objects
    c0 c1 c2 - car
    l0 l1 l2 - location
  )
  (:init (at-ferry l0) (at-car c0 l0) (at-car c1 l0) (at-car c2 l0))
  (:goal (and (at-car c0 l1) (at-car c1 l2) (at-car c2 l2)))
)
