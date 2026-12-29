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

Open <http://localhost:8080>.

## Test it

```bash
docker compose --profile test run --rm --build backend-tests
```

Measure how well an AI reads replies (uses its real API):

```bash
docker compose run --rm --build evaluate --provider gemini
```

## Choose the AI

Set `AI_PROVIDERS` in `.env`. Gemini, Groq, Claude and local models through Ollama are ready to
use, and the next one in the list takes over if one fails.

## Learn how it works

[docs/GUIDE.md](docs/GUIDE.md) explains the flows, the stack and the design, with diagrams.

## Tools used

- **AI assistant:** Claude helped design the tool and write the code, tests and documents.
- **Open source:** FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, React, Vite, Nginx,
  Docker, pytest, Vitest, Ruff, mypy and Prettier.
