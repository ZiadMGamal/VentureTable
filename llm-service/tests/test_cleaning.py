from app.infrastructure.llm.cleaning import strip_think, strip_think_stream


def test_removes_think_block():
    assert strip_think('<think>hmm 123</think>Final answer.') == 'Final answer.'


def test_only_closing_tag():
    assert strip_think('some reasoning</think>Final answer.') == 'Final answer.'


def test_unclosed_think_is_empty():
    assert strip_think('<think>still thinking and ran out of tok') == ''


def test_plain_text_untouched():
    assert strip_think('  Hello there.  ') == 'Hello there.'


def test_stream_hides_thinking():
    chunks = ['<th', 'ink>reason', 'ing</thi', 'nk>Hel', 'lo ', 'world']
    assert ''.join(strip_think_stream(chunks)) == 'Hello world'


def test_stream_plain_text_passes():
    assert ''.join(strip_think_stream(['Hel', 'lo'])) == 'Hello'
