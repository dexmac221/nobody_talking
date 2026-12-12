"""Il giudice cieco del banco sulla curiosità (05/12/2026).

Legge `giudice_punti.jsonl` (id, testo pescato, pensiero; niente condizione) e chiede a un modello Claude il giudizio
di `giudice_prompt.txt`, fissato il 01/12. Scrive `giudizi_<modello>.jsonl`; riprende da dove era rimasto.
La chiave arriva da ANTHROPIC_API_KEY, mai stampata.

    <python con anthropic> giudice.py claude-sonnet-5-5 [claude-opus-5-5 ...]
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import anthropic

QUI = os.path.dirname(os.path.abspath(__file__))
SUFFISSO = os.environ.get('BANCO_SUFFISSO', '')   # 07/12: '_archi' per la variante ARCHI (file nuovi)
PROMPT = open(os.path.join(QUI, 'giudice_prompt.txt'), encoding='utf-8').read()
ESITI = {'ignorato', 'rimasto', 'altrove_onesto', 'legame_forzato'}


def giudica(client, model, p):
    testo = PROMPT.replace('{testo}', p['testo'].strip()).replace('{pensiero}', p['pensiero'].strip())
    for tentativo in range(3):
        r = client.messages.create(model=model, max_tokens=4000, thinking={'type': 'adaptive'},
                                   messages=[{'role': 'user', 'content': testo}])
        risposta = ''.join(b.text for b in r.content if b.type == 'text').strip()
        m = re.search(r'\{.*\}', risposta, re.S)
        try:
            g = json.loads(m.group(0)) if m else None
        except ValueError:
            g = None
        if g and g.get('esito') in ESITI:
            return {'id': p['id'], 'esito': g['esito'], 'indagine': bool(g.get('indagine')),
                    'prima_dopo': bool(g.get('prima_dopo')), 'motivo': str(g.get('motivo') or ''),
                    'uso': {'in': r.usage.input_tokens, 'out': r.usage.output_tokens}}
    return {'id': p['id'], 'esito': None, 'errore': risposta[:300]}


def main():
    chiave = os.environ['ANTHROPIC_API_KEY']
    client = anthropic.Anthropic(api_key=chiave, max_retries=4)
    punti = [json.loads(l) for l in open(os.path.join(QUI, f'giudice_punti{SUFFISSO}.jsonl'), encoding='utf-8')]
    for model in sys.argv[1:]:
        out = os.path.join(QUI, f'giudizi{SUFFISSO}_{model}.jsonl')
        fatti = {json.loads(l)['id'] for l in open(out, encoding='utf-8')} if os.path.exists(out) else set()
        resto = [p for p in punti if p['id'] not in fatti]
        print(model, 'da giudicare:', len(resto), flush=True)
        with ThreadPoolExecutor(4) as ex, open(out, 'a', encoding='utf-8') as f:
            for g in ex.map(lambda p: giudica(client, model, p), resto):
                f.write(json.dumps(g, ensure_ascii=False) + '\n')
                f.flush()
        gg = [json.loads(l) for l in open(out, encoding='utf-8')]
        tin = sum(g.get('uso', {}).get('in', 0) for g in gg)
        tout = sum(g.get('uso', {}).get('out', 0) for g in gg)
        print(model, 'fatti', len(gg), 'senza esito', sum(1 for g in gg if not g.get('esito')),
              'token in', tin, 'out', tout, flush=True)


if __name__ == '__main__':
    main()
