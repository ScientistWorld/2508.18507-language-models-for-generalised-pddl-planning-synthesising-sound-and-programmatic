# Overview

- **Paper ID:** 2508.18507
- **Title:** Language Models For Generalised PDDL Planning: Synthesising Sound and Programmatic Policies
- **Domain:** Automated Planning / PDDL / Generalised Planning
- **TL;DR:** LMPLAN prompts language models once per PDDL domain to synthesize reusable Python value functions and policies, then uses those programs inside sound planning procedures that solve more IPC Learning Track test problems than strong planner baselines under fixed time and memory limits.

## Short Summary

The paper studies generalised planning for families of PDDL problems where test instances are larger than the training/validation examples. Its method asks LMs to generate Python programs representing either heuristic value functions or reactive policies, then instantiates those programs on unseen problems from the same domain. The central result is that LM-generated sound policies and a validation-selected policy/search portfolio achieve strong coverage on 10 IPC Learning Track domains. The paper also reports that replacing meaningful PDDL names with arbitrary symbols does not uniformly hurt performance and can improve some value-function results.

## Key Results

- On 900 test problems across 10 domains, the validation-selected LMPLAN portfolio reports 630 solved problems versus 557 for LAMA, 502 for WLGOOSE, and 430 for GBFS with hFF.
- Direct LM-generated policy rollout reports 563 solved problems and solves all 90 instances in 6 domains, but is not complete.
- Adding policy-selected states to value-function search is sound and complete, improving total coverage from 397 to 424 and improving or matching coverage in all 10 domains.
- In the semantic-name ablation, symbolic renaming raises value-function total coverage from 397 to 406, while policy total coverage drops from 563 to 424.
