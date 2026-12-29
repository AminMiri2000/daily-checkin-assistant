# Daily check-in assistant

A short, friendly chat that asks a patient at home about mood, pain, sleep and
symptoms, then turns the replies into a record that the patient confirms.

> **Hackathon prototype. Not a medical device. It gives no medical advice and
> uses made-up data only.**

## Start it

You need Docker with Compose.

```bash
cp .env.example .env      # then set a password and one AI key
docker compose up --build
```

Open <http://localhost:8080>. It works on a phone-sized screen too.

## Test it

```bash
docker compose --profile test run --rm --build backend-tests
```

Test the page in a real browser, with a scripted AI that needs no key:

```bash
docker compose -f docker-compose.yml -f e2e/docker-compose.yml up --build --detach
cd e2e && npm ci && npx playwright install chromium && npm test
```

Measure how well an AI reads replies (uses its real API):

```bash
docker compose run --rm --build evaluate --provider gemini
```

## How well the AI does

| Reader | 12 patients, fields right | New replies, right | Emergencies in new words, stopped |
|---|---|---|---|
| Gemini 3.5 Flash-Lite, in each of 3 runs | 72 of 72 | 29 of 30 | 10 of 10 |
| Simple rules, no AI | 64 of 72 | 16 of 30 | 0 of 10 |

Measured on December 29, 2026, just before the chat learned to follow up on the last check-in.

[Every miss](backend/evaluation/results/gemini.md) is listed, and [the guide](docs/GUIDE.md) explains the test.

## Choose the AI

Set `AI_PROVIDERS` in `.env`. Gemini, Groq, Claude and local models through Ollama are ready to
use, and the next one in the list takes over if one fails.

A free Groq key also gives better speech recognition for the "Speak" button.

## Learn how it works

[docs/GUIDE.md](docs/GUIDE.md) explains the flows, the stack and the design, with diagrams.

## Tools used

- **AI in the tool:** Gemini 3.5 Flash-Lite reads replies, with GPT-OSS 120B on Groq as a backup.
  Whisper large-v3 on Groq turns speech into text.
- **AI assistant:** Claude helped design the tool and write the code, tests and documents.
- **Open source:** FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, React, Vite, Nginx,
  Docker, the Atkinson Hyperlegible font, pytest, Vitest, Playwright, Ruff, mypy and Prettier.
