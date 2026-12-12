from .base import LLMError


class FallbackLLMClient:
    def __init__(self, clients):
        self.clients = clients

    def complete(self, prompt, **kw):
        last = None
        for c in self.clients:
            try:
                return c.complete(prompt, **kw)
            except LLMError as e:
                last = e
        raise LLMError('all providers failed') from last

    def stream(self, prompt, **kw):
        # Fallback only works if a provider fails before its first chunk.
        last = None
        for c in self.clients:
            started = False
            try:
                for chunk in c.stream(prompt, **kw):
                    started = True
                    yield chunk
                return
            except LLMError as e:
                if started:
                    raise
                last = e
        raise LLMError('all providers failed') from last
