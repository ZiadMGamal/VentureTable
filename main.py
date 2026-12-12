import json
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.application.ai_advisor import ask_stream
from app.application.plan_generator import SECTIONS, write_plan
from app.application.templates import load_default_templates
from app.infrastructure.llm.base import LLMError
from app.infrastructure.llm.factory import build_llm_client

app = FastAPI(title='llm-service')
client = build_llm_client()


def check_key(key):
    if key != os.getenv('INTERNAL_API_KEY'):
        raise HTTPException(status_code=401, detail='bad key')


class PlanReq(BaseModel):
    facts: dict
    templates: dict[str, str] | None = None  # if missing, prompts/*.txt are used
    sections: list[str] = SECTIONS


class ChatReq(BaseModel):
    context: dict
    question: str
    history: list[dict] = []


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.post('/v1/plan-sections')
def plan_sections(req: PlanReq, x_internal_key: str = Header(None)):
    check_key(x_internal_key)
    templates = req.templates or load_default_templates()
    try:
        return {'sections': write_plan(client, req.facts, templates, req.sections)}
    except LLMError:
        raise HTTPException(status_code=502, detail='llm_unavailable')


@app.post('/v1/advisor/chat')
def advisor_chat(req: ChatReq, x_internal_key: str = Header(None)):
    check_key(x_internal_key)

    def gen():
        try:
            for chunk in ask_stream(client, req.context, req.question, req.history):
                yield f'data: {json.dumps(chunk)}\n\n'
        except LLMError:
            yield 'event: error\ndata: llm_unavailable\n\n'
        yield 'data: [DONE]\n\n'

    return StreamingResponse(gen(), media_type='text/event-stream')
