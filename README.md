<div align="center">

<img src="frontend/public/logo.svg" alt="VentureTable logo" width="250" />

# VentureTable — AI Restaurant Launch Advisor

**Plan a restaurant with numbers you can trace back to a real source.**

Describe a restaurant idea, get a location analysis backed by NYC health-inspection data and U.S. Census demographics, chat with an AI advisor that only speaks from that data, and export a cited business plan.

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-5-646CFF?logo=vite&logoColor=white)](https://vitejs.dev/)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9-199900?logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![SQLite](https://img.shields.io/badge/SQLite-default-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)

[Overview](#-overview) •
[Features](#-key-features) •
[Architecture](#-architecture) •
[Getting Started](#-getting-started) •
[API](#-api-reference) •
[Testing](#-testing) •
[Team](#-team)

</div>

---

## 📑 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Repository Structure](#-repository-structure)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [1. Backend API](#1-backend-api)
  - [2. Frontend](#2-frontend)
  - [3. LLM Service (optional)](#3-llm-service-optional)
- [Configuration](#-configuration)
- [Usage — Demo Walkthrough](#-usage--demo-walkthrough)
- [API Reference](#-api-reference)
- [Grounded Advisor](#-grounded-advisor)
- [Data Sources](#-data-sources)
- [Testing](#-testing)
- [Troubleshooting](#-troubleshooting)
- [Documentation](#-documentation)
- [Team](#-team)
- [Acknowledgements](#-acknowledgements)
- [License](#-license)

---

## 🔎 Overview

Most new restaurants are planned on gut feeling. A general-purpose chatbot can give advice, but it has no local data, so nothing it says can be checked — and investors and banks cannot rely on advice they cannot verify.

**VentureTable** closes that gap. An investor or first-time owner describes an idea (cuisine, budget, seats, target customers, preferred boroughs, address). The platform then:

1. **Analyses the location** against real NYC restaurant-inspection records and ZIP-level income and population figures.
2. **Answers questions** through an AI advisor that is grounded in those facts and cites its sources.
3. **Generates a business plan** whose sections carry citations, and flags any figure the model could not verify.

> Built as a university **Software Architecture** course project, with **New York City** as the pilot market.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🧭 **Guided venture intake** | A 3-step wizard captures cuisine, budget, seats, target customers, boroughs and address. |
| 🗺️ **Interactive location analysis** | Leaflet + OpenStreetMap map with nearby competitors colour-coded by inspection grade (A/B/C), a configurable search radius, and area statistics (median income, population, competitor count). |
| 💬 **Grounded AI advisor** | Streaming chat (Server-Sent Events) that answers from database facts first, labels estimates as assumptions, and says so when data is missing. |
| 📄 **Business plan generator** | Asynchronous job with polling produces six sections — concept, market, location, menu ideas, start-up cost, risks — each with citations and number validation. |
| 📥 **Export** | Download the plan as PDF (WeasyPrint) or fetch it as JSON. |
| 🔌 **Pluggable data connectors** | A `DataConnector` protocol: adding a city means adding one connector class. A mock Cairo connector proves the model. |
| 🤖 **Provider-agnostic LLM layer** | OpenAI-compatible clients for NVIDIA and Groq with automatic fallback, plus a deterministic fake client for offline demos and tests. |
| 🔐 **Authentication** | JWT-based register/login, a preloaded demo account, and per-user venture ownership checks. |
| ⚡ **Zero-setup demo** | SQLite database, bundled seed data and fake-LLM mode — the app runs on first launch with no API keys. |

---

## 🏛️ Architecture

VentureTable follows a **layered (clean) architecture**: each layer depends only on the layer beneath it, and the domain layer is pure Python with no I/O.

```mermaid
flowchart TB
    subgraph Client["🖥️ Presentation — frontend/"]
        UI["React 18 + TypeScript SPA<br/>(Vite, React Router, Leaflet)"]
    end

    subgraph API["🌐 API Layer — app/api/"]
        R["FastAPI routers<br/>auth · ventures · analysis · chat · plans · admin"]
        AUTH["JWT auth · Pydantic schemas<br/>RFC 9457 error handlers"]
    end

    subgraph APP["⚙️ Application Layer — app/application/"]
        VS["VentureService"]
        AS["AnalysisService"]
        ADV["Advisor (grounded chat)"]
        PG["Plan generator<br/>+ section validator"]
    end

    subgraph DOM["🧩 Domain Layer — app/domain/"]
        E["Entities · Value objects<br/>Rules (haversine, cost estimates)<br/>Repository protocol"]
    end

    subgraph INFRA["🏗️ Infrastructure — app/infrastructure/"]
        REPO["SQLite repository<br/>(PostGIS stub)"]
        CONN["Data connectors<br/>NYC Socrata · Egypt mock"]
        LLM["LLM factory<br/>NVIDIA → Groq fallback · Fake"]
        EXP["Export<br/>PDF (WeasyPrint) · JSON"]
    end

    DB[("SQLite<br/>venturetable.db")]
    NYC[("NYC Open Data<br/>Socrata API")]
    PROV[("OpenAI-compatible<br/>LLM providers")]

    UI -- "REST /api/v1 + SSE" --> R
    R --> AUTH
    R --> APP
    APP --> DOM
    APP --> INFRA
    REPO --> DB
    CONN --> NYC
    LLM --> PROV
```

### Standalone LLM microservice

The same LLM modules (prompt builder, plan writer, section validator, provider fallback) are also packaged as an independent FastAPI service in [`llm-service/`](llm-service/). It exposes `/v1/plan-sections` and a streaming `/v1/advisor/chat`, protected by an `X-Internal-Key` header, and ships with its own Dockerfile and tests. The main API runs these modules in-process, so the microservice is optional.

### Key design decisions

| Decision | Rationale |
|---|---|
| **Layered architecture** | Clear separation of concerns; the domain layer has no framework or I/O dependencies and is easy to unit-test. |
| **Repository protocol** | Storage is swappable — SQLite by default, with a PostGIS implementation stub selected via `DB_BACKEND`. |
| **`DataConnector` protocol + registry** | A new city is one new connector class, with no changes to the core. |
| **OpenAI-compatible LLM clients** | Any compatible endpoint works; providers are tried in order with automatic fallback. |
| **Fake LLM mode** | `LLM_USE_FAKE=true` gives deterministic, offline responses for demos and CI. |
| **Grounding + validation** | The LLM only writes prose; every number in a plan section must exist in the supplied facts, otherwise the section is marked `valid=false`. |
| **Async plan jobs** | Plan generation runs in the background; the client polls `/jobs/{job_id}`. |

---

## 🧰 Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript 5, Vite 5, React Router 6, Leaflet 1.9 (OpenStreetMap tiles) |
| **Backend** | Python, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2 (async) + aiosqlite |
| **Auth** | python-jose (JWT), passlib + bcrypt |
| **AI / LLM** | `openai` SDK against OpenAI-compatible endpoints (NVIDIA, Groq), fake client for offline mode |
| **Data** | NYC Open Data (Socrata, `sodapy`), U.S. Census ACS 5-year, editable cost-band CSV |
| **Export** | Jinja2, WeasyPrint (PDF), JSON |
| **Testing** | pytest, pytest-asyncio, pytest-cov, httpx |
| **Packaging** | Dockerfile for the LLM microservice |

---

## 🗂️ Repository Structure

```text
venturetable/
├── main.py                     # FastAPI entry point (API + serves frontend/dist)
├── requirements.txt            # Backend Python dependencies
├── CL.yaml                     # One-command run reference (install / run / seed / test)
├── PRD.md                      # Product Requirements Document
├── app/
│   ├── api/                    # Routers, JWT auth, Pydantic schemas, RFC 9457 errors
│   ├── application/            # Venture, analysis, advisor and plan-generation services
│   ├── domain/                 # Entities, value objects, rules, repository protocol
│   └── infrastructure/
│       ├── connectors/         # DataConnector protocol, NYC Socrata, Egypt mock, registry
│       ├── llm/                # OpenAI-compatible clients, fallback, fake, factory
│       ├── repositories/       # SQLite implementation, PostGIS stub
│       └── export/             # PDF / JSON exporter
├── frontend/                   # React + TypeScript + Vite single-page app
│   ├── src/api/                # API client (JWT, SSE), real and mock backends
│   ├── src/pages/              # Landing, auth, ventures list, new venture, venture detail
│   └── src/components/         # Map, analysis, chat and plan panels, layout
├── llm-service/                # Standalone LLM microservice (FastAPI, Dockerfile, tests)
├── data/seed/                  # Bundled seed CSVs (restaurants, income, cost bands)
├── scripts/                    # schema.sql, seed_db.py, import_nyc.py
├── tests/                      # Backend test suite
├── Final-Documentation/        # Final project documentation (PDF, DOCX)
├── Report/                     # Project report (DOCX)
└── Presentation/               # Project presentation (PPTX)
```

---

## 🚀 Getting Started

### Prerequisites

| Tool | Version | Needed for |
|---|---|---|
| Python | 3.12+ | Backend API and LLM service |
| Node.js + npm | 18+ | Frontend |
| Git | any | Cloning the repository |

> **PDF export** uses WeasyPrint, which needs Pango/GTK system libraries. If they are missing, the plan download falls back to plain text. See the [WeasyPrint install guide](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html).

```bash
git clone https://github.com/ZiadMGamal/VentureTable.git
cd VentureTable
```

### 1. Backend API

```bash
# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run offline with the fake LLM (no API key needed)
export LLM_USE_FAKE=true           # Windows PowerShell: $env:LLM_USE_FAKE="true"
uvicorn main:app --reload
```

On first start the API creates `venturetable.db`, loads the bundled seed data and creates the demo user automatically.

| URL | What you get |
|---|---|
| http://localhost:8000/health | Health check with database table counts |
| http://localhost:8000/docs | Interactive Swagger / OpenAPI docs |
| http://localhost:8000/redoc | ReDoc API reference |

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev                        # http://localhost:5173
```

The Vite dev server proxies `/api/*` to the backend on `http://localhost:8000`.

**Single-origin option:** run `npm run build` inside `frontend/`. When `frontend/dist` exists, `main.py` serves the built app, so everything is available at http://localhost:8000.

**UI-only mode:** to explore the interface without a backend, copy `frontend/.env.example` to `frontend/.env` (it sets `VITE_USE_MOCK=true`). A yellow *Demo data* badge appears, and ventures are stored in `localStorage`.

### 3. LLM Service (optional)

```bash
cd llm-service
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env               # LLM_USE_FAKE=true by default
uvicorn main:app --port 8001 --reload
```

Or with Docker:

```bash
cd llm-service
docker build -t venturetable-llm .
docker run --env-file .env -p 8001:8001 venturetable-llm
```

---

## ⚙️ Configuration

The backend reads configuration from environment variables. Example values (never commit real keys):

```bash
# --- Database ---
DB_BACKEND=sqlite                                  # sqlite (default) | postgis (stub, falls back to SQLite)
DATABASE_URL=sqlite+aiosqlite:///venturetable.db

# --- Auth ---
JWT_SECRET=replace-with-a-long-random-string       # random per start if unset (tokens reset on restart)

# --- LLM ---
LLM_USE_FAKE=true                                  # true = deterministic offline responses
LLM_PROVIDERS=nvidia,groq                          # order in which providers are tried
LLM_ALLOW_FAKE_FALLBACK=true                       # use the fake client if no provider is configured
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_API_KEY=
NVIDIA_MODEL=
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_API_KEY=
GROQ_MODEL=llama-3.3-70b-versatile

# --- Data ---
SOCRATA_APP_TOKEN=                                 # optional, raises NYC Open Data rate limits
```

| Variable | Default | Description |
|---|---|---|
| `DB_BACKEND` | `sqlite` | Storage backend. `postgis` is a stub that falls back to SQLite. |
| `DATABASE_URL` | `sqlite+aiosqlite:///venturetable.db` | SQLAlchemy async connection string. |
| `JWT_SECRET` | random at start-up | Secret used to sign JWTs. Set it to keep sessions across restarts. |
| `LLM_USE_FAKE` | unset | `true` forces the deterministic fake LLM client. |
| `LLM_PROVIDERS` | `nvidia,groq` | Comma-separated provider order for fallback. |
| `LLM_ALLOW_FAKE_FALLBACK` | `true` | When no provider is fully configured, use the fake client instead of failing. |
| `NVIDIA_BASE_URL` / `NVIDIA_API_KEY` / `NVIDIA_MODEL` | — | NVIDIA provider settings (all three required to enable it). |
| `GROQ_BASE_URL` / `GROQ_API_KEY` / `GROQ_MODEL` | — | Groq provider settings (all three required to enable it). |
| `SOCRATA_APP_TOKEN` | — | Optional token for the NYC Open Data API. |

The **LLM service** uses the same `LLM_*`, `NVIDIA_*` and `GROQ_*` variables plus `INTERNAL_API_KEY` (see [`llm-service/.env.example`](llm-service/.env.example)).
The **frontend** uses `VITE_USE_MOCK` and `VITE_API_BASE_URL` (see [`frontend/.env.example`](frontend/.env.example)).

---

## 🎬 Usage — Demo Walkthrough

1. **Sign in** with the preloaded demo account — `demo@venturetable.app` / `demo123` — or register a new account.
2. **Create a venture** with the 3-step wizard: cuisine, budget, seats, target customers, boroughs and address.
3. **Location analysis** — set a radius and see competitors on the map coloured by inspection grade, plus area statistics and a competitor table.
4. **Ask the advisor** — try *"How many Italian places are nearby?"*, *"What are the estimated start-up costs?"* or *"Will my menu work here?"*
5. **Generate the business plan** — start the job, wait for it to finish, review each section and its citations, then download the PDF.

---

## 📡 API Reference

All endpoints are prefixed with `/api/v1`. Except for the auth endpoints, requests need `Authorization: Bearer <token>`.

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/register` | Register a new user |
| `POST` | `/auth/login` | Log in and receive a JWT |
| `POST` | `/auth/demo-login` | Log in as the demo user |
| `GET` | `/auth/me` | Current user profile |
| `POST` | `/ventures` | Create a venture from the intake form |
| `GET` | `/ventures` | List the current user's ventures |
| `GET` | `/ventures/{id}` | Get one venture |
| `POST` | `/ventures/{id}/analysis` | Run the location analysis (`radius_m`, optional `address`/`lat`/`lon`) |
| `GET` | `/competitors?lat=&lon=&radius=&cuisine=` | Competitors as GeoJSON |
| `GET` | `/areas/{zipcode}/stats` | Area statistics for a ZIP code |
| `POST` | `/ventures/{id}/chat` | Advisor chat, streamed as Server-Sent Events |
| `POST` | `/ventures/{id}/plan` | Start plan generation (returns `job_id`) |
| `GET` | `/jobs/{job_id}` | Poll job status: `queued`, `running`, `done`, `failed` |
| `GET` | `/ventures/{id}/plan?format=json\|pdf` | Get the plan as JSON or download it as PDF |
| `GET` | `/admin/connectors` | Registered data connectors and their status |

`GET /health` (outside the prefix) returns service status and table counts. Errors follow **RFC 9457 Problem Details**.

---

## 🧠 Grounded Advisor

The advisor is designed so that **every number can be traced to a source**:

| Question type | Example | Behaviour |
|---|---|---|
| **Data** | *"How many Italian places are nearby?"* | The backend queries the database first; the model answers only from those facts, with source and date. |
| **Estimate** | *"What will start-up cost?"* | Uses the editable cost bands, clearly labelled as assumptions. |
| **Opinion** | *"Will my menu work?"* | General guidance, explicitly marked as not backed by local data. |
| **Missing data** | — | Replies that there is not enough data instead of guessing. |

Plan sections go through a **section validator**: any number that does not appear in the supplied facts is reported in `unsupported_numbers` and the section is marked `valid=false`, which the UI shows as a *could not verify* warning.

---

## 📊 Data Sources

| Source | Used for | How it arrives |
|---|---|---|
| **NYC Restaurant Inspection Results** (NYC Open Data, Socrata `43nn-pn8j`) | Competitors, cuisine, location, grade, score | Bundled seed sample; full import via `scripts/import_nyc.py` |
| **U.S. Census ACS 5-year** | Median household income and population by ZIP | Static CSV: `data/seed/income_seed.csv` |
| **Cost bands** | Rent, equipment and staffing ranges per borough | Editable CSV: `data/seed/cost_bands.csv` (labelled as assumptions) |
| **Egypt mock connector** | Hand-entered Cairo restaurants | Demonstrates the connector plug-in model |

The bundled seed covers **8 NYC ZIP codes** across all **5 boroughs** and is loaded automatically on first start.

**Data-quality rules** applied on import: deduplicate by `camis` keeping the latest inspection, drop the placeholder date `1900-01-01`, and skip rows without coordinates or grade.

```bash
# Optional: import the full NYC dataset (requires internet)
export SOCRATA_APP_TOKEN=your_token        # optional but recommended
python scripts/import_nyc.py

# Re-load the bundled seed data
python scripts/seed_db.py
```

---

## 🧪 Testing

```bash
# Backend tests (from the repository root)
export LLM_USE_FAKE=true
python -m pytest tests

# With domain-layer coverage
python -m pytest tests --cov=app.domain --cov-report=term-missing

# LLM microservice tests
cd llm-service
pytest
```

The suites run offline, using the fake LLM and seed data. They cover domain entities and rules, haversine radius queries, `camis` de-duplication and placeholder-date handling, venture ownership checks, advisor grounding, plan citations, LLM fallback and output cleaning, and the connector registry.

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'app'` when testing | Run tests with `python -m pytest tests` from the repository root. |
| `the greenlet library is required` | `pip install greenlet` (needed by SQLAlchemy's async engine on some platforms). |
| `database is locked` or stale data | Stop the server, delete `venturetable.db`, and start again. |
| Port 8000 already in use | `uvicorn main:app --reload --port 8001` and update the proxy target in `frontend/vite.config.ts`. |
| PDF download is plain text | WeasyPrint's system libraries are missing — see the [install guide](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html). |
| Logged out after restarting the API | Set a fixed `JWT_SECRET`. |

---

## 📚 Documentation

| Document | Location |
|---|---|
| Product Requirements Document | [`PRD.md`](PRD.md) |
| Final documentation (PDF / DOCX) | [`Final-Documentation/`](Final-Documentation/) |
| Project report | [`Report/`](Report/) |
| Presentation slides | [`Presentation/`](Presentation/) |
| Class diagram | [`class diagram.docx`](class%20diagram.docx) |
| Frontend guide | [`frontend/README.md`](frontend/README.md) |
| LLM service guide | [`llm-service/README.md`](llm-service/README.md) |

---

## 👥 Team

| Member | GitHub |
|---|---|
| **Ziad Mohamed Gamal Mahmoud** | [@ZiadMGamal](https://github.com/ZiadMGamal) |
| **Ahmed Omar Mostafa** | [@ahmedomar-ml](https://github.com/ahmedomar-ml) |
| **Hamza Abdelhakim Mohamed** | [@hamzahakem07o](https://github.com/hamzahakem07o) |
| **Marvel Ashraf Ayad** | — |
| **Shaimaa Abdelmonem Elamir** | — |

---

## 🙏 Acknowledgements

- [NYC Open Data](https://opendata.cityofnewyork.us/) — DOHMH Restaurant Inspection Results
- [U.S. Census Bureau](https://www.census.gov/programs-surveys/acs) — American Community Survey 5-year estimates
- [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors and [Leaflet](https://leafletjs.com/) for mapping
- [FastAPI](https://fastapi.tiangolo.com/), [React](https://react.dev/), [Vite](https://vitejs.dev/) and [WeasyPrint](https://weasyprint.org/)
- Our course instructors and teaching assistants for their guidance

---

## 📄 License

This project was developed for educational purposes as part of a university Software Architecture course. All rights reserved by the authors unless stated otherwise.

<div align="center">

Made with ❤️ by the VentureTable team

</div>
