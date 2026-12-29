# Daily check-in assistant

A short, friendly chat that asks a patient at home about mood, pain, sleep and
symptoms, then turns the replies into a record that the patient confirms.

> **Hackathon prototype. Not a medical device. It gives no medical advice and
> uses made-up data only.**

## Start it

You need Docker with Compose.

```bash
cp .env.example .env      # then change the password inside
docker compose up --build
```

Open <http://localhost:8080>.

## Test it

```bash
docker compose --profile test run --rm --build backend-tests
```

## Learn how it works

[docs/GUIDE.md](docs/GUIDE.md) explains the flows, the stack and the design, with diagrams.

## Tools used

- **AI assistant:** Claude helped design the tool and write the code, tests and documents.
- **Open source:** FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, React, Vite, Nginx,
  Docker, pytest, Vitest, Ruff, mypy and Prettier.
