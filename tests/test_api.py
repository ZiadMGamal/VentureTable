import os

import pytest

pytest.importorskip('fastapi')
pytest.importorskip('httpx')

os.environ['LLM_USE_FAKE'] = 'true'
os.environ['INTERNAL_API_KEY'] = 'test-key'

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402

c = TestClient(app)
H = {'X-Internal-Key': 'test-key'}


def test_health():
    assert c.get('/health').json() == {'status': 'ok'}


def test_auth_required():
    assert c.post('/v1/plan-sections', json={'facts': {}}).status_code == 401


def test_plan_sections_with_fake():
    r = c.post('/v1/plan-sections', json={'facts': {'sources': []}}, headers=H)
    assert r.status_code == 200
    secs = r.json()['sections']
    assert len(secs) == 6 and all(s['valid'] for s in secs)


def test_chat_stream_with_fake():
    r = c.post('/v1/advisor/chat', json={'context': {}, 'question': 'hi'}, headers=H)
    assert r.status_code == 200 and 'data: [DONE]' in r.text
