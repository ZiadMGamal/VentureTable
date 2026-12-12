from .prompt_builder import SYSTEM, build_section_prompt
from .section_validator import collect_numbers, validate_section

SECTIONS = ['concept', 'market', 'location', 'menu_ideas', 'startup_cost', 'risks']


def write_plan(client, facts, templates, sections=SECTIONS, max_retries=2):
    allowed = collect_numbers(facts)
    out = []
    for key in sections:
        prompt = build_section_prompt(templates[key], key, facts)
        text, bad = '', []
        for _ in range(max_retries + 1):
            text = client.complete(prompt, system=SYSTEM, temperature=0.2, max_tokens=2500)
            # An empty reply (for example a reasoning model that ran out of tokens) is never valid.
            bad = validate_section(text, allowed) if text.strip() else ['empty']
            if not bad:
                break
            if bad == ['empty']:
                prompt += '\nYour previous answer was empty. Write the section now.'
            else:
                prompt += f'\nYour previous answer used numbers not in FACTS: {bad}. Rewrite without them.'
        out.append({'key': key, 'text': text, 'valid': not bad,
                    'unsupported_numbers': bad, 'citations': facts.get('sources', [])})
    return out
