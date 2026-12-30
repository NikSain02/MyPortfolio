#!/bin/sh
# Starts the fine-tuned model for the website. Keep it running next to the site.
set -e
cd "$(dirname "$0")/.."
exec python -m mlx_lm server --model mlx-community/Llama-3.2-3B-Instruct-4bit \
    --adapter-path finetune/model --host 127.0.0.1 --port 8080 \
    --allowed-origins http://127.0.0.1:8000
