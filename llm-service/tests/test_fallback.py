import pytest

from app.infrastructure.llm.base import LLMError
from app.infrastructure.llm.fallback import FallbackLLMClient


class Bad:
    def complete(self, prompt, **kw):
        raise LLMError('down')

    def stream(self, prompt, **kw):
        raise LLMError('down')
        yield


class Good:
    def complete(self, prompt, **kw):
        return 'ok'

    def stream(self, prompt, **kw):
        yield 'ok'


def test_falls_back_to_next_provider():
    assert FallbackLLMClient([Bad(), Good()]).complete('x') == 'ok'
    assert list(FallbackLLMClient([Bad(), Good()]).stream('x')) == ['ok']


def test_all_fail():
    with pytest.raises(LLMError):
        FallbackLLMClient([Bad(), Bad()]).complete('x')
