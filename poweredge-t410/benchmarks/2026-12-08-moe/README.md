# Mixture-of-experts models on two Xeon X5650s

All three models ran on my 39 GiB T410. With both sockets and all 24 hardware threads, the Liquid 8B generated 10.49 tokens/s. The Liquid 24B and MiniCPM5 15B both managed about 7.

## One socket or two?

| Model | 6 cores, one socket | 12 cores, both sockets | 24 threads, both sockets |
| --- | ---: | ---: | ---: |
| Liquid 8B | 10.83 / 7.72 | 21.56 / 11.44 | 23.93 / 10.49 |
| Liquid 24B | 6.86 / 5.30 | 13.69 / 8.24 | 15.38 / 7.22 |
| MiniCPM5 15B | 6.56 / 4.89 | 12.94 / 6.93 | 14.27 / 7.05 |

Each cell gives **prompt / generation** in tokens/s. PP512 processes a 512-token prompt. TG128 generates 128 tokens from an empty context. Each figure is the mean of three llama-bench runs after warmup. Six workers used CPUs 0,2,4,6,8,10. Twelve used 0–11 and 24 used 0–23. Linux handled memory placement. Plex and Home Assistant were running. [CSV](speed.csv) · [Raw samples](speed/)

## Models

| Official Q4_K_M weights | Download | Published active parameters per token |
| --- | ---: | ---: |
| Liquid LFM2.5-8B-A1B | 5.16 GB | 1.5B |
| OpenBMB MiniCPM5-15B-A2.5B | 9.12 GB | 2.5B |
| Liquid LFM2.5-24B-A2B | 14.53 GB | ~2B |

Liquid publishes device benchmarks and OpenBMB documents the MiniCPM5 thinking switch. All three MoEs here use the same official llama.cpp b12847 Linux x86-64 build with its SSE4.2 backend. [Liquid 8B](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B) · [OpenBMB 15B](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B) · [Liquid 24B](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B) · [Runner release](https://github.com/ggml-org/llama.cpp/releases/tag/b12847)

## Reproduce

Check socket and core numbers with `lscpu -e=CPU,CORE,SOCKET` before reusing the affinity masks in `speed.sh`. From one working directory, download the official model files and the runner, then verify them against the manifest. For the dense chat baselines, use the two files from the [dense benchmark setup](../2026-12-08-winogrande-hellaswag/#reproduce).

```bash
set -eu
report=/absolute/path/to/2026-12-08-moe
for model in LFM2.5-8B-A1B LFM2.5-24B-A2B; do
  curl -fLO "https://huggingface.co/LiquidAI/$model-GGUF/resolve/main/$model-Q4_K_M.gguf"
done
curl -fLO https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF/resolve/main/MiniCPM5-15B-A2.5B-Q4_K_M.gguf
curl -fLO https://github.com/ggml-org/llama.cpp/releases/download/b12847/llama-b12847-bin-ubuntu-x64.tar.gz
curl -fLO https://raw.githubusercontent.com/klosax/hellaswag_text_data/main/hellaswag_val_full.txt
curl -fLO https://raw.githubusercontent.com/openai/grade-school-math/master/grade_school_math/data/test.jsonl
sha256sum -c "$report/SHA256SUMS"
tar -xf llama-b12847-bin-ubuntu-x64.tar.gz
bin="$PWD/llama-b12847"
bash "$report/speed.sh" "$bin" my-speed
```
