# Homestay Slack Sandbox

## Run locally

1. `python -m venv .venv`
2. `source .venv/bin/activate`
3. `pip install -e .[dev]`
4. `uvicorn homestay_sandbox.app:create_app --factory --reload`

## Routes

- `/discover`
- `/listing/<id>`
- `/slack-lab`

## Environment

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `SLACK_BOT_TOKEN`
- `SLACK_SIGNING_SECRET`
