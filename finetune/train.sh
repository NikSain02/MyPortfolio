#!/bin/sh
# Fine-tunes Llama and saves the result in finetune/model
set -e
cd "$(dirname "$0")/.."
python finetune/make_data.py
python -m mlx_lm lora --config finetune/lora.yaml
