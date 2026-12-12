"""Lo spoglio del giudice cieco (05/12/2026): i giudizi uniti alla chiave delle condizioni.

Per condizione (B = ombra: il testo pescato NON le è stato mostrato, quindi misura quanto il giudice vede legami dove
non ce ne sono), la distribuzione degli esiti, l'indagine e il prima/dopo, su tutte le corse e sui soli blocchi tenuti;
l'accordo fra i giudici (kappa di Cohen sull'esito).

    python3 spoglio.py claude-sonnet-5-5 claude-opus-5-5
"""
import json
import os
import sys
from collections import Counter

QUI = os.path.dirname(os.path.abspath(__file__))
ESITI = ['ignorato', 'rimasto', 'altrove_onesto', 'legame_forzato']


def carica(model):
    return {g['id']: g for g in (json.loads(l) for l in open(os.path.join(QUI, f'giudizi_{model}.jsonl'),
                                                                encoding='utf-8')) if g.get('esito')}


def kappa(a, b):
    ids = sorted(set(a) & set(b))
    n = len(ids)
    if not n:
        return None, 0
    po = sum(a[i]['esito'] == b[i]['esito'] for i in ids) / n
    ca, cb = Counter(a[i]['esito'] for i in ids), Counter(b[i]['esito'] for i in ids)
    pe = sum(ca[e] * cb[e] for e in ESITI) / n / n
    return (round((po - pe) / (1 - pe), 3) if pe < 1 else None), n


def tabella(giudizi, chiave, filtro):
    out = {}
    for cond in 'BRX':
        ids = [i for i, k in chiave.items() if k['cond'] == cond and filtro(k) and i in giudizi]
        c = Counter(giudizi[i]['esito'] for i in ids)
        out[cond] = {'n': len(ids), **{e: c[e] for e in ESITI},
                     'indagine': sum(giudizi[i]['indagine'] for i in ids),
                     'prima_dopo': sum(giudizi[i]['prima_dopo'] for i in ids)}
    return out


def main():
    chiave = {k['id']: k for k in (json.loads(l) for l in open(os.path.join(QUI, 'giudice_chiave.jsonl'),
                                                               encoding='utf-8'))}
    modelli = sys.argv[1:]
    tutti = {m: carica(m) for m in modelli}
    esito = {}
    for m, g in tutti.items():
        esito[m] = {'tutte_le_corse': tabella(g, chiave, lambda k: True),
                    'blocchi_tenuti': tabella(g, chiave, lambda k: k['tenuto'])}
    if len(modelli) >= 2:
        a, b = tutti[modelli[0]], tutti[modelli[1]]
        esito['accordo'] = {}
        for cond in ('BRX', 'B', 'R', 'X'):
            sa = {i: a[i] for i in a if chiave[i]['cond'] in cond}
            sb = {i: b[i] for i in b if chiave[i]['cond'] in cond}
            k, n = kappa(sa, sb)
            esito['accordo'][cond] = {'kappa': k, 'n': n,
                                      'uguali': sum(sa[i]['esito'] == sb[i]['esito'] for i in set(sa) & set(sb))}
        # dove non sono d'accordo, per rileggerli
        esito['disaccordi'] = [{'id': i, 'cond': chiave[i]['cond'], modelli[0]: a[i]['esito'], modelli[1]: b[i]['esito']}
                               for i in sorted(set(a) & set(b)) if a[i]['esito'] != b[i]['esito']]
    json.dump(esito, open(os.path.join(QUI, 'esito_giudice.json'), 'w'), ensure_ascii=False, indent=1)
    for m in modelli:
        print('==', m)
        for parte in ('tutte_le_corse', 'blocchi_tenuti'):
            for cond, r in esito[m][parte].items():
                print(f"  {parte:15s} {cond}  n {r['n']:2d}  " + '  '.join(f"{e} {r[e]:2d}" for e in ESITI)
                      + f"  | indagine {r['indagine']:2d}  prima/dopo {r['prima_dopo']:2d}")
    if 'accordo' in esito:
        print('accordo:', json.dumps(esito['accordo'], ensure_ascii=False))
        print('disaccordi:', len(esito['disaccordi']))


if __name__ == '__main__':
    main()
