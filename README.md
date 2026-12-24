# MyPortfolio

Personal portfolio website built with Flask.

## Run locally

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000. In production, use `gunicorn app:app`.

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
| `TRUST_PROXY` | Set to `1` only when hosted behind a single reverse proxy, so the rate limit sees real visitor addresses |
