#!/bin/bash
# Arguments: model and runner directory, benchmark data directory, new output directory.
set -euo pipefail
work=$(realpath "$1")
data=$(realpath "$2")
out=$(realpath -m "$3")
report=$(dirname "$(realpath "$0")")
previous="$report/../2026-12-08-moe"
bin="$work/llama-b12977"
model="$work/Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf"
export LD_LIBRARY_PATH="$bin"
export GGML_BACKEND_PATH="$bin/libggml-cpu-sse42.so"
export PYTHONDONTWRITEBYTECODE=1
mkdir "$out"
(cd "$work" && sha256sum -c "$report/SHA256SUMS")
(cd "$data" && rg '  (test.jsonl|hellaswag_val_full.txt|mt_bench-question.jsonl)$' "$previous/SHA256SUMS" | sha256sum -c -)

python3 "$report/startup.py" "$bin/llama-server" "$model" "$out/startup.stderr" > "$out/startup.json"

for threads in 12 24; do
  mask="0-$((threads - 1))"
  nice -n 10 taskset -c "$mask" "$bin/llama-bench" -m "$model" -ngl 0 -t "$threads" \
    -p 512 -n 128 -r 3 --progress -o json > "$out/speed-$threads.json" 2> "$out/speed-$threads.stderr"
done

chat=(python3 "$previous/chat.py" --model "$model" --server "$bin/llama-server" --thinking-off --threads 24)
"${chat[@]}" --data "$data/test.jsonl" --output "$out/gsm8k.jsonl"
"${chat[@]}" --data "$data/test.jsonl" --max-tokens 2048 --retry-from "$out/gsm8k.jsonl" --output "$out/gsm8k-long.jsonl"
"${chat[@]}" --mt-bench --data "$data/mt_bench-question.jsonl" --output "$out/mt-bench.jsonl"

bash "$report/build-scorer.sh" "$work"
nice -n 10 taskset -c 0-23 "$work/hellaswag-b12977" -m "$model" -f "$data/hellaswag_val_full.txt" \
  --hellaswag --hellaswag-tasks 100 -t 24 -tb 24 -ngl 0 -c 512 -b 512 -ub 256 -np 8 --no-warmup \
  > "$out/hellaswag.log" 2>&1
awk '$1 == 100 && $2 ~ /%$/ { found=1; print } END { exit !found }' "$out/hellaswag.log"
