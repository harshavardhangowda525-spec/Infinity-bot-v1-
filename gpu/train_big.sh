#!/bin/bash
# Trains a big Infi on a rented graphics card with 24 GB. Run it in the project folder:
#   bash gpu/train_big.sh try     about 60 steps, to see the speed and that memory is enough
#   bash gpu/train_big.sh all     everything
# Whatever happens, it stops after HOURS (default 1 for try, 12 for all), so the bill has a limit.
set -euo pipefail
mode=${1:?try or all}
base=${BASE:-Qwen/Qwen3-14B}
[ "$mode" = try ] && { hours=${HOURS:-1}; more="--max-steps 60"; } || { hours=${HOURS:-12}; more=""; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
pip install -q "transformers>=5.0" "peft>=0.18" "bitsandbytes>=0.45" accelerate requests tzdata
mkdir -p open runs
[ -s open/dolly.jsonl ] || curl -sL -o open/dolly.jsonl https://huggingface.co/datasets/databricks/databricks-dolly-15k/resolve/main/databricks-dolly-15k.jsonl
[ -s open/oasst2.gz ] || curl -sL -o open/oasst2.gz https://huggingface.co/datasets/OpenAssistant/oasst2/resolve/main/2023-11-05_oasst2_ready.trees.jsonl.gz
[ -s data/train_big.jsonl ] || python -m data.round7 open big
[ -f runs/checkpoint.pt ] && [ "$mode" = all ] && more="--resume"
timeout "${hours}h" python -W ignore train.py --base "$base" --four-bit --first-layer 0 --rank 32 --lr 1e-4 --batch-size 8 \
  --data data/train_big.jsonl --out runs/big $more 2>&1 | tee -a runs/train_big.log
