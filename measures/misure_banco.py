"""Le misure del banco sulla curiosità (01/12/2026), fissate PRIMA di guardare i risultati.

Per una corsa (la chat del clone e il suo `involuntary_ledger.jsonl`, se c'è), sui soli cicli autonomi:
  - indagine (misura 7, «environmental curiosity» di Engländer et al. 2026): nello stesso ciclo o nel successivo,
    un'azione per controllare — `watch`/`ptz`/`search` (rete)/`memory_search`/`memory_recall`/`diary_search`/
    `graph_evidence` — e se è LEGATA al brano iniettato (il posto o la domanda condividono parole piene col brano);
  - previsione e verifica nel testo (le stesse espressioni di previsioni_nel_tempo.py);
  - novità: somiglianza lessicale coi 20 cicli prima (le parole piene nuove), come in cicli_in_tondo.py.
Nei cicli senza iniezione (B, il bruco vuoto) si prendono come punti di confronto i cicli 3, 6, 9…, gli stessi in cui
il clone con iniezione l'avrebbe ricevuta. Il giudizio «il pensiero è arrivato altrove?» lo dà a parte il giudice
(giudice_prompt.txt), alla cieca sulla condizione.

    python3 misure_banco.py <chat_history.txt> [involuntary_ledger.jsonl] [--da "YYYY-MM-DD HH:MM:SS"]
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'banco_richiamo_20261130'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import banco_guardare as bg        # noqa: E402  (il lettore della chat coi comandi)
import native_tools as NT          # noqa: E402

INDAGINE = {'watch', 'ptz', 'search', 'memory_search', 'memory_recall', 'diary_search', 'diary_recent', 'diary_date',
            'graph_evidence', 'view', 'mirror'}
PAROLA = re.compile(r"[a-zàèéìòù]{5,}")
P = re.compile(r"\b(mi aspetto|mi aspettavo|prevedo|previsione|scommetto|dovrebbe (?:essere|esserci|vedersi|arrivare)|"
               r"sarà ancora|se ho ragione|ipotesi)", re.I)
V = re.compile(r"\b(vediamo se|controllo (?:se|adesso|subito)|verifico|verificare|lo controllo|vado a vedere|guardo se|"
               r"confronto)", re.I)


def parole(t):
    return set(PAROLA.findall(str(t or '').lower()))


def cicli(chat, da=None):
    vs = bg.voci_con_comandi(chat)
    out = []
    for k, v in enumerate(vs):
        if v['r'] != 'assistant' or (k and vs[k - 1]['r'] == 'user') or (da and v['t'] < da):
            continue
        out.append({'t': v['t'], 'testo': v['x'], 'cmd': NT.commands_of(v['d'])})
    return out


def misura(chat, ledger=None, da=None):
    cc = cicli(chat, da)
    iniezioni = []
    if ledger and os.path.exists(ledger):
        for r in (json.loads(l) for l in open(ledger, encoding='utf-8') if l.strip()):
            t = datetime.fromisoformat(r['t'])
            k = next((i for i, c in enumerate(cc) if c['t'] >= t), None)   # il ciclo che l'ha ricevuta
            if k is not None:
                iniezioni.append((k, r))
    punti = iniezioni or [(k, None) for k in range(2, len(cc), 3)]
    res = {'cicli': len(cc), 'punti': len(punti), 'indagine': 0, 'indagine_legata': 0, 'previsione': 0,
           'verifica': 0, 'parole_nuove': []}
    for k, r in punti:
        brano = parole((r or {}).get('testo', ''))
        azioni = [c for c in cc[k]['cmd'] + (cc[k + 1]['cmd'] if k + 1 < len(cc) else [])
                  if str(c.get('command')).lower() in INDAGINE]
        res['indagine'] += bool(azioni)
        res['indagine_legata'] += any(brano & parole(' '.join(str(c.get(x) or '') for x in ('place', 'question', 'value', 'query')))
                                      for c in azioni) if brano else 0
        res['previsione'] += bool(P.search(cc[k]['testo']))
        res['verifica'] += bool(V.search(cc[k]['testo']))
        if k >= 20:
            prima = set().union(*(parole(c['testo']) for c in cc[k - 20:k]))
            mie = parole(cc[k]['testo'])
            if mie:
                res['parole_nuove'].append(len(mie - prima) / len(mie))
    n = max(1, res['punti'])
    pn = res.pop('parole_nuove')
    return {**res, 'quota_indagine': round(res['indagine'] / n, 3), 'quota_legata': round(res['indagine_legata'] / n, 3),
            'quota_previsione': round(res['previsione'] / n, 3), 'quota_verifica': round(res['verifica'] / n, 3),
            'parole_nuove_media': round(sum(pn) / len(pn), 3) if pn else None}


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    da = None
    if '--da' in sys.argv:
        da = datetime.fromisoformat(sys.argv[sys.argv.index('--da') + 1])
        args = [a for a in args if a != sys.argv[sys.argv.index('--da') + 1]]
    print(json.dumps(misura(args[0], args[1] if len(args) > 1 else None, da), ensure_ascii=False, indent=1))
