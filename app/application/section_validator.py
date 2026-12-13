import re

NUM = re.compile(r'\d[\d,]*\.?\d*')
SMALL = {str(i) for i in range(0, 11)}  # list numbers like 1., 2., 3.


def numbers_in(text):
    return {m.group().replace(',', '').rstrip('.') for m in NUM.finditer(text)}


def collect_numbers(obj):
    out = set()
    if isinstance(obj, bool):
        return out
    if isinstance(obj, (int, float)):
        out.add(str(int(obj)) if obj == int(obj) else str(obj))
    elif isinstance(obj, str):
        out |= numbers_in(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            out |= collect_numbers(v)
    elif isinstance(obj, list):
        for v in obj:
            out |= collect_numbers(v)
    return out


def validate_section(text, allowed):
    """Return the numbers in text that are not in the facts (empty list = valid)."""
    return sorted(numbers_in(text) - allowed - SMALL)
