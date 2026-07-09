# AI-First CRM · HCP Module — Log Interaction Screen

A working prototype of the **Log Interaction Screen** for an AI-first CRM's Healthcare
Professional (HCP) module. Field reps can log interactions either through a
**structured form** or a **conversational chat interface** backed by a **LangGraph**
agent running on **Groq** (`gemma2-9b-it`, with `llama-3.3-70b-versatile` available for
heavier reasoning).

```
React + Redux Toolkit  ──►  FastAPI  ──►  LangGraph Agent  ──►  Groq LLM
      (frontend)              (backend)      (5 tools)         (gemma2-9b-it)
                                  │
                            SQLAlchemy ──► Postgres / MySQL / SQLite
```

---

## 1. What's in this repo

```
hcp-crm/
├── backend/                  FastAPI service
│   ├── app/
│   │   ├── main.py           App entrypoint, CORS, routers, /api/seed demo data
│   │   ├── config.py         Settings (reads .env)
│   │   ├── database.py       SQLAlchemy engine/session
│   │   ├── models.py         HCP, Interaction, ChatMessage tables
│   │   ├── schemas.py        Pydantic request/response models
│   │   ├── routers/
│   │   │   ├── hcps.py           CRUD for HCPs
│   │   │   ├── interactions.py   CRUD for interactions (structured form path)
│   │   │   └── chat.py           Drives the LangGraph agent (chat path)
│   │   └── agent/
│   │       ├── llm.py        Groq LLM helpers (entity extraction, next-best-action)
│   │       ├── tools.py      The 5 LangGraph tools
│   │       └── graph.py      The LangGraph StateGraph (agent + tool node)
│   └── requirements.txt
└── frontend/                 React + Redux Toolkit UI
    └── src/
        ├── App.jsx                    Layout: HCP rail, form/chat toggle, timeline
        ├── components/
        │   ├── StructuredForm.jsx     Structured logging form
        │   ├── ChatInterface.jsx      Conversational logging UI
        │   └── InteractionTimeline.jsx  Right-hand history panel
        ├── store/                     Redux slices (hcps, interactions, chat)
        └── api/api.js                 Axios client
```

---

## 2. The LangGraph agent

### Role of the agent

The agent sits between the rep's free-form chat message and the CRM's structured
tables. On every turn it reads the running conversation, decides — via native Groq
tool-calling — whether the rep wants to **log**, **edit**, **look up history for**,
**schedule a follow-up on**, or **get a recommendation about** an HCP interaction,
executes the matching tool, observes the structured result, and turns it back into a
short natural-language confirmation. It loops back through the LLM if a request needs
more than one tool (e.g. "log this visit and tell me what to do next"), and asks a
clarifying question instead of guessing when the request is ambiguous (e.g. which HCP,
which interaction ID). This makes the chat interface a true alternative to the form: the
agent does the structuring work a rep would otherwise do by hand.

Implementation: `backend/app/agent/graph.py` builds a small `StateGraph` with two nodes
— `agent` (the Groq LLM, bound to the 5 tools) and `tools` (a `ToolNode` that executes
whichever tool the LLM called) — connected in a loop via `tools_condition`, which is the
standard LangGraph ReAct-style pattern.

### The 5 tools (`backend/app/agent/tools.py`)

| # | Tool | What it does |
|---|------|---------------|
| 1 | **`log_interaction`** | Resolves the HCP by name, sends the rep's raw free-text notes to the LLM (`gemma2-9b-it`) to extract structured fields — interaction type, topics discussed, products discussed, samples provided, sentiment, follow-up date/notes, and a one-line summary — then writes a new `Interaction` row. This is the LLM-powered summarization/entity-extraction path. |
| 2 | **`edit_interaction`** | Lets the rep correct or update a single field (topics, notes, sentiment, interaction type, follow-up notes/date) on an already-logged interaction by ID, e.g. *"change the sentiment on interaction 12 to Positive."* |
| 3 | **`get_hcp_history`** | Retrieves the N most recent interactions for an HCP so the rep (or the agent itself, before logging) has context on what was discussed last time. |
| 4 | **`schedule_followup`** | Attaches or updates a follow-up date/notes on a logged interaction — *"remind me to follow up with Dr. Sharma in two weeks about the trial data."* |
| 5 | **`suggest_next_best_action`** | Uses the LLM (`llama-3.3-70b-versatile`) to reason over an HCP's tier and recent interaction history and propose a concrete next engagement step — talking points, samples to bring, timing. |

All five tools are plain Python functions decorated with `@tool` from
`langchain_core.tools`, so they're usable both inside the LangGraph agent and, if
needed, from any other LangChain-compatible runtime.

---

## 3. Prerequisites

- **Python** 3.11+
- **Node.js** 18+ and npm
- A **Groq API key** — create one for free at https://console.groq.com/keys
- A database: the project defaults to **SQLite** (zero setup, a `.db` file is created
  automatically) — or point `DATABASE_URL` at **Postgres** or **MySQL** if you have one
  running.

---

## 4. Steps to run

### 4.1 Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# then open .env and paste your real GROQ_API_KEY
# (DATABASE_URL can stay as the default sqlite:///./hcp_crm.db)

uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://localhost:8000` (interactive docs at
`http://localhost:8000/docs`). Tables are created automatically on first run.

Seed a few demo HCPs (optional, also called automatically by the frontend on load):

```bash
curl -X POST http://localhost:8000/api/seed
```

### 4.2 Frontend

In a second terminal:

```bash
cd frontend
npm install

cp .env.example .env
# VITE_API_BASE=http://localhost:8000  (already the default)

npm run dev
```

Open `http://localhost:5173`. Pick an HCP from the left rail, then log an interaction
either via **Structured Form** or **AI Chat**.

### 4.3 Using Postgres or MySQL instead of SQLite

Postgres:
```
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/hcp_crm
```
MySQL:
```
DATABASE_URL=mysql+pymysql://root:root@localhost:3306/hcp_crm
```
Create the empty database first (e.g. `createdb hcp_crm` / `CREATE DATABASE hcp_crm;`);
the app will create the tables on startup.

---

## 5. Trying the chat agent

With both servers running, switch to the **AI Chat** tab for an HCP and try:

- *"I met Dr. Sharma today, discussed Cardiovax dosing for elderly patients, left 2
  samples, she was positive and wants a follow-up in 2 weeks"* → calls `log_interaction`
- *"What's my history with this HCP?"* → calls `get_hcp_history`
- *"Edit interaction 1, change sentiment to Positive"* → calls `edit_interaction`
- *"Remind me to follow up in 10 days about the new trial data"* → calls `schedule_followup`
- *"What should I do next with this HCP?"* → calls `suggest_next_best_action`

Each assistant reply shows a small chip for any tool(s) it called, so tool usage is
visible during a demo/recording.

---

## 6. Design notes

- **Structured form vs. chat are two front doors to the same data model** — both paths
  ultimately create/update the same `Interaction` rows, so reporting and history are
  consistent regardless of how a rep chose to log.
- **Chat history is persisted per `session_id`** (`chat_messages` table) so the agent has
  short-term memory across turns within a session.
- **The LLM never talks to the user directly for structured writes** — it only ever
  produces tool calls / tool-result summaries, so the CRM's data always goes through
  validated Pydantic/SQLAlchemy paths rather than free-form model output.
- Typography uses **Google Inter** throughout, loaded via Google Fonts in `index.html`.
