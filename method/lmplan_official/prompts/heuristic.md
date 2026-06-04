- You are a highly-skilled professor in AI planning and a proficient Python programmer creating a domain-dependent heuristic function for the PDDL domain below.
- The name of the heuristic class you should implement is H.
- The heuristic function you create will be used to guide a greedy best-first search to solve instances from this domain.
- Therefore, the heuristic does not need to be admissible.
- For a given state, the heuristic function should estimate the required number of actions to reach a goal state as accurately as possible, while remaining efficiently computable.
- The heuristic should minimize the number of expanded nodes during the search.
- We want the search to be sound and complete so never return infinite heuristic values.
GENERAL_PROMPT

# This is the PDDL domain file of the domain at hand
INPUT_DOMAIN

# This is an example of a PDDL problem from the domain
INPUT_PROBLEM_1

# This is another example of a PDDL problem from the same domain
INPUT_PROBLEM_2

# This is an example domain PDDL file for numeric gripper
GRIPPER_DOMAIN

# This is an example problem PDDL file for numeric gripper
GRIPPER_PROBLEM

# This is an example heuristic function class for numeric gripper with some comments showing the structure of helper functions and data structures representing states and goals
GRIPPER_HEURISTIC
