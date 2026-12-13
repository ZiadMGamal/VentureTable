# VentureTable — Product Requirements Document

| | |
|---|---|
| **Product** | VentureTable, an AI restaurant-launch advisor |
| **Type** | University course project (presented and demoed) |
| **Owner** | Hamza |
| **Pilot market** | New York City |
| **Status** | Scope agreed, ready to build |
| **Companion doc** | `CLAUDE.md` (technical decisions and build order) |

---

## 1. Summary

VentureTable helps an investor or first-time owner plan a new restaurant. They describe an idea (cuisine, budget, seats, borough). The product analyses the location using real New York City inspection data and income figures, lets them chat with an advisor that only speaks from that data, and produces an exportable business plan.

**One line:** a restaurant launch advisor where every number can be traced to a real source.

---

## 2. Problem

Most new restaurants are planned on gut feeling. Owners pick a location and a cuisine without checking how many competitors are nearby, how those competitors score on health inspections, or what the local household income is.

A general chatbot can give restaurant advice, but it has no local data, so nothing it says can be checked. Investors and banks cannot rely on advice they cannot verify.

---

## 3. Goals and non-goals

### Goals

1. Turn a short description of an idea into a structured business plan quickly (target: under 2 minutes).
2. Back each location recommendation with real figures: number of same-cuisine competitors, their inspection grades, and local median income.
3. Make every figure traceable: each plan section and advisor answer shows its source and date.
4. Export the plan as PDF and JSON so it can go to a bank, a partner, or another tool.
5. Prove the architecture is extensible: a new city is added by writing one connector plugin, without changing the core.
6. Run on first launch with no setup and no internet, so the demo cannot fail.

### Non-goals (this version)

- Financial forecasting and loan calculations
- DOCX export
- Comparing multiple candidate locations side by side
- Nightly data sync, background workers (Celery/Redis)
- A real second city (only a small mock connector to prove the plugin model)
- Arabic UI, right-to-left layout, or Arabic PDF
- Mobile apps, payments, multi-tenant admin tooling

---

## 4. Users

| User | Description | Priority |
|------|-------------|----------|
| **Investor / first-time owner** | Has an idea and a rough budget, wants a data-backed plan to act on or show a bank | Primary |
| **Consultant** | Manages several client ventures and compares locations | Future (not in this version) |
| **Administrator** | Manages data connectors and templates | Minimal: connector status page only |

**Demo audience:** instructor and classmates. They should come away understanding the layered architecture, the plugin model, and the "LLM writes words, database provides numbers" principle.

---

## 5. User stories

- As an owner, I can register and log in, so my ventures are private to me.
- As an owner, I can create a venture through a guided intake (cuisine, budget, target customers, seats, preferred boroughs).
- As an owner, I can see competitors of my cuisine within a radius on a map, with their inspection grades and the area's median income.
- As an owner, I can ask the advisor questions and get answers that cite the data they come from.
- As an owner, I can generate a business plan and download it as PDF or JSON.
- As an owner, I can tell which figures are real data and which are assumptions I can edit.
- As an administrator, I can see which data connectors are active and when they last ran.

---

## 6. Functional requirements

All items below are in scope. Priorities: **P0** = demo cannot work without it, **P1** = core value, **P2** = nice to have if time allows.

### FR-01 Accounts and ventures (P0)

- Register, log in (JWT), create and view ventures.
- A demo user is preloaded so the demo needs no sign-up.
- Ventures are private to their owner.

**Acceptance:** a user cannot read or modify another user's venture (returns an error). The demo user can log in immediately on a fresh install.

### FR-02 Guided intake (P0)

- Fields: cuisine, budget, target customers, seats, preferred boroughs, and a location (ZIP, borough, or a point on the map).

**Acceptance:** submitting the intake creates a venture and moves the user to the analysis view.

### FR-03 Location analysis (P0)

- For a chosen area and radius, return: same-cuisine competitors, their grades, average grade, and local median income and population.
- Runs on the local data copy, not live external calls.

**Acceptance:** results return in under 3 seconds for a 1 km radius. Competitors are deduplicated (one row per restaurant, latest inspection).

### FR-04 Map view (P0)

- Interactive map showing competitors colored by grade (A / B / C), with a side panel of area statistics.
- Competitor data delivered as GeoJSON.

**Acceptance:** changing the area or radius updates both the map and the statistics.

### FR-05 AI advisor chat (P0)

- Streamed chat grounded in the venture's analysis.
- Replies in the language the user writes in (including Egyptian Arabic); numbers and names stay in English.
- Grounding behavior, in three tiers:
  1. **Data question:** the backend queries first, the advisor answers from the result and shows source and date. It never invents numbers.
  2. **Estimate (rent, costs):** answers from editable cost bands and labels them clearly as assumptions.
  3. **Opinion / open question:** may answer generally but states it is not backed by local data. If data is missing, says "not enough data" instead of guessing.

**Acceptance:** for a data question, every number in the reply exists in the supplied facts. For a missing-data question, the advisor says so rather than answering.

### FR-06 Business plan generation (P1)

- Sections: concept, market, location, menu ideas, start-up cost, risks.
- Figures come from the analysis; the LLM only writes the surrounding text.
- Generation runs as an asynchronous job: the user gets a job id immediately and the client polls for status.
- Each section stores its citations (source and as-of date).

**Acceptance:** every section contains at least one computed figure and one citation. The plan is not generic text.

### FR-07 Export (P1)

- PDF and JSON from one template. The PDF is light-themed and styled like a bank document (cover page, number tables, source line under each section).

**Acceptance:** both files download from the plan viewer and open correctly; the JSON contains the same figures and citations as the PDF.

### FR-08 Connector status and plugin model (P1)

- Data sources implement one `DataConnector` interface.
- A real NYC connector plus a small mock Egypt connector with a few hand-entered rows.
- A simple status endpoint lists connectors and last run.

**Acceptance:** the mock connector works through the same interface as the NYC one, with no change to domain or application code.

---

## 7. Non-functional requirements

| Area | Requirement |
|------|-------------|
| **Performance** | Location analysis under 3 s (p95) for a 1 km radius |
| **Reliability** | Works if NYC Open Data or the internet is down; analysis uses the local copy |
| **Zero-setup demo** | Starts with `pip install` and one `uvicorn` command; runs on bundled seed data with SQLite and a mock LLM |
| **Explainability** | Every number in the plan and advisor answers links to its source and date |
| **Security** | Ventures private to their owner; JWT auth; row-level ownership checks |
| **Interoperability** | OpenAPI 3.1, JSON, GeoJSON (RFC 7946), Problem Details errors (RFC 9457) |
| **Extensibility** | New city = one new connector; DB and LLM replaceable behind interfaces |
| **Maintainability** | At least 70% test coverage on the domain layer; tests run offline |

---

## 8. Data

| Source | Use | How it arrives |
|--------|-----|----------------|
| **NYC restaurant inspections** (Socrata `43nn-pn8j`, about 296,000 rows) | Competitors, cuisine, location, grade, score | Import script pulls from the API on the user's machine |
| **US Census ACS 5-year** | Median household income and population by ZIP | Static CSV bundled with the project |
| **Cost bands** (rent, equipment, staff per borough) | Start-up cost estimates | Small editable CSV, always labeled as assumptions |
| **Bundled seed** | A few hundred restaurants across several ZIP codes with income | Ships with the project so the app runs instantly |

**Data quality rules:** deduplicate by restaurant id keeping the latest inspection; ignore placeholder dates (1900-01-01); skip and log rows without coordinates or grade.

**Pluggable pieces:** the user is building their own database and LLM and will plug them in later. The database must follow the published schema; the LLM is reached through an OpenAI-compatible API.

---

## 9. Key flows

### Main flow

1. Log in (demo user available).
2. Fill the guided intake and create a venture.
3. See the map with competitors, grades, and income for the chosen area.
4. Ask the advisor questions; answers show their sources.
5. Generate the business plan (job id returned immediately, status polled).
6. Download the PDF and JSON.

### Extensibility demo

Show that adding a city only means registering a new connector; show the mock Egypt connector running through the same interface.

---

## 10. Design principles

- **Light, calm, editorial.** Serif headings, sans-serif body, one accent color, no gradients. The numbers are what should stand out.
- **Map first.** The map takes most of the screen; the side panel stays clean.
- **Serious tool, not a restaurant website.** The audience is investors and banks.
- **Honest about uncertainty.** Assumptions and missing data are labeled, never hidden.
- **Language:** English UI and documents; the advisor mirrors the user's language.

---

## 11. Success criteria

The project is successful if, on a fresh install with no internet:

1. A user logs in as the demo user, creates a venture, and sees competitors and income on the map.
2. The advisor answers a data question with a number and source, and declines to guess when data is missing.
3. A plan is generated and both PDF and JSON download, with citations on every section.
4. Location analysis responds in under 3 seconds.
5. The mock connector runs through the plugin interface with no core changes.
6. Domain-layer test coverage is at least 70%.

---

## 12. Risks and mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Plan reads like generic AI text | High | Every section must contain computed figures; the template forces data tables |
| Internet or API fails during the demo | High | Local data copy, bundled seed, mock LLM mode |
| Dirty open data (duplicates, missing coordinates, placeholder dates) | Medium | Validation in the import step; rejected rows logged |
| Cost figures are our own estimates | Medium | Label as assumptions; user can edit them |
| NYC data feels distant from Egypt | Medium | Present NYC as the pilot; demo the plugin model with the mock Egypt connector |
| Single-file frontend is harder to maintain | Low | API client kept in its own section so it can be moved to a Vite project later |
| The user's own DB or LLM does not match the interfaces | Medium | Published schema and OpenAI-compatible API are the contract, defined before they plug in |

---

## 13. Delivery phases

1. **Foundation:** schema, domain, repository, seed data
2. **Data:** NYC connector and import, mock Egypt connector, registry
3. **Analysis and API:** auth, ventures, analysis, competitors GeoJSON, area stats
4. **AI:** LLM client with mock mode, grounded advisor, streamed chat
5. **Plan:** async generation, template, PDF and JSON export, citations
6. **Frontend:** map first, then intake, chat, and plan viewer
7. **Hardening:** tests, README, full end-to-end demo run

---

## 14. Open questions

- What exact shape will the user's own database take? (Assumed: matches `schema.sql`.)
- Which model will the user's LLM expose, and on which URL? (Assumed: OpenAI-compatible endpoint.)
- Does the course evaluation require a React/TypeScript repository, or is a single-file frontend acceptable?
- Is a PostGIS demonstration expected, or is SQLite sufficient for presentation?
- Which parts of the report does the instructor weigh most: architecture, data pipeline, or AI quality?

---

## 15. Assumptions

- Auth is simple JWT with a preloaded demo user.
- The plan structure follows the six sections from the original spec.
- Cost bands are rough estimates for NYC boroughs and are not financial advice.
- The full NYC import runs on the user's machine with internet; the sandbox used for building may have none.
