#!/usr/bin/env python3

import argparse
import os
import queue
import re
import threading
import time
from queue import Queue

import google
from google import genai
from openai import OpenAI
from tqdm import tqdm

CUR_DIR = os.path.dirname(os.path.abspath(__file__))
BENCHMARK_DIR = os.path.join(CUR_DIR, "benchmarks")

RATE_LIMIT = 61
SEEDS = 10

# NOTE: this code was written early 2025. You can add more advanced Gemini and other frontier models here.
MODELS = [
    "gemini-2.0-flash",
    "gemini-2.5-flash-preview-04-17",
    "deepseek-reasoner",
]


def generate_prompts():
    PROMPT_DIR = f"{CUR_DIR}/prompts"
    OUT_DIR = f"{CUR_DIR}/out/prompts"
    os.makedirs(OUT_DIR, exist_ok=True)
    for group, domain in [
        ("lt-ipc-2023", "blocksworld"),
        ("lt-ipc-2023", "childsnack"),
        ("lt-ipc-2023", "ferry"),
        ("lt-ipc-2023", "floortile"),
        ("lt-ipc-2023", "miconic"),
        ("lt-ipc-2023", "rovers"),
        ("lt-ipc-2023", "satellite"),
        ("lt-ipc-2023", "sokoban"),
        ("lt-ipc-2023", "spanner"),
        ("lt-ipc-2023", "transport"),
        ("symbolic", "blocksworld"),
        ("symbolic", "childsnack"),
        ("symbolic", "ferry"),
        ("symbolic", "floortile"),
        ("symbolic", "miconic"),
        ("symbolic", "rovers"),
        ("symbolic", "satellite"),
        ("symbolic", "sokoban"),
        ("symbolic", "spanner"),
        ("symbolic", "transport"),
    ]:
        description = f"{group}_{domain}"

        domain_dir = f"{BENCHMARK_DIR}/{group}/{domain}"
        if group in {"lt-ipc-2023", "symbolic"}:
            problem_dir = os.path.join(domain_dir, "training")
        else:
            problem_dir = os.path.join(domain_dir, "testing")
        problem_files = sorted([f for f in os.listdir(problem_dir) if f.endswith(".pddl")])

        for prompt_file in os.listdir(PROMPT_DIR):
            prompt = open(f"{PROMPT_DIR}/{prompt_file}", "r").read()

            for magic, file_path in [
                ("GENERAL_PROMPT", f"{CUR_DIR}/prompts/general_prompt.md"),
                ("INPUT_DOMAIN", f"{domain_dir}/domain.pddl"),
                ("INPUT_PROBLEM_1", f"{problem_dir}/{problem_files[0]}"),
                ("INPUT_PROBLEM_2", f"{problem_dir}/{problem_files[-1]}"),
                ("GRIPPER_DOMAIN", f"{BENCHMARK_DIR}/numeric-gripper/domain.pddl"),
                ("GRIPPER_PROBLEM", f"{BENCHMARK_DIR}/numeric-gripper/problem.pddl"),
                ("GRIPPER_HEURISTIC", f"{CUR_DIR}/numplan/heuristics/domain_specific/gripper_heuristic.py"),
                ("GRIPPER_POLICY", f"{CUR_DIR}/numplan/policies/domain_specific/gripper_policy.py"),
            ]:
                os.path.exists(file_path), file_path
                prompt = prompt.replace(magic, open(file_path, "r").read())

            prompt_desc = prompt_file.replace(".md", "")
            out_file = f"{OUT_DIR}/{description}_{prompt_desc}.txt"
            with open(out_file, "w") as f:
                f.write(prompt)
            print(f"Generated {out_file}")


def process_seed(outfile, prompt, model, seed):
    """Process a single seed for a given prompt and model."""
    print(f"Prompting for {outfile}")

    if model.startswith("gemini"):
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key is None:
            print("GEMINI_API_KEY environment variable is not set.")
            return
        client = genai.Client(api_key=api_key)
        content = None
        while content is None:
            try:
                t = time.time()
                response = client.models.generate_content(model=model, contents=prompt)
                t = time.time() - t
                content = response.text
            except google.genai.errors.ClientError as e:
                print(e)
                time.sleep(30)
    elif model.startswith("deepseek"):
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if api_key is None:
            print("DEEPSEEK_API_KEY environment variable is not set.")
            return
        client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
        t = time.time()
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            stream=False,
            seed=seed,
            temperature=(seed) / (2 * SEEDS),
        )
        content = response.choices[0].message.content
        t = time.time() - t
    else:
        raise ValueError(f"Unknown model: {model}")

    content_in_python = re.findall(r"```python(.*?)```", content, re.DOTALL)
    if len(content_in_python) > 0:
        content = content_in_python[0]
    content = f"### LLM time = {t}\n" + content

    with open(outfile, "w") as f:
        f.write(content)

    # Using lock for thread-safe printing
    with print_lock:
        tqdm.write(f"Written output to {outfile.replace(CUR_DIR + '/', '')}")


def worker(task_queue):
    """Worker thread function to process tasks from the queue."""
    while not task_queue.empty():
        try:
            # Get task parameters from the queue
            task_params = task_queue.get(block=False)
            # Process the task
            process_seed(*task_params)
            # Mark task as done
            task_queue.task_done()
        except queue.Empty:
            break


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=str, choices=MODELS)
    parser.add_argument("--threads", type=int, default=20, help="Number of threads to use")
    args = parser.parse_args()
    model = args.model
    num_threads = args.threads

    CUR_DIR = os.path.dirname(os.path.abspath(__file__))
    OUT_DIR = f"{CUR_DIR}/out/python"
    PROMPT_DIR = f"{CUR_DIR}/out/prompts"
    os.makedirs(OUT_DIR, exist_ok=True)

    generate_prompts()

    prompts = sorted(os.listdir(PROMPT_DIR))

    print(f"Using model: {model} with {num_threads} threads")
    pbar = tqdm(prompts)

    global print_lock
    print_lock = threading.Lock()
    jobs = []

    for prompt_file_name in pbar:
        prompt_file = f"{PROMPT_DIR}/{prompt_file_name}"
        assert os.path.exists(prompt_file), f"Prompt file {prompt_file} does not exist."
        config = prompt_file_name.replace(".txt", "").split("_")
        prompt_file_name = prompt_file_name.replace(".txt", "").replace("-", "_")
        prompt = open(prompt_file, "r").read()
        out_dir = f"{OUT_DIR}/" + "/".join(config)
        out_dir = out_dir.replace("-", "_").replace(" ", "_").replace(".", "_")
        os.makedirs(out_dir, exist_ok=True)

        # Create a queue for all seed tasks for this prompt
        for seed in range(SEEDS):
            outfile = f"{out_dir}/{model}"
            outfile = outfile.replace("-", "_").replace(" ", "_").replace(".", "_")
            outfile = f"{outfile}_seed{seed}.py"

            if os.path.exists(outfile):
                print(f"Skipping {outfile} as it already exists.")
                continue
            # Add each seed task to the queue
            jobs.append((outfile, prompt, model, seed))

    i = 0
    while i < len(jobs):
        task_queue = Queue()
        for j in range(i, min(i + num_threads, len(jobs))):
            task_queue.put(jobs[j])
        i += num_threads

        # Create and start worker threads
        t = time.time()
        threads = []
        for _ in range(task_queue.qsize()):
            thread = threading.Thread(target=worker, args=(task_queue,))
            thread.daemon = True
            threads.append(thread)
            thread.start()

        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        t = time.time() - t
        if model.startswith("gemini") and t < RATE_LIMIT:
            cur_dt = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
            print(f"Sleeping for {RATE_LIMIT} seconds to avoid rate limiting. Current datetime is {cur_dt}")
            time.sleep(RATE_LIMIT)


if __name__ == "__main__":
    main()
