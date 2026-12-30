# MyPortfolio

Personal portfolio website built with Flask.

## Run locally

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000. In production, use
`gunicorn --threads 8 --timeout 90 app:app`, so slow chat answers do not block other visitors.

## Edit the text

All text on the site is in `content.yaml`: projects, blog posts, gallery, about, contact details
and social links. Copy a block to add an item, delete a block to remove it, then refresh the page.
Put new pictures in `static/` and write their file names in `content.yaml`. If an edit contains a
mistake, the site keeps the last working text and the terminal shows the line to fix.

## Settings

The site reads these environment variables. Never commit their values.
For local use, put them in a `.env` file in this folder (ignored by git), which
`flask run` and `python app.py` load automatically. Gunicorn does not load it, so
set them in your host's settings instead.

| Variable | Purpose |
|---|---|
| `MAIL_USERNAME` | Gmail address that sends the message |
| `MAIL_PASSWORD` | Gmail app password for that address |
| `MAIL_TO` | Address that receives messages (defaults to `MAIL_USERNAME`) |
| `LEETCODE_USERNAME` | Public LeetCode username shown on the LeetCode page (statistics refresh hourly) |
| `LLAMA_URL` | Address of the Llama server's chat endpoint (defaults to `http://127.0.0.1:8080/v1/chat/completions`) |
| `LLAMA_MODEL` | Model name to request, only needed for servers such as Ollama |
| `TRUST_PROXY` | Set to `1` only when hosted behind a single reverse proxy, so the rate limit sees real visitor addresses |

## Chat about me

`chatbot.py` answers visitors' questions from a PDF with a fine-tuned Llama 3.2 model that
runs on your own machine. The PDF supplies the facts, and fine-tuning teaches the model
to answer briefly, stick to the PDF and say when something is missing.

Save your information as `knowledge/about_me.pdf` (`Resume.pdf` is used until then). It must
contain selectable text, not scanned images. Visitors can get the chat to reveal anything
in it, so leave out private details. A new PDF does not need new training.

Training and serving use MLX, which needs a Mac with Apple Silicon:

```sh
pip install -r finetune/requirements.txt
sh finetune/train.sh             # downloads Llama (1.8 GB) the first time, then trains
python finetune/evaluate.py      # compares the answers before and after training
sh finetune/serve.sh             # keep this running, and start the website in a second terminal
```

Test it with `python chatbot.py "What has Nikunj studied?"`. To teach the model answers in
your own style, add them to `finetune/my_examples.jsonl` (see `finetune/make_data.py`) and
train again.

Llama 3.2 is licensed under the Llama 3.2 Community License, Copyright © Meta Platforms, Inc.
All Rights Reserved. The license requires the "Built with Llama" note in the popup.
