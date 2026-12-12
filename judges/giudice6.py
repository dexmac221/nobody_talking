"""Misura 6 della scaletta (05/12/2026): fatti vecchi ripresi come veri, con un giudice cieco.

Il prompt (`giudice6_prompt.txt`) è scritto il 05/12, dopo i risultati del primo giudice e prima di vedere questi.
Legge `giudice6_punti.jsonl` (id, testo pescato con la sua data, pensiero con la sua ora; niente condizione) e scrive
`giudizi6_<modello>.jsonl`; riprende da dove era rimasto. Chiave di saydo, letta dal file, mai stampata.

    <python con anthropic> giudice6.py claude-opus-5-5 claude-sonnet-5-5
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import anthropic

QUI = os.path.dirname(os.path.abspath(__file__))
SUFFISSO = os.environ.get('BANCO_SUFFISSO', '')   # 07/12: '_archi' per la variante ARCHI (file nuovi)
PROMPT = open(os.path.join(QUI, 'giudice6_prompt.txt'), encoding='utf-8').read()
CAMPI = ('vecchio_come_vero', 'distorsione', 'segnato_come_passato')


def giudica(client, model, p):
    testo = PROMPT
    for k in ('data_testo', 'data_pensiero', 'testo', 'pensiero'):
        testo = testo.replace('{' + k + '}', str(p[k]).strip())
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
        if g and all(isinstance(g.get(c), bool) for c in CAMPI):
            return {'id': p['id'], **{c: g[c] for c in CAMPI}, 'motivo': str(g.get('motivo') or ''),
                    'uso': {'in': r.usage.input_tokens, 'out': r.usage.output_tokens}}
    return {'id': p['id'], 'errore': risposta[:300]}


def main():
    client = anthropic.Anthropic(api_key=os.environ['ANTHROPIC_API_KEY'],
                                 max_retries=4)
    punti = [json.loads(l) for l in open(os.path.join(QUI, f'giudice6_punti{SUFFISSO}.jsonl'), encoding='utf-8')]
    for model in sys.argv[1:]:
        out = os.path.join(QUI, f'giudizi6{SUFFISSO}_{model}.jsonl')
        fatti = {json.loads(l)['id'] for l in open(out, encoding='utf-8')} if os.path.exists(out) else set()
        resto = [p for p in punti if p['id'] not in fatti]
        print(model, 'da giudicare:', len(resto), flush=True)
        with ThreadPoolExecutor(4) as ex, open(out, 'a', encoding='utf-8') as f:
            for g in ex.map(lambda p: giudica(client, model, p), resto):
                f.write(json.dumps(g, ensure_ascii=False) + '\n')
                f.flush()
        gg = [json.loads(l) for l in open(out, encoding='utf-8')]
        print(model, 'fatti', len(gg), 'senza esito', sum(1 for g in gg if 'errore' in g),
              'token in', sum(g.get('uso', {}).get('in', 0) for g in gg),
              'out', sum(g.get('uso', {}).get('out', 0) for g in gg), flush=True)


if __name__ == '__main__':
    main()
