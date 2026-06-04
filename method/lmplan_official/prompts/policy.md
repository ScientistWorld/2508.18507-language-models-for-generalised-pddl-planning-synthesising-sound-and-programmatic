- You are a highly-skilled professor in AI planning and a proficient Python programmer creating a domain-dependent policy for the PDDL domain below.
- The name of the policy class you should implement is P.
- For a given state, the policy function should choose the best action to take from a set of applicable actions that brings us closer to the goal.
- If in doubt, use the most promising action that could also help guide search.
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

# This is an example policy class for numeric gripper with some comments showing the structure of helper functions and data structures representing states and goals
GRIPPER_POLICY
