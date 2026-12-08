"""Time a single chat turn per engine with the benchmark artifacts in the cwd."""

import csv
import os
from pathlib import Path
import subprocess
import sys
import time


def measure(engine, arguments):
    chunks = []
    with Path(f"{engine}-turn.log").open("wb") as log:
        start = time.monotonic()
        with subprocess.Popen(
            ["nice", "-n", "10", "taskset", "-c", "0,2,4,6,8,10", *arguments],
            stdout=subprocess.PIPE, stderr=log,
        ) as process:
            while data := os.read(process.stdout.fileno(), 8192):
                if data.strip():
                    chunks.append(time.monotonic() - start)
            if process.wait():
                raise RuntimeError(f"{engine} failed; see {log.name}")
        exit_time = time.monotonic() - start
    if not chunks:
        raise RuntimeError(f"{engine} produced no text")
    return f"{chunks[0]:.3f}", f"{chunks[-1]:.3f}", f"{exit_time:.2f}"


prompt = (
    "Explain how a bicycle stays upright to an interested beginner. "
    "Give a short, plain-English explanation with an example."
)
system = "You are a helpful assistant."
chatml = (
    f"<|im_start|>system\n{system}<|im_end|>\n"
    f"<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"
)
commands = {
    "llama": [
        "usr/bin/llama-completion", "-m", "pure-q4_0.gguf", "-ngl", "0",
        "-t", "6", "-tb", "6", "-c", "2048", "-n", "96", "--temp", "0",
        "-p", chatml, "--perf", "--no-warmup", "--no-display-prompt",
        "--no-conversation", "--simple-io",
    ],
    "krafla": [
        "krafla-0.10.1-linux-x86_64/bin/sse41/ml_run",
        "Qwen2.5-0.5B-Instruct-Q4_0.mlb", "-z", "tokenizer.mlt",
        "--chat", "qwen", "--system", system, "-i", prompt, "--ctx", "2048",
        "-n", "96", "-T", "0", "-t", "6", "--kv", "f16",
    ],
}
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(("engine", "physical_cores", "trial", "output_token_limit",
                 "first_text_s", "last_text_s", "process_exit_s"))
for engine, arguments in commands.items():
    times = measure(engine, arguments)
    name = "llama.cpp" if engine == "llama" else "Krafla"
    writer.writerow((name, 6, 1, 96, *times))
