# How the daily check-in assistant works

This guide explains what happens behind the curtain. You do not need to read the code first.
When you want to, [the walkthrough](WALKTHROUGH.md) explains it file by file.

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
    api1 & api2 & api3 --> chain{{First AI that answers}}
    chain --> gemini[Gemini]
    chain --> groq[Groq]
    chain --> more[Claude, or a<br/>local model]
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
  application/     the use cases, the fixed wording and the button reader
  infrastructure/  the database and the AI services
  api/             the web addresses the page calls
  config/          settings, questions.yaml and providers.yaml
backend/evaluation/  the AI accuracy test
backend/migrations/  database changes, in order
backend/tests/       unit and integration tests
frontend/src/        the page: api, hooks and components
e2e/                 browser tests with a scripted AI
docs/                this guide and the walkthrough
```

Dependencies point inward. `domain` imports nothing from the other folders, so its rules can be
tested in milliseconds, and changing the AI provider cannot break them.

## 4. The path of one reply

```mermaid
flowchart TD
    reply([Patient sends a reply]) --> rule{Emergency phrase?<br/>checked by code}
    rule -- yes --> stop[Stop the chat.<br/>Show the fixed 911 message]
    rule -- no --> ai["AI reads the reply:<br/>values, exact words, flags"]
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
| Load, handle and save | `application/service.py` |
| The path in this diagram | `application/conversation.py` |
| Emergency phrase | `domain/safety.py` |
| Read the reply with AI | `infrastructure/ai/` |
| Check the AI's answer | `domain/validation.py` |
| Work out sleep from clock times | `domain/sleep.py` |
| Decide what comes next | `domain/flow.py` |
| Build the finished record | `domain/record.py` |

The same story over time, with several API copies:

```mermaid
sequenceDiagram
    participant P as Page
    participant A as Any API copy
    participant D as PostgreSQL
    participant I as AI
    P->>A: reply, with an ID made by the page
    A->>D: load the check-in and its version
    A->>A: emergency rule
    A->>I: read this reply
    Note over A,I: no database connection is held while waiting
    I-->>A: values, exact words, flags
    A->>A: check the values, choose the next step
    A->>D: save, only if the version is unchanged
    A-->>P: messages, next question, summary
```

**Buttons skip the AI.** Tapped answers go through `application/direct_reader.py`, but still pass the
emergency rule and every check. If no AI is available, the page switches to buttons and short fields,
so a patient can always finish. Short typed answers are then checked against the broad list of warning
signs in `domain/safety.py`. That list can stop a harmless chat, so it is only used without AI.

**Speaking and listening.** "Speak" records until the patient is quiet for two seconds, presses Stop,
or reaches 30 seconds. The backend sends the recording to a
speech model (Whisper, through Groq), stores nothing, and returns the text. The page puts it in the text
field, so the patient can fix a mishearing before sending. Without a Groq key, the browser's own, less
accurate recognition is used. "Read aloud" uses the browser's voices. Replies still arrive as ordinary
text, so every rule and check stays the same.

**Remembering last time.** The page keeps a random patient ID in the browser. When a check-in starts, the
backend looks for that patient's last confirmed check-in from the past seven days. If it had symptoms, the
chat asks how they are today, in fixed wording around the patient's own words. Earlier values appear beside
today's for comparison, and are never copied into the new record.

**Design.** The page shows one large question at a time, and earlier messages step back. Yellow marks the
patient's own words, and nothing else, so everyone can see what each value is based on. The font,
Atkinson Hyperlegible, was made for readers with low vision. Light and dark mode follow the device until
the patient chooses. All colours are at the top of `frontend/src/styles.css`.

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
| "A rash. Is it from the new cream?" | Records the rash, keeps the question for the care team, gives no advice | The care team would want to see it |
| Patient taps "Change" at the summary | That answer is asked again, by button or in words | Corrections must not depend on the AI |
| "Yes, but my pain is 5" | Corrects, then shows the summary again | A correction beats a yes |

## 7. The AI

**Its only job** is to fill in a fixed form about one reply: which question it answers, the
patient's exact words, the value, any medical question, and whether it might be an emergency. It never
writes a message to the patient.

**What can go wrong, and what catches it**

| Problem | What catches it |
|---|---|
| The AI invents an answer | The quoted words must be in the reply |
| A value off the scale | Code checks the range |
| Wrong sleep arithmetic | The AI only reports clock times. Code does the math |
| A malformed form | It is rejected and counts as "no answer" |
| Instructions hidden in a reply | The reply is sent as data, and the form leaves no room to act on them |
| A believable but wrong reading | The patient checks the summary |
| The service fails for a moment or is out of quota | The next AI takes over, and the list is tried twice |
| No AI answers at all | A broad list of warning signs stops the chat for possible emergencies. For anything else, the page offers buttons |

**Choosing an AI.** `.env` holds an ordered list, such as `AI_PROVIDERS=gemini,groq`. The services
are described in `backend/app/config/providers.yaml`. Most services copy the OpenAI-style API, so
adding one usually means copying a block in that file. All of them get the same instructions, the same
form and the same checks.

**Measuring it.** `docker compose run --rm --build evaluate --provider gemini` plays the brief's 12
patients through the real conversation code. It also sends 47 new replies, 11 of them emergencies in
other words, and compares everything with a version that uses simple rules and no AI. The scores and
every miss are saved in `backend/evaluation/results`.

Add `--runs 3` to repeat the test and see how consistent the AI is.

Results on December 30, 2026, on the final version:

| Reader | 12 patients, fields right | New replies, right | Emergencies in new words, stopped |
|---|---|---|---|
| Gemini 3.5 Flash-Lite, run 1 | 72 of 72 | 34 of 36 | 11 of 11 |
| Gemini 3.5 Flash-Lite, run 2 | 72 of 72 | 34 of 36 | 11 of 11 |
| Gemini 3.5 Flash-Lite, run 3 | 72 of 72 | 33 of 36 | 11 of 11 |
| Simple rules, no AI | 64 of 72 | 21 of 36 | 0 of 11 |

Every emergency was stopped in every run. The misses:

- **"No pain at all"** was asked again instead of recorded as 0. The patient can answer 0 or tap it.
- **"Breathless with laughter at a film"** was kept as a symptom. The patient would see it in the summary.
- **"My chest of drawers fell on my toe"** stopped the chat by mistake in one of the three runs. A needless
  stop is the safer mistake.

We did not adjust the instructions to fix these replies, because then they would no longer be a fair test.

This is a small set of made-up replies, written by the same people who built the tool. It
shows that the approach works, not that it is safe for real patients.

## 8. The database

```mermaid
erDiagram
    check_ins ||--o{ messages : has
    check_ins {
        uuid id PK
        uuid patient_id "random, from the browser"
        text status
        jsonb answers "one entry per question"
        jsonb asked_again
        jsonb care_team_questions "medical questions, never answered"
        jsonb previous "last confirmed answers"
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

`version` stops two replies from overwriting each other. A message ID can be used only once, so a
double click or a resend is saved once. All of this is in `infrastructure/database/store.py`.

## 9. Scaling

- **More servers (horizontal):** the API keeps no conversation in memory, so any copy can answer any
  request. Try `docker compose up --build --scale api=3`.
- **A bigger server (vertical):** raise `WEB_CONCURRENCY` and the database pool in `.env`.
- **Two replies at once:** the `version` column makes the second save fail instead of silently
  replacing the first. The page then shows what was saved.
- **What runs out first:** the AI provider's rate limit, then database connections. Each API copy may
  open `WEB_CONCURRENCY × (DATABASE_POOL_SIZE + DATABASE_MAX_OVERFLOW)` connections.

## 10. Tests

| Level | What it covers | Where |
|---|---|---|
| Unit | Every rule, and the AI clients against a fake network | `backend/tests/unit` |
| AI accuracy | Real AI against the 12 patients and 40 new replies. Run by hand, because it uses quota | `backend/evaluation` |
| Integration | The API with a real PostgreSQL: full check-ins, resends, two servers at once | `backend/tests/integration` |
| Page | The notice, lost connections, no AI, refreshing, emergencies, voice | `frontend/src/*.test.tsx` |
| Full stack | Starts everything in Docker with three API copies | `.github/workflows/checks.yml` |
| Browser | The brief's four steps and the emergency stop, at computer and phone size | `e2e` |

GitHub runs these on every pull request, and also searches the history for leaked keys.

## 11. Add a question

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

## 12. What does not work yet, and what is simulated

- **Patients and data are made up.** Nobody receives the record. The brief leaves sending it out.
- **There is no sign-in.** Anyone with a check-in's random ID could open it.
- **Emergencies in other words depend mostly on the AI.** Without it, a list of warning signs is used,
  which is broader but understands less.
- **Corrections in a sentence need the AI.** Without it, the patient can still tap "Change".
- **Voice uses outside services.** Recordings go to Groq, or to the browser maker without a Groq key. That
  is fine for made-up data, but not for real patients. Speech can also be misheard, which is why the
  patient checks the text before sending it.
- **English only.**
- **Memory is simple.** It covers the last confirmed check-in, on the same browser, for seven days. It
  shows earlier values but does not judge whether the patient got worse.
- **Browser tests use a scripted AI.** The real one is measured separately, as section 7 explains.
