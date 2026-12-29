# How the daily check-in assistant works

This guide explains what happens behind the curtain. You do not need to read the code first.

**Progress:** parts marked 🔜 are designed but not built yet.

## 1. What it does

Care teams cannot call every patient every day. This chat asks a patient about mood, pain,
sleep and symptoms, and turns the replies into a short record for the care team.

One idea shapes the whole design:

> **AI only understands the patient's words. Plain code decides everything else.**

Code decides when to stop for an emergency, which question comes next, whether a value is
valid and what is saved. That keeps the tool predictable and easy to test.

## 2. The parts

```mermaid
flowchart LR
    patient([Patient's browser]) --> nginx[Nginx<br/>serves the page,<br/>spreads the traffic]
    nginx --> api1[API copy 1]
    nginx --> api2[API copy 2]
    nginx --> api3[API copy ...]
    api1 & api2 & api3 --> db[(PostgreSQL)]
    api1 & api2 & api3 -. "🔜" .-> ai[Claude API]
```

| Part | Choice | Why |
|---|---|---|
| API | Python, FastAPI | Most waiting is for the AI. Async code serves other patients meanwhile. |
| Checks on data | Pydantic | Clear, typed rules for everything that comes in |
| Database | PostgreSQL, SQLAlchemy, Alembic | Several API copies can share it safely |
| Page | React, TypeScript, Vite | Each screen is a small part that can be tested alone |
| Web server | Nginx | Serves the page and spreads requests over the API copies |
| Running it | Docker Compose | One command starts everything, the same way on every computer |

## 3. The folders

```
backend/app/
  domain/          the rules. No web, no database, no AI
  application/     🔜 the use cases: start, reply, correct, confirm
  infrastructure/  the database, and 🔜 the AI provider
  api/             the web addresses the page calls
  config/          settings and questions.yaml
backend/migrations/  database changes, in order
backend/tests/       unit and integration tests
frontend/src/        the page
docs/                this guide
```

Dependencies point inward. `domain` imports nothing from the other folders, so its rules can be
tested in milliseconds, and changing the AI provider cannot break them.

## 4. The path of one reply

```mermaid
flowchart TD
    reply([Patient sends a reply]) --> rule{Emergency phrase?<br/>checked by code}
    rule -- yes --> stop[Stop the chat.<br/>Show the fixed 911 message]
    rule -- no --> ai["🔜 AI reads the reply:<br/>values, exact words, flags"]
    ai --> flag{Emergency said<br/>in other words?}
    flag -- yes --> stop
    flag -- no --> check{Are the words really<br/>in the reply, and is the<br/>value allowed?}
    check -- yes --> save[Keep the answer]
    check -- no --> asked{Asked again<br/>already?}
    asked -- no --> again[Ask again, once]
    asked -- yes --> empty[Leave it empty.<br/>Never guess]
    save --> next[Next question,<br/>or the summary]
    empty --> next
```

| Step | File |
|---|---|
| Emergency phrase | `domain/safety.py` |
| Check the AI's answer | `domain/validation.py` |
| Work out sleep from clock times | `domain/sleep.py` |
| Decide what comes next | `domain/flow.py` |
| Build the finished record | `domain/record.py` |

## 5. The states of a check-in

```mermaid
stateDiagram-v2
    [*] --> in_progress
    in_progress --> in_progress: next question, or ask again
    in_progress --> awaiting_confirmation: every question settled
    awaiting_confirmation --> awaiting_confirmation: patient corrects something
    awaiting_confirmation --> confirmed: patient agrees
    in_progress --> stopped_emergency: emergency
    awaiting_confirmation --> stopped_emergency: emergency
    confirmed --> [*]
    stopped_emergency --> [*]
```

A stopped chat stays stopped. It keeps the answers given so far, but is never confirmed.

## 6. Rules worth knowing

| Situation | What happens | Why |
|---|---|---|
| "No chest pain today" | The chat stops | The brief's rule is literal. A needless stop is safer than a missed one. |
| "I cant breathe", with no apostrophe | The chat stops | Spelling, spacing and apostrophes are evened out first |
| Pain is "12" | Asks again | It is not on the scale |
| "I'd rather not say" | Left empty, no second question | A refusal is an answer |
| Still unclear the second time | Left empty | The record must not hold guesses |
| Several answers in one reply | Those number questions are skipped | Nobody likes repeating themselves |
| A symptom mentioned early | Kept, and symptoms are still asked | There may be more to tell |
| "Yes, but my pain is 5" | Corrects, then shows the summary again | A correction beats a yes |

## 7. The database

```mermaid
erDiagram
    check_ins ||--o{ messages : has
    check_ins {
        uuid id PK
        text status
        jsonb answers "one entry per question"
        jsonb asked_again
        int version "stops lost updates"
        timestamptz created_at
        timestamptz updated_at
    }
    messages {
        uuid id PK "made by the browser for patient messages"
        uuid check_in_id FK
        int position "order in the chat"
        text author
        text kind
        text body
        timestamptz created_at
    }
```

The tables exist. 🔜 The code that saves check-ins to them comes with the API.

## 8. Scaling

- **More servers (horizontal):** the API keeps no conversation in memory, so any copy can answer any
  request. Try `docker compose up --build --scale api=3`.
- **A bigger server (vertical):** raise `WEB_CONCURRENCY` and the database pool in `.env`.
- **Two replies at once:** 🔜 the `version` column makes the second save fail instead of silently
  replacing the first.
- **What runs out first:** the AI provider's rate limit, then database connections. Each API copy may
  open `WEB_CONCURRENCY × (DATABASE_POOL_SIZE + DATABASE_MAX_OVERFLOW)` connections.

## 9. Tests

| Level | What it covers | Where |
|---|---|---|
| Unit | Every rule in `domain`, including sample patients from the brief | `backend/tests/unit` |
| Integration | Real PostgreSQL: database changes and health checks | `backend/tests/integration` |
| Page | The required notice is shown word for word | `frontend/src/*.test.tsx` |
| Full stack | Starts everything in Docker with three API copies | `.github/workflows/checks.yml` |
| 🔜 Browser | The whole conversation, as a patient sees it | |
| 🔜 AI accuracy | Real AI against the 12 patients and new replies | |

GitHub runs these on every pull request, and also searches the history for leaked keys.

## 10. Add a question

Open `backend/app/config/questions.yaml`, copy a block and change it:

```yaml
- key: appetite
  kind: scale
  label: Appetite
  ask: How is your appetite, from 1 (none) to 5 (normal)?
  ask_again: "Could you give me one number, from 1 (none) to 5 (normal)?"
  ai_hint: "1 is no appetite, 5 is normal"
  minimum: 1
  maximum: 5
```

Restart with `docker compose up --build`. No other code or database change is needed. A mistake in
the file stops the app at startup and names the problem. One test lists the brief's four questions,
so update it if you keep the new one.

## 11. What does not work yet

- The chat, the AI and saving a check-in. The rules behind them are built and tested.
- There is no sign-in, and nobody receives the record. The brief leaves both out.
