# VentureTable — AI Restaurant Launch Advisor

A university course project that helps investors plan restaurants using real NYC open data. Describe a restaurant idea, get a location analysis backed by NYC inspection data and Census demographics, chat with a grounded AI advisor, and export a business plan as PDF/JSON.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the app
uvicorn main:app --reload

# 3. Open http://localhost:8000
```

That's it! The app runs immediately with:
- **SQLite** database (zero setup)
- **Bundled seed data** (~300 NYC restaurants across 8 ZIP codes)
- **Mock LLM mode** (no API key needed, deterministic responses)
- **Preloaded demo user** (email: `demo@venturetable.app`, password: `demo1234`)

## Demo Flow

1. **Login** — Click "Continue as Demo User" (no registration needed)
2. **Create Venture** — Fill the guided intake (cuisine, budget, seats, boroughs, location)
3. **Map View** — See competitors colored by inspection grade (A/B/C) with area statistics
4. **Ask Advisor** — Chat with the AI advisor (try: "How many Italian places?", "Estimated startup costs?", "Will my menu work?")
5. **Generate Plan** — Click "Generate Business Plan", wait for completion, download PDF and JSON

## Architecture

```
Presentation   frontend/index.html (React + Leaflet from CDN, single file, no build)
API            FastAPI REST /api/v1, JWT auth, OpenAPI 3.1, RFC 9457 errors
Application    VentureService, AnalysisService, AdvisorService, PlanGenerator
Domain         Venture, Competitor, AreaStats, BusinessPlan, Citation (pure Python)
Infrastructure SQLite repo, DataConnector plugins (NYC + Egypt mock), LLM client, PDF/JSON export
```

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Layered architecture** | Each layer depends only on the layer below; domain has no I/O dependencies |
| **Repository interface** | Swappable SQLite (default) / PostGIS (optional) via `DB_BACKEND` env var |
| **DataConnector protocol** | New city = one new connector class, no core changes |
| **OpenAI-compatible LLM** | Works with any OpenAI-compatible endpoint (Ollama, local, hosted) |
| **Mock LLM mode** | `LLM_MODE=mock` for zero-internet demos and tests |
| **Single-file frontend** | No npm/build; served by FastAPI static files |
| **Grounded advisor** | 3-tier: data (query first), estimates (cost bands), opinion (labeled) |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_BACKEND` | `sqlite` | `sqlite` or `postgis` |
| `DATABASE_URL` | `sqlite+aiosqlite:///venturetable.db` | Database connection string |
| `LLM_MODE` | `mock` | `mock` (offline) or `live` |
| `LLM_BASE_URL` | — | OpenAI-compatible endpoint (e.g., `http://localhost:11434/v1` for Ollama) |
| `LLM_API_KEY` | — | API key for LLM |
| `LLM_MODEL` | `gpt-4o-mini` | Model name |
| `JWT_SECRET` | auto-generated | JWT signing secret |
| `SOCRATA_APP_TOKEN` | — | Optional Socrata token for higher rate limits |
| `SEED_DATA_PATH` | `data/seed` | Path to seed CSV files |

### Using a Real LLM (Optional)

```bash
export LLM_MODE=live
export LLM_BASE_URL=http://localhost:11434/v1  # Ollama
export LLM_MODEL=llama3.1
export LLM_API_KEY=ollama  # or your API key
```

### Using PostGIS (Optional)

```bash
export DB_BACKEND=postgis
export DATABASE_URL=postgresql+asyncpg://user:pass@localhost/venturetable
# Requires PostGIS extension on PostgreSQL
```

## Data Sources

| Source | Use | How It Arrives |
|--------|-----|----------------|
| **NYC Restaurant Inspections** (Socrata `43nn-pn8j`) | Competitors, cuisine, location, grade, score | Import script pulls from API on your machine |
| **US Census ACS 5-year** | Median household income & population by ZIP | Static CSV bundled with project (`data/seed/income_seed.csv`) |
| **Cost Bands** | Start-up cost estimates per borough | Editable CSV (`data/seed/cost_bands.csv`), labeled as assumptions |
| **Bundled Seed** | ~300 restaurants across 8 ZIPs | Ships with project for instant demo |

### Data Quality Rules (Applied in Import)
- Deduplicate by `camis`, keep latest inspection
- Drop/flag placeholder date `1900-01-01`
- Skip/log rows without coordinates or grade

### Full NYC Import (Optional, requires internet)

```bash
export SOCRATA_APP_TOKEN=your_token  # Optional but recommended
python scripts/import_nyc.py
```

This pulls the full ~296k row dataset and applies cleaning rules.

## Running Tests

```bash
# Run all tests with coverage
pytest --cov=app.domain --cov-report=term-missing

# Target: ≥70% domain layer coverage
# Tests run offline (mock LLM, seed data)
```

### Test Coverage Areas
- Domain entities, value objects, rules
- Deduplication by `camis`, placeholder date handling
- Radius queries (haversine)
- Venture ownership enforcement
- Advisor grounding (never emits number not in supplied facts)
- Plan citations present for every section
- Connector registry (NYC + Egypt mock via same interface)

## Project Structure

```
venturetable/
├── CLAUDE.md                 # Technical spec (source of truth)
├── PRD.md                    # Product requirements
├── README.md                 # This file
├── requirements.txt          # Python dependencies
├── main.py                   # FastAPI entrypoint
├── scripts/
│   ├── schema.sql            # Database contract (THE contract)
│   ├── import_nyc.py         # Full NYC dataset import
│   └── seed_db.py            # Load bundled seed data
├── data/seed/
│   ├── restaurants_seed.csv  # ~300 sample restaurants
│   ├── income_seed.csv       # ZIP-level income & population
│   └── cost_bands.csv        # Cost assumptions per borough
├── app/
│   ├── api/
│   │   ├── schemas.py        # Pydantic request/response models
│   │   ├── auth.py           # JWT, password hashing, demo user
│   │   ├── error_handlers.py # RFC 9457 Problem Details
│   │   └── routers/          # Auth, ventures, analysis, chat, plans, admin
│   ├── application/
│   │   ├── venture_service.py
│   │   ├── analysis_service.py
│   │   ├── advisor_service.py      # 3-tier grounded chat
│   │   └── plan_generator.py       # Async job + polling
│   ├── domain/
│   │   ├── entities.py       # Venture, Competitor, AreaStats, etc.
│   │   ├── value_objects.py  # Coordinates, Radius, Cuisine, Location
│   │   ├── rules.py          # Validation, haversine, cost estimation
│   │   └── repository.py     # Repository protocol
│   ├── infrastructure/
│   │   ├── repositories/
│   │   │   ├── sqlite_repo.py    # SQLite implementation
│   │   │   └── postgis_repo.py   # PostGIS stub
│   │   ├── connectors/
│   │   │   ├── base.py           # DataConnector protocol
│   │   │   ├── nyc_socrata.py    # Real NYC connector
│   │   │   ├── egypt_mock.py     # Mock Cairo connector
│   │   │   └── registry.py       # Connector registry
│   │   ├── llm/
│   │   │   ├── client.py         # OpenAI-compatible client
│   │   │   └── mock.py           # Deterministic mock client
│   │   └── export/
│   │       └── pdf_exporter.py   # Jinja2 → PDF (WeasyPrint) + JSON
├── frontend/
│   └── index.html            # Single-file React + Leaflet app
└── tests/
    ├── test_domain.py        # Domain layer tests
    ├── test_advisor.py       # Advisor grounding tests
    ├── test_connectors.py    # Plugin model tests
    ├── test_api.py           # API endpoint tests
    └── conftest.py           # Pytest fixtures
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login |
| POST | `/api/v1/auth/demo-login` | Login as demo user |
| GET | `/api/v1/auth/me` | Current user profile |
| POST | `/api/v1/ventures` | Create venture from intake |
| GET | `/api/v1/ventures` | List user's ventures |
| GET | `/api/v1/ventures/{id}` | Get venture |
| POST | `/api/v1/ventures/{id}/analysis` | Run location analysis |
| GET | `/api/v1/competitors?lat=&lon=&radius=&cuisine=` | Competitors as GeoJSON |
| GET | `/api/v1/areas/{zip}/stats` | Area statistics |
| POST | `/api/v1/ventures/{id}/chat` | Advisor chat (SSE) |
| POST | `/api/v1/ventures/{id}/plan` | Start plan generation (async) |
| GET | `/api/v1/ventures/{id}/plan/status?job_id=` | Poll plan status |
| GET | `/api/v1/ventures/{id}/plan` | Get completed plan |
| GET | `/api/v1/ventures/{id}/plan/download?format=pdf\|json` | Download plan |
| GET | `/api/v1/admin/connectors` | Connector status |

## Grounded Advisor Behavior

The advisor follows strict grounding rules:

1. **Data Questions** ("How many Italian places?", "What's the median income?")
   - Backend queries database first
   - LLM answers ONLY from supplied facts
   - Response includes source + date citations
   - Never invents numbers

2. **Estimate Questions** ("Startup costs?", "Rent estimate?")
   - Uses `cost_bands.csv` assumptions
   - Clearly labeled as assumptions user can edit
   - Source: "Cost Bands (assumption) as of YYYY-MM-DD"

3. **Opinion Questions** ("Will my menu work?", "Good location?")
   - General advice, explicitly states not backed by local data
   - If data missing: "not enough data" instead of guessing

4. **Language Mirroring**
   - Replies in user's language (English, Egyptian Arabic, etc.)
   - Numbers, restaurant names, cuisines stay in English

## PDF/JSON Export

- **Single Jinja2 template** → PDF (WeasyPrint) and JSON
- **PDF styling**: Light-themed, bank document style, cover page, data tables, source lines under each section
- **JSON**: Same figures + citations as PDF
- **Every section** has computed figures and citations

## Extensibility Demo

The **Egypt mock connector** proves the plugin model:
- Implements same `DataConnector` interface as NYC connector
- 10 hand-entered Cairo restaurants
- Works through connector registry with no core changes
- Run: `GET /api/v1/admin/connectors` to see both connectors

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| Database locked | Delete `venturetable.db` and restart |
| Port 8000 in use | Run `uvicorn main:app --reload --port 8001` |
| WeasyPrint errors (Windows) | Install GTK: `choco install gtk3` or use Docker |
| PDF generation fails | Check WeasyPrint dependencies: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html |

## License

University course project — educational use.