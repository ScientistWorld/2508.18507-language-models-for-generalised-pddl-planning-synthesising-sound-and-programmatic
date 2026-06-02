(define (problem ferry-train-02)
  (:domain ferry)
  (:objects
    c0 c1 c2 - car
    l0 l1 l2 l3 - location
  )
  (:init (at-ferry l0) (at-car c0 l3) (at-car c1 l1) (at-car c2 l2))
  (:goal (and (at-car c0 l0) (at-car c1 l0) (at-car c2 l1)))
)
