# MyPortfolio

Personal portfolio website built with Flask.

## Run locally

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:8000. In production, use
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
| `CHAT_MODEL` | Ollama model that answers the chat (defaults to `qwen3.5:4b`) |
| `OLLAMA_URL` | Address of Ollama (defaults to `http://127.0.0.1:11434`) |
| `RATELIMIT_STORAGE_URI` | Redis address, only needed when several server processes must share the rate limits |
| `TRUST_PROXY` | Set to `1` only when hosted behind a single reverse proxy, so the rate limit sees real visitor addresses |

## Chat about me

`chatbot.py` answers visitors' questions from a PDF with Qwen 3.5 (4B), which runs on your own
machine in [Ollama](https://ollama.com). There is no API key and no training.

```sh
brew install ollama              # or see ollama.com/download
ollama serve                     # keep this running, and use a second terminal for the rest
ollama pull qwen3.5:4b           # 4 GB, only needed once
python chatbot.py "What has Nikunj studied?"
```

**Your information.** It is in `knowledge/Knowledgebase.pdf`; replace that file to update it. It
must contain selectable text, not scanned images. Visitors can get the chat to reveal anything
in it, so only use a PDF that everyone may see.

**Questions only.** The model has no tools and nothing it writes is ever run. It is also told to
decline everything except questions about Nikunj. After changing the instructions, the model or
the PDF, check the answers with `python evaluation/evaluate.py`.

**Experiment.** Open `evaluation/playground.ipynb` in VS Code or Jupyter to ask questions, compare
models, test the retrieval, and try other settings, rules and PDFs without changing the website.

**Limits.** Each visitor can ask 5 questions per minute, 15 per 10 minutes and 50 per day, and all
visitors together 200 per day. Change them at the top of `app.py`.

**Keep Ollama private.** It has no password, and by default only programs on the same machine can
reach it. Do not set `OLLAMA_HOST` to `0.0.0.0`, and do not open port 11434 in a firewall, router
or tunnel. Visitors should only ever reach the website.
