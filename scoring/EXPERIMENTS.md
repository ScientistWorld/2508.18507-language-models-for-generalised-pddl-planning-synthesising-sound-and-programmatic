# Experiment Overview

## official_ferry_ipc_subset
Ferry is a domain where reusable domain-level solver behaviour can generalise from tiny training problems to instances with hundreds of objects, far beyond what domain-independent search reaches within the budget. The experiment checks that a method keeps solving the large instances (tier p2) with sound plans. Strong methods are expected to sit at or near full coverage here; it guards against regressions rather than offering much room above the reference. Plan quality is reported but not ranked.

## official_rovers_ipc_subset
Rovers is a domain where the paper's approach falls short: its best configuration solves well under half of the domain's test problems, and plans returned by weak or wandering solvers can be orders of magnitude longer than necessary. The experiment asks how many held-out instances (small and medium) a method solves within the budget *and* how short its plans are, so that reaching the goal by aimless exploration does not count as much as genuine planning. There is substantial room above the reference on both coverage and plan quality.

Both experiments require every returned plan to be sound; one invalid plan fails the experiment.
