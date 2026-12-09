# Qwen4-35B-A3B on two Xeon X5650s

## Cold start

I asked “What is 17 times 19?” twice. Qwen answered 323 both times. The three model files had zero bytes in the Linux file cache before launch. The first visible digit took **208.2 seconds from launch**: 65.6 seconds to start the server and 142.6 seconds from the request. Repeating the question on the running server took **5.45 seconds to first text** and **6.27 seconds to finish**. The server log reported processing all 39 prompt tokens on the repeat. It had read many of the same weights for the first request. A different prompt can touch other experts. [Raw timings](startup.json)

## Setup

Dell PowerEdge T410, 2 × Xeon X5650, 12 physical cores, 24 logical CPUs, 39 GiB visible to Linux. CPU only, SSE4.2 backend, text only. The three Q4_K_M shards total 32.90 GB (30.64 GiB). I left the n-gram table on the runner’s default lazy loading and used the existing PERC-backed model drive. No vision projector or speculative decoder. [Model files at the tested revision](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/tree/a13293c9b6e09d4a3d767b3f5cad8e0b8491eb11) · [llama.cpp b12977](https://github.com/ggml-org/llama.cpp/releases/tag/b12977)

## Repeat the run

Put the three model shards, the official Ubuntu x64 b12977 archive, and its extracted `llama-b12977` directory together. Use the same three [benchmark input files](../2026-12-08-moe/#reproduce) as the MiniCPM5 run. From this report directory:

```bash
bash run.sh /path/to/models-and-runner /path/to/benchmark-inputs /path/to/new-results
```

The script verifies weights, runner archive and dataset hashes. The startup probe evicts only the three model files from the Linux file cache, records their actual residency, and uses a loopback server. Chat tests use a 4,096-token context, temperature zero, seed 410 and thinking off.
