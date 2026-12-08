# Short-chat CPU inference on a Dell PowerEdge T410

On December 8, 2026, llama.cpp generated **37.8 tokens/s** and Krafla generated **21.4 tokens/s** on six cores of a Xeon X5650 using Qwen2.5-0.5B-Instruct. Krafla processed the short input prompt faster. On one timed chat turn Krafla displayed the first text 0.67 seconds earlier, while llama.cpp finished the reply 1.29 seconds earlier.

## Throughput

Each cell gives the arithmetic mean ± sample standard deviation of three runs, in tokens/s. Prefill processes a 64-token prompt. Decode generates 64 tokens after 64 tokens of prior context. Six workers use one socket. Twelve workers use one hardware thread per physical core across both sockets. Twenty-four workers use both hardware threads on every core (Hyper-Threading).

| Engine | Physical cores | Workers | Prefill (tokens/s) | Decode (tokens/s) |
| --- | ---: | ---: | ---: | ---: |
| llama.cpp | 6 | 6 | 94.03 ± 0.55 | 37.78 ± 0.04 |
| Krafla | 6 | 6 | 180.13 ± 0.64 | 21.41 ± 0.07 |
| llama.cpp | 12 | 12 | 168.88 ± 6.09 | 33.36 ± 0.83 |
| Krafla | 12 | 12 | 148.17 ± 25.46 | 19.10 ± 4.01 |
| llama.cpp | 12 | 24 | 160.26 ± 14.77 | 33.35 ± 2.41 |
| Krafla | 12 | 24 | 197.97 ± 3.45 | 14.30 ± 0.99 |

With 24 workers, llama.cpp decoded at essentially the same mean rate as with 12 workers. Krafla reached its fastest prefill rate with 24 workers and its fastest decode rate with six. Krafla’s twelve-worker decode trials ranged from 16.76 to 23.73 tokens/s. The six-core measurements were more consistent for both engines. The CSV also includes llama.cpp’s initial zero-depth decode trials, retained as a separate workload. Its native JSON records the external affinity mask as the default because the operating system applied it through `taskset`. [Per-trial CSV](throughput.csv) · [Native JSON and logs](raw/)

## One chat turn

| Engine | First visible text | Last visible text | Process exit |
| --- | ---: | ---: | ---: |
| llama.cpp | 1.228 s | 3.573 s | 3.62 s |
| Krafla | 0.558 s | 4.858 s | 4.89 s |

Times start immediately before launching a fresh process. Both runs used six cores, a 2,048-token context, greedy sampling and a 96-token reply cap. The same system and user messages went to both engines. The harness timed the first and last text chunks on stdout with a monotonic clock. The OS file cache had already been exercised. These are single observations and include model loading. A persistent chat server would have a different startup cost. Reply quality was outside the scope of the measurement. [Captured wall times](chat.csv) · [Chat harness and exact prompt](chat.py)

## Chat latency and CPU use across sockets

The same 96-token chat workload was repeated three times for each worker count. The table gives arithmetic means across the three fresh processes. Busy logical CPUs are the sum of user and system CPU seconds divided by wall seconds from process launch to exit. This includes startup, scheduling and worker spin time. [All 18 chat trials](chat-scaling.csv)

| Engine | Workers | First text (s) | Last text (s) | Mean busy logical CPUs (of 24) |
| --- | ---: | ---: | ---: | ---: |
| llama.cpp | 6 | 1.33 | 3.69 | 4.79 |
| Krafla | 6 | 0.56 | 4.96 | 3.52 |
| llama.cpp | 12 | 1.51 | 4.56 | 8.99 |
| Krafla | 12 | 0.86 | 5.79 | 5.48 |
| llama.cpp | 24 | 1.05 | 5.20 | 20.17 |
| Krafla | 24 | 0.65 | 7.13 | 9.51 |

## System and model

| Item | Tested configuration |
| --- | --- |
| Host | Dell PowerEdge T410, two Intel Xeon X5650 CPUs at a nominal 2.67 GHz, six physical cores per socket, 24 logical CPUs, two NUMA nodes |
| OS and memory | Omarchy 4.6.0, Linux 7.3.6-11-omarchy, 39 GiB of system RAM visible to Linux |
| Inference hardware | CPU only, SSE4.2 available, AVX unavailable |
| Process placement | Six workers on logical CPUs `0,2,4,6,8,10`, twelve on `0-11`, or twenty-four on `0-23`. Nice level 10 for both engines |
| llama.cpp | Arch-format packages `llama-cpp` and `ggml` 1.0.0-1, build 12359 at `b1b770d90d`, CPU backend `libggml-cpu-sse42.so`, default repacking enabled |
| Krafla | Official Linux x86-64 v0.10.1 release, `bin/sse41` executables, default packed weights |
| Cache precision | FP16 keys and values on each engine |

The starting checkpoint was Qwen2.5-0.5B-Instruct. Krafla used its publisher’s pure Q4_0 conversion. Qwen’s distributed Q4_0 GGUF retains a Q8_0 output matrix. We requantized that matrix to Q4_0 with llama.cpp for the comparison. The two files have different layouts and quantization histories. Matching their matrix precision supports a throughput comparison. It does not establish equal logits or answer quality. [Krafla model files](https://huggingface.co/jonpark0/Qwen2.5-0.5B-Instruct-krafla/tree/main) · [Qwen GGUF files](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/main) · [Exact file hashes](SHA256SUMS)

These runs used a live homelab. CPU frequency, background load and NUMA memory placement were uncontrolled. The data cover one model and short contexts. The Krafla project has also published an SSE comparison on a newer Intel microarchitecture with different builds and sequence lengths. [Project benchmark and methodology](https://github.com/JonPark0/krafla/wiki/Comparison-with-llama-cpp)

## Reproduce

Use an empty working directory. Download the Q4_0 GGUF, Q4_0 MLB and tokenizer from the two model links above. Obtain the Linux x86-64 release of Krafla and the two matching Omarchy repository packages. Use filenames from the checksum manifest. Set `report` to the absolute directory containing this README. [Krafla v0.10.1](https://github.com/JonPark0/krafla/releases/tag/v0.10.1) · [llama-cpp package](https://stable-mirror.omarchy.org/extra/os/x86_64/llama-cpp-1.0.0-1-x86_64.pkg.tar.zst) · [ggml package](https://stable-mirror.omarchy.org/extra/os/x86_64/ggml-1.0.0-1-x86_64.pkg.tar.zst)

```bash
set -eu
report=/absolute/path/to/2026-12-08-qwen2.5
# Verify the six downloaded inputs before extraction.
awk '$2 != "pure-q4_0.gguf"' "$report/SHA256SUMS" | sha256sum -c -
tar -xf krafla-0.10.1-linux-x86_64.tar.gz
bsdtar -xf ggml-1.0.0-1-x86_64.pkg.tar.zst usr/lib
bsdtar -xf llama-cpp-1.0.0-1-x86_64.pkg.tar.zst usr/bin usr/lib
export LD_LIBRARY_PATH="$PWD/usr/lib"
export GGML_BACKEND_PATH="$PWD/usr/lib/ggml/libggml-cpu-sse42.so"
usr/bin/llama-quantize --pure --allow-requantize \
  qwen2.5-0.5b-instruct-q4_0.gguf pure-q4_0.gguf Q4_0 4
sha256sum -c "$report/SHA256SUMS"
```

Confirm core and socket numbering with `lscpu -e=CPU,CORE,SOCKET,NODE` before reusing the T410 masks. Run the engines sequentially. A single Krafla invocation reports both phases. The second llama.cpp pass below measures decode at the matching context depth.

```bash
for workers in 6 12 24; do
  case "$workers" in
    6) mask=0,2,4,6,8,10 ;;
    12) mask=0-11 ;;
    24) mask=0-23 ;;
  esac
  runner=(nice -n 10 taskset -c "$mask")
  "${runner[@]}" usr/bin/llama-bench -m pure-q4_0.gguf \
    -t "$workers" -p 64 -n 64 -r 3 -ngl 0 -o json > "llama-$workers.json"
  for trial in 1 2 3; do
    "${runner[@]}" krafla-0.10.1-linux-x86_64/bin/sse41/ml_bench \
      Qwen2.5-0.5B-Instruct-Q4_0.mlb -t "$workers" -n 64 --kv f16 \
      > "krafla-$workers-$trial.log"
  done
done
for workers in 6 12 24; do
  case "$workers" in
    6) mask=0,2,4,6,8,10 ;;
    12) mask=0-11 ;;
    24) mask=0-23 ;;
  esac
  nice -n 10 taskset -c "$mask" usr/bin/llama-bench -m pure-q4_0.gguf \
    -t "$workers" -p 0 -n 64 -d 64 -r 3 -ngl 0 -o json > "llama-depth-$workers.json"
done
python3 "$report/chat.py"
```

The harness prints CSV to stdout and saves each chat engine’s stderr in the working directory. The original chat timing columns were transcribed from the harness output captured in the session. The files in `raw/` contain the original engine output.

### Use all 24 logical CPUs

From the working directory and environment above, start an interactive Qwen conversation across both sockets. The two thread flags set the worker counts for generating replies and processing prompts, respectively.

```bash
taskset -c 0-23 usr/bin/llama-completion -m pure-q4_0.gguf \
  --conversation --interactive-first -t 24 -tb 24 -ngl 0 -c 2048
```

For the CPU-use comparison, launch a fresh chat process for each engine and layout. The sequence rotates which layout runs first in each trial. Each command writes the two engines' measurements and a header to its own CSV.

```bash
for trial in 1 2 3; do
  case "$trial" in
    1) order=(6 12 24) ;;
    2) order=(12 24 6) ;;
    3) order=(24 6 12) ;;
  esac
  for workers in "${order[@]}"; do
    python3 "$report/chat.py" --threads "$workers" --trial "$trial" \
      > "chat-$workers-$trial.csv"
  done
done
```
