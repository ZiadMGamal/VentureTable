from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parents[2] / 'prompts'


def load_default_templates():
    """Default prompt templates from prompts/*.txt (file name = section key)."""
    return {p.stem: p.read_text(encoding='utf-8').strip() for p in PROMPTS_DIR.glob('*.txt')}
