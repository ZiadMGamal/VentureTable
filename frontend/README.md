# VentureTable frontend

React + TypeScript + Vite + Leaflet.

## Run

    npm install
    npm run dev        # http://localhost:5173

`.env` has `VITE_USE_MOCK=true` by default, so the whole UI works on fake data with no backend.
When the PHP API is ready set `VITE_USE_MOCK=false` and point `vite.config.ts` (proxy target) to it.

Mock login: any email and password (8+ characters).

## Routes

    /               Landing page (public)
    /login          Log in          /register   Create account
    /ventures       My ventures (needs login)
    /ventures/new   New venture wizard
    /ventures/:id   Venture page (analysis / advisor / plan)

After login the user is sent to `/ventures`.

## Screens

- Landing page (public) with hero, features and how-it-works
- Login / Register (Owner or Consultant)
- My ventures (list) and New venture (3-step intake wizard, FR-02)
- Venture page with three tabs:
  - Location analysis: radius, stats, Leaflet map with competitors colored by grade, competitor table (FR-03, FR-04)
  - AI advisor: streaming chat (FR-05)
  - Business plan: generate (async job + polling), view sections with citations and "could not verify" warnings, download PDF / DOCX / JSON (FR-06, FR-07)

Not built yet: compare 3 locations (FR-08), admin connector page.

## API contract the frontend expects from the PHP backend

Base URL `/api/v1`. All requests except `/auth/*` send `Authorization: Bearer <token>`. JSON in, JSON out.
Errors: any non-2xx with a JSON body `{ "detail" | "message" | "title": "text" }`; the text is shown to the user.
A `401` sends the user back to the login page.

| Method | Path | Body | Response |
|---|---|---|---|
| POST | /auth/register | `{email, password, role}` role = OWNER or CONSULTANT | `{token, user:{id,email,role}}` |
| POST | /auth/login | `{email, password}` | `{token, user}` |
| GET | /ventures | | `Venture[]` (only the user's own) |
| POST | /ventures | `{cuisine, budget, seats, target_customers, preferred_boroughs[], address, client_name?}` | `Venture` |
| GET | /ventures/{id} | | `Venture` |
| POST | /ventures/{id}/analysis | `{address?, lat?, lon?, radius_m}` | `Analysis` |
| POST | /ventures/{id}/chat | `{question, history:[{role,content}]}` | SSE stream |
| POST | /ventures/{id}/plan | | `202` `{job_id}` |
| GET | /jobs/{job_id} | | `{job_id, status}` status = queued, running, done, failed |
| GET | /ventures/{id}/plan?format=json | | `{status, sections:[...]}`; `404` if no plan yet |
| GET | /ventures/{id}/plan?format=pdf or docx | | the file |

Shapes (see `src/types.ts`):

    Venture  = {id, cuisine, budget, seats, target_customers, preferred_boroughs[], address, lat, lon, client_name}
    Analysis = {center:{lat,lon}, radius_m,
                area:{zipcode, median_income, population, competitor_count, foot_traffic_score, as_of},
                competitors:[{camis, dba, cuisine, grade, score, lat, lon, distance_m}]}
    Section  = {key, text, valid, unsupported_numbers[], citations:[{source, as_of}]}

SSE for chat: frames `data: "<json string chunk>"` separated by a blank line, ending with `data: [DONE]`.
On failure send `event: error`. (This is exactly what the llm-service sends; PHP can pass it through.)

The venture needs `lat`/`lon` for the map. The backend can geocode `address` when it creates the venture
(for example with OpenStreetMap Nominatim). Decide this with the backend developer.

## Folders

    src/api/        client.ts (fetch, JWT, SSE), real.ts, mock.ts, index.ts (switch by VITE_USE_MOCK)
    src/auth/       AuthContext
    src/pages/      AuthPage, VenturesPage, VentureNewPage, VentureDetailPage
    src/components/ Layout, MapView, AnalysisPanel, ChatPanel, PlanPanel

## Design system

- Fonts (loaded in `index.html`): Bricolage Grotesque (headings), Plus Jakarta Sans (text).
- Colours and spacing are CSS variables at the top of `src/styles/base.css`. Change `--teal-*` / `--amber` to re-theme everything.
- Styles: `base.css` (tokens, buttons, forms, header), `app.css` (ventures, wizard, analysis, chat, plan), `landing.css` (landing and login pages).
- Animations are plain CSS plus three small hooks in `src/hooks.ts` (scroll reveal, count-up numbers, cursor spotlight). They are switched off automatically for users who prefer reduced motion.
- Logo: `src/components/Logo.tsx` (React) and `public/logo.svg`, `public/logo-mark.svg`, `public/favicon.svg`.
- Illustrations (skyline, city map) are SVG components in `src/components/Illustrations.tsx`. For real photos, see `public/images/README.md`.

## Map

`MapView.tsx` is a real Leaflet map with OpenStreetMap tiles (real streets). The pins come from the `competitors` array of the analysis response.
In demo mode those competitors are generated locally. With the real API they come from the backend (NYC Open Data).
The public OSM tile server is fine for development; for production use a tile provider (MapTiler, Stadia, Mapbox) and update the URL and attribution in `MapView.tsx`.

## Demo data

Demo mode (`VITE_USE_MOCK=true`) shows a yellow "Demo data" badge in the header. Ventures you create in demo mode are kept in
`localStorage` under `vt_mock_ventures`; delete that key to reset. The demo backend lives in `src/api/mock.ts`.

## Handoff checklist for the backend developer

1. Set `VITE_USE_MOCK=false` in `.env` and point the proxy in `vite.config.ts` at the PHP API.
2. Implement the endpoints in the table above. `src/api/real.ts` is the only file that talks to the backend.
3. `POST /ventures` should geocode the address and return `lat` and `lon`. The map centres on `analysis.center`.
4. Competitors need `camis, dba, cuisine, grade, score, lat, lon, distance_m` (grade may be null).
5. `foot_traffic_score` may be 0 to 1 or 0 to 100; the gauge handles both.
6. The chat endpoint must stream `text/event-stream`, one `data: <json string>` per chunk, ending with `data: [DONE]`. `\n\n` and `\r\n\r\n` both work.
7. Enable CORS if the API is on another origin.
