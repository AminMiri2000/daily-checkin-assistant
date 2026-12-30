# Daily check-in assistant

A short, friendly chat that asks a patient at home about mood, pain, sleep and
symptoms, then turns the replies into a record that the patient confirms.

> **Hackathon prototype. Not a medical device. It gives no medical advice and
> uses made-up data only.**

## Start it

You need [Docker](https://docs.docker.com/get-started/get-docker/) with Compose, Git, and a free AI key.
Nothing else has to be installed.

**1. Get the code.** Replace the address with the one of this repository.

```bash
git clone <address-of-this-repository>
cd daily-checkin-assistant
```

**2. Create your settings file.**

```bash
cp .env.example .env
```

**3. Open `.env` in a text editor and fill in these lines.**

| Line | What to enter |
|---|---|
| `POSTGRES_PASSWORD=` | Any password you make up, with letters and digits only |
| `GEMINI_API_KEY=` | A free key from [Google AI Studio](https://aistudio.google.com/apikey) |
| `GROQ_API_KEY=` | Optional. A free key from [Groq](https://console.groq.com/keys), for a backup AI and better speech recognition |
| `AI_PROVIDERS=` | Leave `gemini`, or use `gemini,groq` if you added a Groq key |

**4. Start it.** The first start takes a few minutes, because it downloads and builds everything.

```bash
docker compose up --build --detach
```

**5. Open <http://localhost:8080>** and press "Start my check-in". Try answering pain with `12`: the chat
asks again.

To stop it, run `docker compose down`. Your check-ins are kept for the next start.

### If something goes wrong

| What you see | What to do |
|---|---|
| `Copy .env.example to .env first` | Do step 2 |
| `dependency failed to start`, about the `api` container | Run `docker compose logs api`. If it says `Set GEMINI_API_KEY in .env`, do step 3 |
| `port is already allocated` | Set `WEB_PORT=8081` in `.env`, start again, and open <http://localhost:8081> |
| The page says "I can't read sentences right now" | The AI did not answer. Check the key and your internet connection, or use the buttons |
| `password authentication failed` in the logs | The password changed after the first start. `docker compose down --volumes` deletes the saved check-ins and starts fresh |

## Test it

Run these from the main folder. The first two need no AI key.

**Rules, API and database** (they use their own throwaway database):

```bash
docker compose --profile test run --rm --build backend-tests
```

**The page in a real browser**, with a scripted AI. This one also needs Node.js 22 or newer:

```bash
docker compose -f docker-compose.yml -f e2e/docker-compose.yml up --build --detach
cd e2e
npm ci
npx playwright install chromium
npm test
cd ..
docker compose up --build --detach   # back to the real AI
```

**How well an AI reads replies.** This sends about 100 requests to the real AI and takes about 11 minutes:

```bash
docker compose run --rm --build evaluate --provider gemini
```

## How well the AI does

| Reader | 12 patients, fields right | New replies, right | Emergencies in new words, stopped |
|---|---|---|---|
| Gemini 3.5 Flash-Lite, run 1 | 72 of 72 | 34 of 36 | 11 of 11 |
| Gemini 3.5 Flash-Lite, run 2 | 72 of 72 | 34 of 36 | 11 of 11 |
| Gemini 3.5 Flash-Lite, run 3 | 72 of 72 | 33 of 36 | 11 of 11 |
| Simple rules, no AI | 64 of 72 | 21 of 36 | 0 of 11 |

Measured on December 30, 2026, on the final version.

[Every miss](backend/evaluation/results/gemini.md) is listed, and [the guide](docs/GUIDE.md) explains the test.

## Choose the AI

Set `AI_PROVIDERS` in `.env`. Gemini, Groq, Claude and local models through Ollama are ready to
use, and the next one in the list takes over if one fails.

A free Groq key also gives better speech recognition for the "Speak" button.

## Learn how it works

- [The guide](docs/GUIDE.md) explains what the tool does and why it is built this way, with diagrams.
- [The walkthrough](docs/WALKTHROUGH.md) explains every file, and follows one reply through the code.

## Tools used

- **AI in the tool:** Gemini 3.5 Flash-Lite reads replies, with GPT-OSS 120B on Groq as a backup.
  Whisper large-v3 on Groq turns speech into text.
- **AI assistant:** Claude helped design the tool and write the code, tests and documents.
- **Open source:** FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, React, Vite, Nginx,
  Docker, the Atkinson Hyperlegible font, pytest, Vitest, Playwright, Ruff, mypy and Prettier.
