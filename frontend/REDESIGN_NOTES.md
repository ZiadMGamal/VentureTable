# VentureTable UI refresh

This refresh applies a premium hospitality-inspired visual system: warm ivory surfaces, deep forest-green navigation, muted sage accents, and restrained brass highlights.

## Navigation integrity
The authenticated sidebar intentionally links only to implemented routes:
- `/ventures` — My ventures
- `/ventures/new` — Create venture
- `/ventures/:id` — Venture workspace, with working tabs for Location Analysis, AI Advisor, and Business Plan

No placeholder links to unimplemented Consultant/Admin/Competitor pages have been added. Those should be introduced when their screens and API workflows exist.

## Run locally
1. Copy `.env.example` to `.env`.
2. Keep `VITE_USE_MOCK=true` for the demo experience, or configure the PHP API before switching it to false.
3. Run `npm install` and `npm run dev`.
