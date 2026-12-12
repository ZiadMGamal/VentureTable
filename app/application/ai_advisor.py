import json

ADVISOR_SYSTEM = ('You are a restaurant launch advisor. Answer using only the venture data '
                  'and area analysis provided. If the data does not cover the question, say so.')


def ask_stream(client, context, question, history=None):
    h = '\n'.join(f"{m['role']}: {m['content']}" for m in (history or [])[-6:])
    prompt = (f'CONTEXT (JSON):\n{json.dumps(context, ensure_ascii=False)}\n\n'
              f'CHAT HISTORY:\n{h}\n\nQUESTION: {question}')
    return client.stream(prompt, system=ADVISOR_SYSTEM)
