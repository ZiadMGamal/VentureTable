# llm-service

LLM module for VentureTable. A small FastAPI service. The backend (PHP or Python) calls it over HTTP.

## Run (fake mode, no API key needed)

    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env          # LLM_USE_FAKE=true by default
    uvicorn main:app --port 8001 --reload
    pytest

## Real providers

Edit `.env`: set `LLM_USE_FAKE=false` and fill the NVIDIA and/or Groq values.
Providers are tried in the order of `LLM_PROVIDERS` (fallback on failure).

## Endpoints (header `X-Internal-Key` required except /health)

    curl -s localhost:8001/health

    curl -s -X POST localhost:8001/v1/plan-sections \
      -H 'X-Internal-Key: change-me' -H 'Content-Type: application/json' \
      -d "{\"facts\": $(cat examples/plan_facts.json)}"

    curl -N -X POST localhost:8001/v1/advisor/chat \
      -H 'X-Internal-Key: change-me' -H 'Content-Type: application/json' \
      -d '{"context": {}, "question": "Is this area good for an Italian restaurant?"}'

Rules: the LLM only writes text. Every number must exist in `facts`; invalid sections come back with `valid=false`.

## Notes

- Never commit `.env` or send it in a zip. Only `.env.example` (no keys) goes in git.
- Reasoning models (for example `...-reasoning`) spend tokens on thinking. The client uses a high
  `max_tokens`, removes `<think>` blocks, and an empty reply is marked `valid=false`.
