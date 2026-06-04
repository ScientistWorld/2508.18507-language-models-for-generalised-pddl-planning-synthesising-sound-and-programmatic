(define (problem ferry_symbolic-test-02)
  (:domain d1)
  (:objects
    o_c0 o_c1 o_c2 o_c3 o_c4 o_c5 - t1
    o_l0 o_l1 o_l2 o_l3 o_l4 - t2
  )
  (:init (p1 o_l0) (p2 o_c0 o_l2) (p2 o_c1 o_l4) (p2 o_c2 o_l3) (p2 o_c3 o_l1) (p2 o_c4 o_l1) (p2 o_c5 o_l4))
  (:goal (and (p2 o_c0 o_l1) (p2 o_c1 o_l3) (p2 o_c2 o_l1) (p2 o_c3 o_l3) (p2 o_c4 o_l3) (p2 o_c5 o_l3)))
)
