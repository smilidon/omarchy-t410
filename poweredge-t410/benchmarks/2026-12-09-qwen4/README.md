# Qwen4-35B-A3B on two Xeon X5650s

## GSM8K math

Qwen solved all 16 questions. MiniCPM5 solved 15. The one MiniCPM5 missed asks how many sheets make a 32-page newspaper. Qwen counted four pages per sheet and answered eight.

| Same 16 questions, thinking off | Qwen4 35B | MiniCPM5 15B |
| --- | ---: | ---: |
| Correct after checking units | 16/16 | 15/16 |
| Correct final number in requested format | 16/16 | 11/16 |
| Correct last number | 16/16 | 14/16 |
| Median time to first visible text | 15.2 s | 6.8 s |
| Median time to finish | 104.5 s | 25.8 s |
| Median completion length | 251 tokens | 114 tokens |
| Peak resident memory during math | 22.07 GiB | 8.83 GiB |

The sample uses seed 410. Each question starts a fresh conversation on a running server with all 24 threads. I started with a 512-token limit and repeated only answers that hit it, allowing 2,048 tokens. Each model hit the initial cap once. Qwen had already written “2 good days left” on item 672 when the cutoff landed in a list of dates. It finished in the requested format after 518 tokens on the rerun. Qwen's process reported zero swap after each question. [Initial answers and timings](gsm8k.jsonl) · [Longer rerun](gsm8k-long.jsonl) · [MiniCPM5 answers and grading](../2026-12-08-moe/#accuracy-with-room-to-finish)

## Throughput

Qwen generated **3.37 tokens/s** with all 24 hardware threads. Using both threads on each core raised generation speed by 30%. MiniCPM5 reached 7.05 tokens/s on this server.

| Workers | Qwen4 PP512 | Qwen4 TG128 | MiniCPM5 PP512 | MiniCPM5 TG128 |
| ---: | ---: | ---: | ---: | ---: |
| 12 | 8.40 | 2.60 | 12.94 | 6.93 |
| 24 | 9.85 | 3.37 | 14.27 | 7.05 |

Each rate is the mean of three llama-bench runs after warmup in tokens per second. PP512 processes a 512-token prompt. TG128 generates 128 tokens from an empty context. CPU affinity was 0–11 for 12 workers and 0–23 for 24, spanning both sockets. Qwen used b12977 and the earlier MiniCPM5 run used b12847. [12-worker samples](speed-12.json) · [24-worker samples](speed-24.json) · [MiniCPM5 baseline](../2026-12-08-moe/)

## Two-turn conversation

On MT-Bench question 82, Qwen drafted the feedback-request email in 101.5 seconds and critiqued its own draft in 173.1 seconds. First visible text took 17.0 and 32.4 seconds. Its critique identified the long opening and an unrequested deadline. MiniCPM5 took 29.5 and 112.5 seconds and reached the 512-token limit mid-critique. This is one writing example without a judge score. [Both Qwen replies](mt-bench.jsonl) · [MiniCPM5 replies](../2026-12-08-moe/mt-bench/MiniCPM5-15B-A2.5B-direct.jsonl)

## Cold start

I asked “What is 17 times 19?” twice. Qwen answered 323 both times. The three model files had zero bytes in the Linux file cache before launch. The first visible digit took **208.2 seconds from launch**. The server took 65.6 seconds to become ready, then 142.6 seconds to produce the first digit. Repeating the question on the running server took **5.45 seconds to first text** and **6.27 seconds to finish**. The server log reported processing all 39 prompt tokens on the repeat. It had read many of the same weights for the first request. A different prompt can touch other experts. [Raw timings](startup.json)

## Setup

Dell PowerEdge T410, 2 × Xeon X5650, 12 physical cores, 24 logical CPUs, 39 GiB visible to Linux. CPU only, SSE4.2 backend, text only. The three Q4_K_M shards total 32.90 GB (30.64 GiB). I left the n-gram table on the runner’s default lazy loading and used the existing PERC-backed model drive. No vision projector or speculative decoder. [Model files at the tested revision](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/tree/a13293c9b6e09d4a3d767b3f5cad8e0b8491eb11) · [llama.cpp b12977](https://github.com/ggml-org/llama.cpp/releases/tag/b12977)

## Repeat the run

Put the three model shards, the official Ubuntu x64 b12977 archive, and its extracted `llama-b12977` directory together. Download the [b12977 source archive](https://codeload.github.com/ggml-org/llama.cpp/tar.gz/refs/tags/b12977) into that directory as `llama.cpp-b12977.tar.gz`. Building the HellaSwag client needs g++ and patch. Use the same three [benchmark input files](../2026-12-08-moe/#reproduce) as the MiniCPM5 run. Run this from the report directory.

```bash
bash run.sh /path/to/models-and-runner /path/to/benchmark-inputs /path/to/new-results
```

The script verifies weights, runner archive and dataset hashes. The startup probe evicts only the three model files from the Linux file cache, records their actual residency, and uses a loopback server. Chat tests use a 4,096-token context, temperature zero, seed 410 and thinking off.
