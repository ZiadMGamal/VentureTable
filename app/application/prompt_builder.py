import json

SYSTEM = ('You write one section of a restaurant business plan. '
          'Use ONLY the numbers in FACTS. Never invent or estimate figures. '
          'If a figure is missing, write "not available". Be concise and professional.')


def build_section_prompt(template, section, facts):
    return (f'{template}\n\nSECTION: {section}\n'
            f'FACTS (JSON):\n{json.dumps(facts, ensure_ascii=False, indent=2)}\n')
