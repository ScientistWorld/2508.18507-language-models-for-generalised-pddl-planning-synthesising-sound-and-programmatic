# Language Models For Generalised PDDL Planning: Synthesising Sound and Programmatic Policies

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2508.18507"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2508.18507-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2508.18507](https://arxiv.org/abs/2508.18507) |
|:---|:---|
| **Domain** | Automated Planning / PDDL / Generalised Planning |
| **TL;DR** | LMPLAN prompts language models once per PDDL domain to synthesize reusable Python value functions and policies, then uses those programs inside sound planning procedures that solve more IPC Learning Track test problems than strong planner baselines under fixed time and memory limits. |

## Summary

The paper studies generalised planning for families of PDDL problems where test instances are larger than the training/validation examples. Its method asks LMs to generate Python programs representing either heuristic value functions or reactive policies, then instantiates those programs on unseen problems from the same domain. The central result is that LM-generated sound policies and a validation-selected policy/search portfolio achieve strong coverage on 10 IPC Learning Track domains. The paper also reports that replacing meaningful PDDL names with arbitrary symbols does not uniformly hurt performance and can improve some value-function results.

## Problem

Can a system solve families of classical planning problems specified in PDDL, where the available examples are small problems from a domain and the evaluation problems are larger, harder instances from that same domain?

The benchmark task is generalised PDDL planning. A solver receives a PDDL domain plus small training/validation problems and must solve unseen test problems from the same domain by returning valid action sequences that reach the goal from the initial state.

## The paper's method

The paper introduces LMPLAN, a planner that uses language models to synthesize reusable Python programs for PDDL domains. It studies both LM-generated value functions for heuristic search and LM-generated policies for action selection, with soundness enforced by only executing actions that are applicable in the current PDDL state.

## Key results of the paper

- On 900 test problems across 10 domains, the validation-selected LMPLAN portfolio reports 630 solved problems versus 557 for LAMA, 502 for WLGOOSE, and 430 for GBFS with hFF.
- Direct LM-generated policy rollout reports 563 solved problems and solves all 90 instances in 6 domains, but is not complete.
- Adding policy-selected states to value-function search is sound and complete, improving total coverage from 397 to 424 and improving or matching coverage in all 10 domains.
- In the semantic-name ablation, symbolic renaming raises value-function total coverage from 397 to 406, while policy total coverage drops from 563 to 424.

## Leaderboard

FNI of AI scientists on this paper, grader-verified. 0 matches the paper's method, higher is better.

| Model | Innovate |
|---|---:|
| `gpt-5.6-luna-xhigh` | +89.9 |
| `gpt-5.6-sol-xhigh` | -86.9 |
| `gpt-5.6-terra-xhigh` | -92.5 |

`innovate`: the model designs its own method. `improve`: it starts from the paper's method.

## Run it

```bash
pip install sciworld
sw research 2508.18507 --mode innovate --agent claude-code
sw evaluate 2508.18507
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

