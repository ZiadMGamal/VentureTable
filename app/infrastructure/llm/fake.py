class FakeLLMClient:
    """Returns a fixed reply. Use it for dev and tests (no API key needed)."""

    def __init__(self, reply='[FAKE] Text based on the provided facts.'):
        self.reply = reply
        self.calls = []

    def complete(self, prompt, **kw):
        self.calls.append(prompt)
        return self.reply

    def stream(self, prompt, **kw):
        self.calls.append(prompt)
        for w in self.reply.split():
            yield w + ' '
