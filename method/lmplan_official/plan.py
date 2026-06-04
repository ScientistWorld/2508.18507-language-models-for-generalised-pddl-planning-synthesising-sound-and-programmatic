#!/usr/bin/env python3

import argparse
import logging
import subprocess

import termcolor as tc

from numplan.plan_error import PlanError
from numplan.planner import LiftedNumericPlanner
from numplan.util.logging import init_logger, mat_to_str
from numplan.util.managers import TimerContextManager


def main():
    # fmt: off
    parser = argparse.ArgumentParser(description="Lifted Numeric Planner")
    parser.add_argument("domain", type=str,
                        help="Path to the input domain file")
    parser.add_argument("problem", type=str,
                        help="Path to the input problem file")
    parser.add_argument("-e", "--heuristic", type=str, default=None,
                        help="Heuristic to use (default: None)")
    parser.add_argument("-p", "--policy", type=str, default=None,
                        help="Policy to use for preferred operators (default: None)")
    parser.add_argument("--plan-file", type=str, default="plan.plan",
                        help="Path to the output plan file")
    parser.add_argument("-t", "--timeout", type=float, default=-1,
                        help="Timeout in seconds. Default is -1 (no timeout)")
    parser.add_argument("-b", "--bound", default=-1, type=int,
                        help="Bound before quitting. Default is -1 (no bound)")
    parser.add_argument("-d", "--debug", action="store_true",
                        help="Debug verbosity")
    parser.add_argument("-v", "--validate", action="store_true",
                        help="Validate the generated plan")
    # fmt: on
    options = parser.parse_args()

    init_logger(logging.DEBUG if options.debug else logging.INFO)

    logging.info(f"Parsed options:\n{mat_to_str([[k, v] for k, v in vars(options).items()])}")
    domain_file = options.domain
    problem_file = options.problem
    plan_file = options.plan_file

    if options.heuristic is None and options.policy is None:
        logging.info("No heuristic or policy provided. Switching to default of heuristic=blind.")
        options.heuristic = "blind"

    # Plan
    planner = LiftedNumericPlanner(
        domain_file=domain_file,
        problem_file=problem_file,
        heuristic_name=options.heuristic,
        policy_name=options.policy,
        debug=options.debug,
        bound=options.bound,
    )
    with TimerContextManager("planning"):
        plan = planner.gbfs()

    # Logging
    if plan is not None:
        plan_string = "\n".join(plan)
        logging.info(f"Found plan:\n{plan_string}")
        with open(plan_file, "w") as f:
            f.write(plan_string)
    planner.dump_stats()

    # Validate
    if options.validate and plan is not None:
        output = subprocess.run(["which", "validate"], capture_output=True, text=True, check=False).stdout
        if len(output) == 0:
            logging.info("The command `validate` from VAL was not found. Skipping plan validation")
        else:
            with TimerContextManager("validating plan"):
                cmd = ["validate", domain_file, problem_file, plan_file]
                output = subprocess.run(cmd, capture_output=True, text=True, check=False).stdout
            logging.info(f"Validation output:\n{output.strip()}")
            if "Failed plans" in output:
                logging.error(tc.colored("INVALID PLAN", "red"))
                raise PlanError("Plan validation failed")

    # Final verdict
    if plan is None:
        logging.error(tc.colored("NO PLAN FOUND", "red"))
    else:
        logging.info(tc.colored("***GOOD***", "green", attrs=["bold"]))


if __name__ == "__main__":
    main()
