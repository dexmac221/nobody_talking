"""La lettura cieca delle predizioni (14/12/2026). Come ../giudice.py: punti.jsonl + prompt.txt → giudizi_<modello>.jsonl.
La chiave arriva da ANTHROPIC_API_KEY, mai stampata. Riprende da dove era rimasto.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import anthropic

QUI = os.path.dirname(os.path.abspath(__file__))
PROMPT = open(os.path.join(QUI, 'prompt.txt'), encoding='utf-8').read()
VALORI = {'esplicita', 'implicita', 'nessuna'}


def giudica(client, model, p):
    testo = PROMPT.replace('{pensiero}', p['pensiero'].strip())
    risposta = ''
    for _ in range(3):
        r = client.messages.create(model=model, max_tokens=4000, thinking={'type': 'adaptive'},
                                   messages=[{'role': 'user', 'content': testo}])
        risposta = ''.join(b.text for b in r.content if b.type == 'text').strip()
        m = re.search(r'\{.*\}', risposta, re.S)
        try:
            g = json.loads(m.group(0)) if m else None
        except ValueError:
            g = None
        if g and g.get('previsione') in VALORI:
            return {'id': p['id'], 'previsione': g['previsione'], 'citazione': str(g.get('citazione') or ''),
                    'verifica': bool(g.get('verifica')),
                    'uso': {'in': r.usage.input_tokens, 'out': r.usage.output_tokens}}
    return {'id': p['id'], 'previsione': None, 'errore': risposta[:300]}


def main():
    client = anthropic.Anthropic(api_key=os.environ['ANTHROPIC_API_KEY'], max_retries=4)
    punti = [json.loads(l) for l in open(os.path.join(QUI, 'punti.jsonl'), encoding='utf-8')]
    for model in sys.argv[1:]:
        out = os.path.join(QUI, f'giudizi_{model}.jsonl')
        fatti = {json.loads(l)['id'] for l in open(out, encoding='utf-8')} if os.path.exists(out) else set()
        resto = [p for p in punti if p['id'] not in fatti]
        print(model, 'da giudicare:', len(resto), flush=True)
        with ThreadPoolExecutor(4) as ex, open(out, 'a', encoding='utf-8') as f:
            for g in ex.map(lambda p: giudica(client, model, p), resto):
                f.write(json.dumps(g, ensure_ascii=False) + '\n')
                f.flush()
        gg = [json.loads(l) for l in open(out, encoding='utf-8')]
        print(model, 'fatti', len(gg), 'senza esito', sum(1 for g in gg if not g.get('previsione')),
              'token in', sum(g.get('uso', {}).get('in', 0) for g in gg),
              'out', sum(g.get('uso', {}).get('out', 0) for g in gg), flush=True)


if __name__ == '__main__':
    main()
