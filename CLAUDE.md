# CLAUDE.md — VentureTable

AI restaurant-launch advisor. An investor describes a restaurant idea, gets a location analysis backed by real NYC open data, chats with an advisor that only speaks from that data, and exports a business plan as PDF/JSON.

This is a **university course project** that will be presented and demoed. Priorities, in order:

1. The demo works on first run, with no setup and no internet.
2. The architecture is easy to explain (layers, DataConnector plugin, grounded LLM).
3. Every number shown to the user is traceable to a source and date.

Source spec: `VentureTable-Restaurant-Planning.pdf`. Where this file and the PDF disagree, **this file wins** (it records decisions made after review).

---

## Scope

### In (MVP)

| ID | Feature |
|----|---------|
| FR-01 | Register, log in, create a "venture" (one restaurant idea) |
| FR-02 | Guided intake: cuisine, budget, target customers, seats, preferred boroughs |
| FR-03 | Location analysis: same-cuisine competitors within a radius, their grades, local median income |
| FR-04 | Map view of competitors and candidate areas |
| FR-05 | AI advisor chat that answers from the venture's data and analysis |
| FR-06 | Business plan generation: concept, market, location, menu ideas, start-up cost, risks |
| FR-07 | Export plan as **PDF and JSON** |

### Out (do not build unless asked)

- Celery, Redis, nightly sync, change log (FR-09)
- DOCX export
- Compare-3-locations (FR-08)
- Financial forecasting / loans (FR-11)
- Real second-city connector (FR-10) — only a tiny mock Egypt connector (see Plugin model)
- Arabic UI, RTL, Arabic PDF

---

## Architecture

Modular monolith, layered. Each layer depends only on the layer below.

```
Presentation   single-file HTML (intake wizard, map, chat, plan viewer)
API            FastAPI REST /api/v1, JWT auth, OpenAPI 3.1
Application    VentureService, AnalysisService, AdvisorService, PlanGenerator
Domain         Venture, Competitor, AreaStats, BusinessPlan, Citation (pure Python, no I/O)
Infrastructure Repository implementations, DataConnector plugins, LLM client, exporters
```

Rules:

- Domain has no imports from FastAPI, SQL drivers, or HTTP clients.
- Application talks to storage only through `Repository` interfaces and to data sources only through `DataConnector`.
- Adding a new city = one new connector in infrastructure. Domain and application do not change.

### Suggested layout

```
venturetable/
  CLAUDE.md
  README.md
  requirements.txt
  main.py                      # uvicorn entrypoint, mounts static frontend
  app/
    api/                       # routers, schemas, auth, error handlers (RFC 9457)
    application/               # services
    domain/                    # entities, value objects, rules
    infrastructure/
      repositories/            # sqlite_repo.py (default), postgis_repo.py (swappable)
      connectors/              # base.py, nyc_socrata.py, egypt_mock.py
      llm/                     # openai-compatible client
      export/                  # html template -> PDF, JSON
  data/
    seed/                      # bundled sample restaurants + ZIP income CSV + cost_bands.csv
  scripts/
    import_nyc.py              # pulls full dataset from Socrata
    schema.sql                 # THE contract for any database
  frontend/
    index.html                 # single file, React + Leaflet from CDN
  tests/
```

---

## Database and LLM contract (important)

The user is building **their own database and their own LLM** and will plug them in later. Everything must work through stable interfaces so nothing is rewritten.

### Database

- `scripts/schema.sql` defines the tables and columns. **This is the contract.** Any database the user supplies must match it: `User`, `Venture`, `BusinessPlan`, `Citation`, `Competitor`, `AreaStats` (fields as in the PDF data model).
- Backend never writes raw SQL outside `infrastructure/repositories/`.
- Two implementations behind one `Repository` interface:
  - **SQLite (default)**: zero setup, radius search via haversine. Used for demo and tests.
  - **PostgreSQL + PostGIS (optional)**: for showing the PDF's architecture. Selected by an environment variable (`DB_BACKEND=sqlite|postgis`, plus `DATABASE_URL`).
- Switching backends must not require any code change outside config.

### LLM

- One provider-neutral client speaking the **OpenAI-compatible chat API**.
- Config via env: `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`. Works with a hosted API, Ollama, or the user's own model exposed on that API shape.
- Include a **fake/offline LLM mode** (`LLM_MODE=mock`) that returns deterministic text built from the facts it is given, so the demo and tests run with no model and no internet.
- Never hard-code a vendor.

---

## Data

- **Primary dataset:** NYC DOHMH Restaurant Inspection Results, Socrata ID `43nn-pn8j` (~296k rows).
- `scripts/import_nyc.py` pulls it from the Socrata API (SoQL) on the user's machine. One command. No CSV is provided by the user.
- Cleaning rules (from the PDF):
  - One restaurant appears in many rows (one per violation) → **deduplicate by `camis`, keep the latest inspection.**
  - Drop or flag rows with placeholder date `1900-01-01`.
  - Skip/log rows without coordinates or grade; log rejected rows.
- **Bundled seed** (`data/seed/`): a few hundred realistic restaurants across several ZIP codes, with ZIP-level income. The app must run from first launch on the seed alone.
- **Income:** ZIP-level median household income and population from a **static CSV** (ACS 5-year), not a live Census call. This avoids needing an API key and avoids internet at demo time. Citations must name "US Census ACS 5-year" and the year.
- **Cost bands:** `data/seed/cost_bands.csv` (rent, equipment, staff bands per borough). These are **assumptions**, editable by the user, and always labeled as such.
- The sandbox where Claude writes code may have no internet. Write and test against the seed; the real import runs on the user's machine.

---

## Plugin model

```python
class DataConnector(Protocol):
    def fetch(self, area) -> list[Competitor]: ...
    def stats(self, area) -> AreaStats: ...
```

- Registry in infrastructure; connectors registered by name.
- `nyc_socrata` is the real one.
- `egypt_mock` is a tiny connector with a handful of hand-entered rows (e.g. Cairo). Its only purpose is to **prove the plugin works** and to support the demo line: "adding Cairo means adding one connector, no core changes."
- Expose connector status at `GET /api/v1/admin/connectors`.

---

## API

One OpenAPI 3.1 contract, versioned `/api/v1`, JSON, Problem Details errors (RFC 9457), JWT auth.

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/ventures` | Create venture from intake |
| GET | `/ventures/{id}` | Venture + current analysis |
| POST | `/ventures/{id}/analysis` | Run location analysis (borough, ZIP, or point + radius) |
| GET | `/areas/{zip}/stats` | Competitors by cuisine, avg grade, median income |
| GET | `/competitors?lat=&lon=&radius=&cuisine=` | Competitors as GeoJSON (RFC 7946, WGS 84) |
| POST | `/ventures/{id}/chat` | Advisor reply, streamed over SSE |
| POST | `/ventures/{id}/plan` | Start plan generation (async), returns 202 + job id |
| GET | `/ventures/{id}/plan?format=pdf\|json` | Download plan |
| GET | `/admin/connectors` | Connector status and last sync |

Plus auth endpoints (`/auth/register`, `/auth/login`).

- Ventures are **private to their owner**: enforce ownership on every venture-scoped route.
- Auth is simple JWT. Ship a **preloaded demo user** so the demo needs no sign-up.
- Performance target: location analysis < 3 s for a 1 km radius on the seed and on the full dataset.

---

## Business plan generation

- Runs as an **async job** using FastAPI `BackgroundTasks` (no Celery). Client gets 202 + job id immediately and **polls** the status endpoint.
- Sections: concept, market, location, menu ideas, start-up cost, risks.
- **Figures come from the database/analysis. The LLM only writes the words** (ADR-005). The prompt receives computed facts; the template forces data tables so the plan never reads as generic AI text.
- Each section stores **citations** (source + as-of date). The exported plan shows a small source line under each section.
- Export: one Jinja2 HTML template → **PDF** (WeasyPrint) and **JSON**. The PDF is always light-themed, styled like a bank document: cover page, clear number tables, source lines.

---

## AI advisor: grounding rules (core differentiator)

The advisor must never invent numbers. Three tiers:

1. **Question has an answer in the data** (e.g. "how many Italian places in this ZIP?"): the backend runs the query first, passes the result to the LLM, and the reply includes source + date. The LLM may not make up figures.
2. **Question needs an estimate** (rent, start-up cost): answer from `cost_bands.csv` and say plainly that it is an **assumption** the user can edit.
3. **Open or opinion question** (e.g. "will my menu work?"): may answer in general terms, but clearly says it is general advice and **not backed by local data**. If data is missing or insufficient, say "not enough data" instead of guessing.

The advisor **replies in the language the user writes in** (including Egyptian Arabic). Numbers, restaurant names, and cuisines stay in English inside Arabic replies so they match the citations.

---

## Frontend

- **One HTML file**: `frontend/index.html`. React and Leaflet loaded from CDN. **No build step, no npm.** FastAPI serves it, so the whole project starts with one command.
- Keep the API client in a clearly separated section of the file so it can be moved to a Vite/TypeScript project later.
- Screens: login, intake wizard, map + stats, advisor chat, plan viewer with PDF/JSON download buttons.
- **UI language: English.**

### Visual direction

- **Light**, calm, editorial. Not dark mode.
- Serif headings, sans-serif body, **one accent color**. No loud colors, no gradients; the numbers should be what stands out.
- **Map is the hero**: takes most of the screen, competitors colored by inspection grade (A / B / C), with a clean stats side panel.
- Polished and intentional, not a default template look. The audience is investors, so it should feel like a serious analysis tool.

---

## Language policy

| Area | Language |
|------|----------|
| UI, plan, PDF, JSON | English |
| Advisor chat replies | Whatever the user writes in |
| Arabic UI / RTL / Arabic PDF | Not now (future work, mention in report) |

---

## Running the project

Target experience (keep it this simple):

```bash
pip install -r requirements.txt
uvicorn main:app --reload
# open http://localhost:8000
```

- Works immediately on the bundled seed, SQLite, and mock LLM mode if no model is configured.
- Load the full NYC dataset: `python scripts/import_nyc.py` (needs internet).
- Optional: `DB_BACKEND=postgis` and real `LLM_*` variables.
- Provide a `README.md` with these steps and the env var table.

---

## Testing and quality

- `pytest`, with **≥ 70% coverage on the domain layer**.
- Test against the seed and `LLM_MODE=mock`. No network in tests.
- Must-have tests: dedupe by `camis`, placeholder-date handling, radius query, venture ownership enforcement, grounding (advisor never emits a number not in the supplied facts), plan citations present for every section, connector registry (nyc + egypt mock via the same interface).
- Type hints throughout; keep functions small.

---

## Build order

1. `schema.sql`, domain entities, Repository interface + SQLite implementation, seed data
2. NYC connector + `import_nyc.py` (with cleaning), Egypt mock connector, registry
3. Analysis service + API (auth, ventures, analysis, competitors GeoJSON, area stats)
4. LLM client (OpenAI-compatible + mock mode), advisor with the three-tier grounding, SSE chat
5. Plan generator (async job + polling), template, PDF and JSON export, citations
6. Single-file frontend: map first, then intake, chat, plan viewer
7. Tests, README, final end-to-end run of the demo flow

### Definition of done

A fresh clone runs with the commands above and, with no internet, can: log in as the demo user → create a venture → see competitors and income on the map → ask the advisor a data question and get an answer with a source → generate a plan → download the PDF and JSON.

---

## Working style

- Be direct and results-oriented. Deliver complete, immediately usable files; avoid anything that needs extra setup.
- If a requirement is ambiguous, pick the most sensible default, state it in one line, and keep going.
- Don't add features outside the scope above without asking.
- When something in the PDF conflicts with a decision here, follow this file and note the difference in the README.
