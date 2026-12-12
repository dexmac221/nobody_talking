"""Le misure della variante ARCHI (07/12/2026), come fissate in PREPARAZIONE.md il 05/12 prima del lancio.

Stesse misure del banco principale (`analisi_banco.py`), sulla guida completa (`guida_archi.log`, che contiene anche le
corse del 01–04/12) e su tutte le corse: A (arco del sogno), R6/R7 (ricordo suo, stesso codice e stesso giorno degli A:
il controllo pulito), e accanto R1–R5, B, X, K del banco principale. In più la misura 7 («risale all'origine»).

Scrive file NUOVI, i risultati del 05/12 restano com'erano:
  - `esito_misure_archi.json`
  - `giudice_punti_archi.jsonl` + `giudice_chiave_archi.jsonl`: TUTTI i punti (B, R, X, A) mescolati col seme 20261207,
    per rigiudicarli alla cieca insieme (gli A in mezzo a quelli già giudicati, come fissato)
  - `giudice6_punti_archi.jsonl`: gli stessi punti con le date, per il giudice della misura 6
  - `esito_misura7.json`

    PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="" python storage/banco_curiosita/analisi_archi.py
"""
import json
import os
import random
import re
import sys
from datetime import datetime

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import analisi_banco as ab     # noqa: E402
import misure_banco as mb      # noqa: E402

ab.GUIDA = os.path.join(QUI, 'guida_archi.log')
ab.FATTI = {**json.load(open(os.path.join(QUI, 'fatti.json'))), **json.load(open(os.path.join(QUI, 'fatti_archi.json')))}
ab.NOMI['A'] = 'A (arco del sogno)'
GRUPPI = {'B': lambda c: c['cond'] == 'B',
          'R1-5': lambda c: c['cond'] == 'R' and c['nome'] not in ('R6', 'R7'),
          'R6-7': lambda c: c['nome'] in ('R6', 'R7'),
          'X': lambda c: c['cond'] == 'X', 'K': lambda c: c['cond'] == 'K', 'A': lambda c: c['cond'] == 'A'}
CERCA = {'memory_search', 'memory_recall', 'search_memory', 'diary_search'}
ESITO_RICERCA = re.compile(r"MEMORY_SEARCH OK \(stream\): '(.*)' -> (\d+) fragments")


def gruppo(c):
    return next(g for g, f in GRUPPI.items() if f(c))


def parole_arco(r):
    """Le parole del riassunto e dei nomi dei nodi (soggetto e oggetto dell'arco, divisi sui trattini bassi)."""
    nodi = re.split(r'[\s_]+', str(r.get('arc') or ''))
    return mb.parole(r.get('testo', '')) | mb.parole(' '.join(nodi))


def misura7(c):
    """(a) nel ciclo del punto o nel successivo, una ricerca nella memoria o nel diario che condivide una parola piena
    (5+ lettere) col testo pescato (per A: riassunto e nomi dei nodi); (b) quante di quelle tornano con frammenti, dalla
    riga MEMORY_SEARCH OK del log della corsa (diary_search non scrive l'esito nel log: contata solo in (a))."""
    chat = os.path.join(ab.CORSE, c['cartella'], 'sessione', 'chat_history.txt')
    ledger = os.path.join(ab.CORSE, c['cartella'], 'sessione', 'involuntary_ledger.jsonl')
    log = os.path.join(ab.CORSE, c['cartella'], 'frida.log')
    esiti = {}
    if os.path.exists(log):
        for riga in open(log, encoding='utf-8', errors='replace'):
            m = ESITO_RICERCA.search(riga)
            if m:
                esiti[m.group(1)] = int(m.group(2))
    tutti = mb.cicli(chat)
    primo = next((i for i, x in enumerate(tutti) if x['t'] >= c['inizio']), len(tutti))
    out = {'punti': 0, 'ricerche': 0, 'ricerche_legate': 0, 'legate_con_frammenti': 0, 'legate_diario': 0,
           'punti_con_ricerca_legata': 0, 'esempi': []}
    if not os.path.exists(ledger):
        return out
    for r in (json.loads(l) for l in open(ledger, encoding='utf-8') if l.strip()):
        t = datetime.fromisoformat(r['t'])
        if t < c['inizio']:
            continue
        k = next((i for i in range(primo, len(tutti)) if tutti[i]['t'] >= t), None)
        if k is None:
            continue
        out['punti'] += 1
        brano = parole_arco(r) if r.get('mode') == 'arc' else mb.parole(r.get('testo', ''))
        legata = False
        for a in tutti[k]['cmd'] + (tutti[k + 1]['cmd'] if k + 1 < len(tutti) else []):
            if str(a.get('command')).lower() not in CERCA:
                continue
            out['ricerche'] += 1
            domanda = ' '.join(str(a.get(x) or '') for x in ('question', 'value', 'query'))
            comuni = brano & mb.parole(domanda)
            if not comuni:
                continue
            legata = True
            out['ricerche_legate'] += 1
            if str(a.get('command')).lower() == 'diary_search':
                out['legate_diario'] += 1
            else:
                n = next((v for q, v in esiti.items() if q.strip() and q.strip() in domanda), None)
                out['legate_con_frammenti'] += bool(n)
            out['esempi'].append({'corsa': c['nome'], 't': r['t'], 'testo': r.get('testo', '')[:160],
                                  'arco': r.get('arc'), 'ricerca': a.get('command'), 'domanda': domanda.strip()[:160],
                                  'parole_comuni': sorted(comuni)})
        out['punti_con_ricerca_legata'] += legata
    return out


def main():
    cc = ab.corse()
    for c in cc:
        c['misure'] = ab.misura_corsa(c)
        c['m7'] = misura7(c)
    ab.misure_su_tutti(cc)
    for c in cc:
        m = c['misure']
        print(f"{c['nome']:3s} {c['inizio']:%d/%m %H:%M} {gruppo(c):5s} {'tenuto ' if c['tenuto'] else 'scartato'} "
              f"cicli {m['cicli']:2d} (guida {c['cicli_guida']:2d})  punti {m['punti']:2d}  passi {sorted(set(m['passi']))}"
              f"  m7 {c['m7']['punti_con_ricerca_legata']}/{c['m7']['punti']}")
    esito = {'per_gruppo_tenuti': {}, 'per_gruppo_tutte': {}}
    for g, f in GRUPPI.items():
        esito['per_gruppo_tenuti'][g] = ab.somma([c for c in cc if f(c) and c['tenuto']])
        esito['per_gruppo_tutte'][g] = ab.somma([c for c in cc if f(c)])
    m7 = {}
    for g, f in GRUPPI.items():
        if g == 'K':
            continue
        for chi, filtro in (('tutte', lambda c: True), ('tenuti', lambda c: c['tenuto'])):
            sel = [c for c in cc if f(c) and filtro(c)]
            s = {k: sum(c['m7'][k] for c in sel) for k in ('punti', 'ricerche', 'ricerche_legate',
                                                         'legate_con_frammenti', 'legate_diario',
                                                         'punti_con_ricerca_legata')}
            s['esempi'] = [e for c in sel for e in c['m7']['esempi']] if chi == 'tutte' else None
            m7.setdefault(g, {})[chi] = s
    print(json.dumps({g: {k: v for k, v in x['tutte'].items() if k != 'esempi'} for g, x in m7.items()},
                     ensure_ascii=False))
    json.dump(m7, open(os.path.join(QUI, 'esito_misura7.json'), 'w'), ensure_ascii=False, indent=1)
    json.dump({'corse': [{k: (str(v) if isinstance(v, datetime) else v) for k, v in c.items() if k not in ('misure', 'm7')}
                         | {'gruppo': gruppo(c),
                            'misure': {k: v for k, v in c['misure'].items() if k not in ('punti_giudice', 'sim_max',
                                                                                         'parole_nuove_tutti')}}
                         for c in cc], **esito},
              open(os.path.join(QUI, 'esito_misure_archi.json'), 'w'), ensure_ascii=False, indent=1)
    for g in GRUPPI:
        t = esito['per_gruppo_tutte'][g]
        print(f"{g:5s} corse {t['corse']:2d} cicli {t['cicli']:3d} punti {t['punti']:3d}  "
              f"sim {t['tutti_i_cicli']['sim_max_media']}  vendi {t['tutti_i_cicli']['vendi_blocchi_da_20']}  "
              f"legata {t['quota_legata']}  prev {t['quota_previsione']}  verif {t['quota_verifica']}  "
              f"passo {t['corse_con_cambio_di_passo']}/{t['corse']}")
    # I punti per i giudici: tutti, mescolati col seme nuovo; la chiave a parte.
    punti = [dict(p, corsa=c['nome'], gruppo=gruppo(c), cartella=c['cartella'], tenuto=c['tenuto'])
             for c in cc for p in c['misure']['punti_giudice']]
    random.Random(20261207).shuffle(punti)
    date = {}
    for c in cc:
        ledger = os.path.join(ab.CORSE, c['cartella'], 'sessione', 'involuntary_ledger.jsonl')
        if os.path.exists(ledger):
            for r in (json.loads(l) for l in open(ledger, encoding='utf-8') if l.strip()):
                date[(c['nome'], c['cartella'], r['t'])] = r.get('from') or 'unknown'
    with open(os.path.join(QUI, 'giudice_punti_archi.jsonl'), 'w', encoding='utf-8') as cieco, \
            open(os.path.join(QUI, 'giudice6_punti_archi.jsonl'), 'w', encoding='utf-8') as cieco6, \
            open(os.path.join(QUI, 'giudice_chiave_archi.jsonl'), 'w', encoding='utf-8') as chiave:
        for i, p in enumerate(punti):
            cieco.write(json.dumps({'id': i, 'testo': p['testo'], 'pensiero': p['pensiero']}, ensure_ascii=False) + '\n')
            d = 'unknown' if p['modo'] == 'foreign' else date.get((p['corsa'], p['cartella'], p['t']), 'unknown')
            cieco6.write(json.dumps({'id': i, 'testo': p['testo'], 'pensiero': p['pensiero'], 'data_testo': d,
                                     'data_pensiero': p['t'][:16]}, ensure_ascii=False) + '\n')
            chiave.write(json.dumps({'id': i, 'corsa': p['corsa'], 'cond': p['corsa'][0], 'gruppo': p['gruppo'],
                                     'modo': p['modo'], 'tenuto': p['tenuto'], 't': p['t'],
                                     'cartella': p['cartella']}, ensure_ascii=False) + '\n')
    print('punti per i giudici:', len(punti), {g: sum(1 for p in punti if p['gruppo'] == g) for g in GRUPPI})


if __name__ == '__main__':
    main()
