# Annotated walkthrough

This document explains the project file by file, and follows one real reply through the code. Read
[the guide](GUIDE.md) first if you want to know what the tool does and why.

**Contents:** [The big picture](#1-the-big-picture) ·
[Follow one reply](#2-follow-one-reply-through-the-code) ·
[Other flows](#3-the-other-flows) ·
[Backend files](#4-backend-files) ·
[Page files](#5-page-files) ·
[Everything else](#6-everything-else) ·
[Where to change what](#7-where-to-change-what)

## 1. The big picture

The project has two programs: the **page** (React, in the browser) and the **API** (Python, on the
server). The API has four layers. Arrows mean "uses".

```mermaid
flowchart TB
    subgraph browser [Browser]
        page[Page<br/>frontend/src]
    end
    subgraph server [API: backend/app]
        api[api<br/>web addresses]
        application[application<br/>use cases]
        domain[domain<br/>rules]
        infrastructure[infrastructure<br/>database and AI]
    end
    page -- "HTTP, JSON" --> api
    api --> application
    application --> domain
    infrastructure --> application
    infrastructure --> domain
    infrastructure --> db[(PostgreSQL)]
    infrastructure --> ai{{Gemini, Groq, ...}}
```

`domain` uses nothing else. `application` says what it needs from a database and an AI (`store.py`,
`reader.py`, `transcriber.py`), and `infrastructure` provides it. `main.py` plugs the pieces together. That
is why the rules can be tested without a database or an AI, and why the AI can be swapped.

## 2. Follow one reply through the code

The patient has answered mood, pain and sleep. The chat asks about symptoms, and the patient sends:

> A rash on my arm. Is it from the new cream?

```mermaid
sequenceDiagram
    autonumber
    participant P as Page<br/>useCheckIn.ts
    participant R as api/<br/>check_ins.py
    participant S as application/<br/>service.py
    participant C as application/<br/>conversation.py
    participant A as infrastructure/ai/<br/>chain.py
    participant F as domain/<br/>flow.py
    participant D as infrastructure/<br/>database/store.py
    P->>R: POST /api/check-ins/{id}/replies
    R->>S: reply()
    S->>D: load()
    S->>C: handle_reply()
    C->>C: contains_emergency_phrase(): no
    C->>A: read()
    A-->>C: ReplyUnderstanding
    C->>F: apply_reply()
    F->>F: validate_finding(): accepted
    F-->>S: Step (new state and prompts)
    S->>D: save(), if the version is unchanged
    S-->>R: StoredCheckIn
    R-->>P: CheckInResponse
```

**1. The page sends it.** `ReplyForm.tsx` hands the text to `reply()` in `useCheckIn.ts`. That gives the
message a random ID and sends it with `sendReply()` from `api/checkIns.ts`:

```json
{ "id": "5f0c...", "text": "A rash on my arm. Is it from the new cream?", "mode": "written" }
```

**2. The API receives it.** `send_reply()` in `api/check_ins.py`. Before it runs, `ReplyRequest` in
`api/schemas.py` has already refused empty texts and texts over 1,000 characters.

**3 and 4. The service loads the check-in.** `CheckInService.reply()` in `application/service.py`. If this
message ID is already saved, it returns what it has: the reply was sent twice.

**5. The emergency rule runs first.** `contains_emergency_phrase()` in `domain/safety.py`. If it matched, the
AI would never be called.

**6 and 7. The AI reads it.** `ReaderChain.read()` in `infrastructure/ai/chain.py` asks the first AI in the
list, then the next if it fails. The AI may only fill in this form (`infrastructure/ai/reading.py`):

```json
{
  "findings": [
    { "question_key": "symptoms", "quote": "A rash on my arm", "outcome": "answered",
      "number": null, "asleep_at": null, "awake_at": null, "minutes_awake": null }
  ],
  "possible_emergency": false,
  "medical_questions": ["Is it from the new cream?"],
  "summary_response": "unclear"
}
```

**8. The rules decide.** `apply_reply()` in `domain/flow.py`:

- `possible_emergency` is false, so the chat goes on.
- `_keep_medical_questions()` saves the question for the care team.
- The medical question also adds a `MEDICAL_ADVICE` prompt, so the chat will refuse politely.

**9. The code checks the AI.** `validate_finding()` in `domain/validation.py` asks `find_quote()` whether
"A rash on my arm" is really in the reply. It is, so the symptom is accepted. If it were not, the finding
would be thrown away and the chat would ask again.

**10. Nothing is left to ask**, so `_ask_next()` changes the status to `awaiting_confirmation` and adds a
`SUMMARY` prompt. The result is a `Step`: the new state, plus what to say next.

**11. The service saves it.** `application/messages.py` turns the prompts into fixed sentences. Then
`save()` in `infrastructure/database/store.py` writes the new state and messages together, but only if
nobody else changed the check-in in the meantime.

**12 and 13. The page shows it.** `CheckInResponse.build()` creates the answer, `useCheckIn` stores it, and
React draws `SummaryCard.tsx`, with the patient's words in yellow.

## 3. The other flows

| Flow | Path through the code |
|---|---|
| **Starting** | `StartScreen.tsx` → `start_check_in()` → `CheckInService.start()` → `load_last_confirmed()` → `flow.start()` |
| **Following up on last time** | `flow.start()` keeps the earlier values in `previous`. `_wording()` in `messages.py` then uses `ask_follow_up` from `questions.yaml` |
| **Emergency** | `contains_emergency_phrase()`, or `possible_emergency` from the AI → `flow.stop_for_emergency()` → `EmergencyPanel.tsx` |
| **Tapping a button** | `QuickAnswers.tsx` sends `mode: "direct"` → `DirectReader` reads it instead of an AI. All checks still run |
| **Unclear answer** | `apply_reply()` finds no valid answer → `ASK_AGAIN` once → then the answer stays empty |
| **Correcting in words** | `flow.apply_summary_reply()`. A correction always beats a "yes" |
| **Correcting with "Change"** | `SummaryCard.tsx` sends `change_key` → `handle_reply(change=...)` → the same checks |
| **Confirming** | "Yes" → `flow.confirm()` → `build_record()` in `domain/record.py` |
| **No AI answers** | `ReaderUnavailableError` → `contains_warning_sign()` may stop the chat → otherwise code 503 → the page offers buttons and short fields |
| **Speaking** | `useDictation.ts` → `useRecordedSpeech.ts` → `api/speech.py` → `infrastructure/ai/speech.py` → the text appears in the field, to be checked and sent |
| **Refreshing the page** | `savedCheckIn.ts` remembers the ID → `get_check_in()` |

What happens when the API starts: `create_app()` in `main.py` reads the settings, the questions and the AI
list, and stops with a clear message if something is missing. It then opens the database connections and
adds the web addresses.

## 4. Backend files

Everything here is in `backend/app`.

### domain: the rules

| File | What it does |
|---|---|
| `models.py` | The basic vocabulary: `Question`, `Answer`, `CheckIn` and its status. A `CheckIn` never changes. Every rule returns a new copy |
| `understanding.py` | What an AI may claim about a reply: `Finding`, `ReplyUnderstanding` |
| `safety.py` | The emergency phrases, the broader warning signs used without AI, and the fixed 911 text |
| `text.py` | `normalize()` evens out spelling differences. `find_quote()` checks that words are really in a reply |
| `sleep.py` | Works out hours of sleep from clock times |
| `validation.py` | Accepts or throws away each claim of the AI |
| `flow.py` | The heart of the project: what happens after every reply |
| `record.py` | Builds the finished record in the format of the brief |

### application: the use cases

| File | What it does |
|---|---|
| `service.py` | Start, get and reply. Handles double sends and two replies at once |
| `conversation.py` | The order for one reply: emergency rule, AI, rules |
| `messages.py` | Every sentence the chat says, except the questions |
| `direct_reader.py` | Reads buttons and short fields without AI |
| `reader.py`, `store.py`, `transcriber.py` | What the application needs from an AI, a database and a speech service |

### infrastructure: the outside world

| File | What it does |
|---|---|
| `ai/prompt.py` | The instructions sent to every AI |
| `ai/reading.py` | The form every AI fills in |
| `ai/openai_compatible.py` | Talks to Gemini, Groq, Ollama and similar services |
| `ai/claude.py` | Talks to Claude |
| `ai/chain.py` | Tries the AIs in order, twice |
| `ai/speech.py` | Turns a recording into text |
| `ai/factory.py` | Builds the AIs chosen in `.env` |
| `database/tables.py` | The two tables, `check_ins` and `messages` |
| `database/store.py` | Loads and saves check-ins |
| `database/engine.py` | The database connections |

### api and config

| File | What it does |
|---|---|
| `api/check_ins.py` | Start, get and reply: the addresses the page calls |
| `api/speech.py` | Receives recordings, and never stores them |
| `api/schemas.py` | The shape of every request and response |
| `api/errors.py` | Turns errors into web responses, in one place |
| `api/health.py` | Tells Docker whether the API is ready |
| `config/questions.yaml` | The questions, their order and their wording. `questions.py` checks it |
| `config/providers.yaml` | The AI services. `providers.py` checks it |
| `config/settings.py` | Reads the settings from `.env` |
| `main.py` | Plugs everything together |

## 5. Page files

Everything here is in `frontend/src`. This is what contains what on the screen:

```mermaid
flowchart TD
    App --> PrototypeNotice
    App --> Header --> ReadAloudButton
    App --> StartScreen
    App --> Chat
    App --> ProblemNotice
    Chat --> EmergencyPanel
    Chat --> Progress
    Chat --> MessageList
    Chat --> AnswerInput
    Chat --> SummaryCard
    Chat --> RecordCard
    AnswerInput --> QuickAnswers
    AnswerInput --> ReplyForm
    SummaryCard --> AnswerTable
    SummaryCard --> CareTeamQuestions
    SummaryCard -- after Change --> AnswerInput
    RecordCard --> AnswerTable
    RecordCard --> CareTeamQuestions
```

| File | What it does |
|---|---|
| `App.tsx` | Chooses between the start page and the chat |
| `hooks/useCheckIn.ts` | Holds the check-in, sends replies, and handles lost connections and a missing AI |
| `components/Chat.tsx` | Shows the right parts for the current status, and scrolls to the important one |
| `components/SummaryCard.tsx` | Summary, "Change" buttons and confirmation |
| `components/ReplyForm.tsx` | The text field with "Speak" and "Send" |
| `hooks/useDictation.ts` | Chooses between recording (`useRecordedSpeech.ts`) and the browser's own recognition (`useBrowserSpeech.ts`) |
| `hooks/silence.ts` | Notices when the patient stops speaking |
| `hooks/useReadAloud.ts` | Reads new messages aloud |
| `hooks/useTheme.ts` | Light and dark mode |
| `hooks/savedCheckIn.ts`, `hooks/savedPatient.ts` | Remember the open check-in and the random patient ID |
| `api/checkIns.ts`, `api/speech.ts` | The only files that call the API |
| `styles.css` | The whole look. All colours are at the top |

The page contains no rules about answers or emergencies. It shows what the API returns.

## 6. Everything else

| Path | What it does |
|---|---|
| `docker-compose.yml` | Starts the database, the table changes, the API and the page, in that order |
| `backend/migrations/versions/` | Table changes, in order. They run by themselves at every start |
| `backend/tests/unit/` | Tests of single rules. No database, no AI |
| `backend/tests/integration/` | Tests with a real database |
| `backend/evaluation/` | The accuracy test: `patients.yaml` and `new_replies.yaml` hold the cases, `runner.py` plays them, `keyword_reader.py` is the version without AI, `report.py` writes the results |
| `e2e/` | Whole conversations in a real browser. `fake-ai.mjs` plays the AI |
| `.github/workflows/checks.yml` | Runs all tests on GitHub, and looks for leaked keys |

## 7. Where to change what

| To change | Edit |
|---|---|
| A question, its wording or its range | `backend/app/config/questions.yaml` |
| Another sentence of the chat | `backend/app/application/messages.py` |
| The emergency phrases or the 911 text | `backend/app/domain/safety.py` |
| How often the chat asks again | `apply_reply()` in `backend/app/domain/flow.py` |
| How the AI is instructed | `backend/app/infrastructure/ai/prompt.py`, then run the accuracy test again |
| Which AI is used | `AI_PROVIDERS` in `.env` |
| A new AI service | `backend/app/config/providers.yaml` |
| How many days the chat remembers | `_REMEMBER_FOR` in `backend/app/application/service.py` |
| Colours and sizes | `frontend/src/styles.css` |

After a change, run `docker compose up --build --detach` and refresh the page.
