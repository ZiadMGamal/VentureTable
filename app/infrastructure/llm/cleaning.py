import re

_THINK_BLOCK = re.compile(r'<think>.*?</think>', re.DOTALL | re.IGNORECASE)


def strip_think(text):
    """Remove <think>...</think> blocks that reasoning models may put in the reply.

    An unclosed <think> means the reply was cut in the middle of the thinking,
    so there is no real answer and we return an empty string.
    """
    if not text:
        return ''
    text = _THINK_BLOCK.sub('', text)
    if '</think>' in text.lower():  # only the closing tag is present
        text = re.split(r'</think>', text, flags=re.IGNORECASE)[-1]
    if re.search(r'<think>', text, re.IGNORECASE):
        return ''
    return text.strip()


def strip_think_stream(chunks):
    """Yield chunks, hiding a leading <think>...</think> block."""
    buf, state = '', 'start'
    for ch in chunks:
        if state == 'pass':
            yield ch
            continue
        buf += ch
        low = buf.lstrip().lower()
        if state == 'start':
            if not low:
                continue
            if low.startswith('<think>'):
                state = 'thinking'
            elif '<think>'.startswith(low):
                continue  # may still become <think>
            else:
                state = 'pass'
                yield buf
                buf = ''
                continue
        if state == 'thinking' and '</think>' in buf.lower():
            after = buf[buf.lower().index('</think>') + len('</think>'):]
            state, buf = 'pass', ''
            if after.strip():
                yield after.lstrip()
    if state == 'start' and buf:
        yield buf
