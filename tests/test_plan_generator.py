from app.application.plan_generator import write_plan
from app.application.templates import load_default_templates
from app.infrastructure.llm.fake import FakeLLMClient


class Scripted:
    def __init__(self, replies):
        self.replies = list(replies)

    def complete(self, prompt, **kw):
        return self.replies.pop(0)


def test_retry_on_unsupported_number():
    facts = {'area': {'median_income': 98000}}
    c = Scripted(['Income is 120000.', 'Income is 98,000.'])
    out = write_plan(c, facts, {'concept': 't'}, sections=['concept'])
    assert out[0]['valid'] and out[0]['text'] == 'Income is 98,000.'


def test_marks_invalid_after_retries():
    c = Scripted(['It is 777.'] * 3)
    out = write_plan(c, {}, {'concept': 't'}, sections=['concept'])
    assert not out[0]['valid'] and out[0]['unsupported_numbers'] == ['777']


def test_default_templates_cover_all_sections():
    out = write_plan(FakeLLMClient(), {'sources': []}, load_default_templates())
    assert [s['key'] for s in out] == ['concept', 'market', 'location', 'menu_ideas', 'startup_cost', 'risks']
    assert all(s['valid'] for s in out)


def test_empty_reply_is_never_valid():
    c = Scripted([''] * 3)
    out = write_plan(c, {}, {'concept': 't'}, sections=['concept'])
    assert not out[0]['valid'] and out[0]['unsupported_numbers'] == ['empty']


def test_empty_then_good_reply():
    c = Scripted(['', 'A short concept.'])
    out = write_plan(c, {}, {'concept': 't'}, sections=['concept'])
    assert out[0]['valid'] and out[0]['text'] == 'A short concept.'
