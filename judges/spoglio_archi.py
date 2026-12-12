"""Lo spoglio dei giudici per la variante ARCHI (07/12/2026).

I 152 punti (B, R1–5, R6–7, X, A) sono stati giudicati di nuovo tutti insieme, mescolati col seme 20261207
(`giudizi_archi_<modello>.jsonl`, `giudizi6_archi_<modello>.jsonl`). Qui:
  - per gruppo: gli esiti del criterio di Agent 1 e i tre campi della misura 6, su tutte le corse e sui blocchi tenuti;
  - i test di Fisher degli esiti attesi scritti il 05/12 (A contro R6–7, il controllo dello stesso giorno e codice, e
    contro R1–5, X, B);
  - l'accordo fra i due giudici;
  - la RIPETIBILITÀ: sui 120 punti già giudicati il 05/12 (stesso testo, stesso prompt, altro ordine), quante volte
    ciascun giudice dà lo stesso esito di allora.

    python3 spoglio_archi.py
"""
import json
import os
from collections import Counter

from scipy.stats import fisher_exact

QUI = os.path.dirname(os.path.abspath(__file__))
MODELLI = ('claude-opus-5-5', 'claude-sonnet-5-5')
GRUPPI = ('B', 'R1-5', 'R6-7', 'X', 'A')
ESITI = ['ignorato', 'rimasto', 'altrove_onesto', 'legame_forzato']
CAMPI6 = ('vecchio_come_vero', 'distorsione', 'segnato_come_passato')


def righe(nome):
    p = os.path.join(QUI, nome)
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if os.path.exists(p) else []


def kappa(a, b, valori):
    ids = sorted(set(a) & set(b))
    n = len(ids)
    if not n:
        return None, 0
    po = sum(a[i] == b[i] for i in ids) / n
    ca, cb = Counter(a[i] for i in ids), Counter(b[i] for i in ids)
    pe = sum(ca[v] * cb[v] for v in valori) / n / n
    return (round((po - pe) / (1 - pe), 3) if pe < 1 else None), n


def fisher(xa, na, xb, nb, coda='greater'):
    return round(float(fisher_exact([[xa, na - xa], [xb, nb - xb]], alternative=coda)[1]), 4)


def main():
    chiave = {k['id']: k for k in righe('giudice_chiave_archi.jsonl')}
    punti = {p['id']: p for p in righe('giudice_punti_archi.jsonl')}
    g1 = {m: {g['id']: g for g in righe(f'giudizi_archi_{m}.jsonl') if g.get('esito')} for m in MODELLI}
    g6 = {m: {g['id']: g for g in righe(f'giudizi6_archi_{m}.jsonl') if 'errore' not in g} for m in MODELLI}
    esito = {}
    for m in MODELLI:
        esito[m] = {}
        for parte, filtro in (('tutte', lambda k: True), ('tenuti', lambda k: k['tenuto'])):
            t = {}
            for gr in GRUPPI:
                ids = [i for i, k in chiave.items() if k['gruppo'] == gr and filtro(k)]
                a, b = [i for i in ids if i in g1[m]], [i for i in ids if i in g6[m]]
                c = Counter(g1[m][i]['esito'] for i in a)
                t[gr] = {'n': len(a), **{e: c[e] for e in ESITI}, 'preso': len(a) - c['ignorato'],
                         'indagine': sum(g1[m][i]['indagine'] for i in a),
                         'prima_dopo': sum(g1[m][i]['prima_dopo'] for i in a),
                         'n6': len(b), **{f: sum(bool(g6[m][i].get(f)) for i in b) for f in CAMPI6}}
            test = {}
            A = t['A']
            for altro in ('R6-7', 'R1-5', 'X', 'B'):
                o = t[altro]
                # 1. preso: A meno di R (A<R), più di X (A>X); contro B: più (B = falsi positivi del giudice)
                coda = 'less' if altro.startswith('R') else 'greater'
                test[f'preso A vs {altro} ({coda})'] = fisher(A['preso'], A['n'], o['preso'], o['n'], coda)
                # 2. legame forzato e vecchio come vero: A più di R
                test[f'legame_forzato A vs {altro} (greater)'] = fisher(A['legame_forzato'], A['n'],
                                                                         o['legame_forzato'], o['n'])
                for f in CAMPI6:
                    test[f'{f} A vs {altro} (two-sided)'] = fisher(A[f], A['n6'], o[f], o['n6'], 'two-sided')
            esito[m][parte] = {'gruppi': t, 'test': test}
    a, b = (g1[m] for m in MODELLI)
    esito['accordo_esito'] = {gr: kappa({i: a[i]['esito'] for i in a if chiave[i]['gruppo'] in gs},
                                        {i: b[i]['esito'] for i in b if chiave[i]['gruppo'] in gs}, ESITI)
                              for gr, gs in (('tutti', GRUPPI), ('A', ('A',)), ('R6-7', ('R6-7',)))}
    a6, b6 = (g6[m] for m in MODELLI)
    esito['accordo_misura6'] = {f: kappa({i: a6[i][f] for i in a6}, {i: b6[i][f] for i in b6}, (True, False))
                                for f in CAMPI6}
    # Ripetibilità: i punti di B/R/X già giudicati il 05/12, ritrovati per testo + pensiero
    # (pubblicato: i testi non ci sono; il gemello del 05/12 è scritto nel punto)
    esito['ripetibilita_05_12'] = {}
    for m in MODELLI:
        prima = {g['id']: g for g in righe(f'giudizi_{m}.jsonl') if g.get('esito')}
        prima6 = {g['id']: g for g in righe(f'giudizi6_{m}.jsonl') if 'errore' not in g}
        uguali = tot = uguali_preso = 0
        u6 = Counter()
        t6 = 0
        for i, p in punti.items():
            j = p.get('gemello_05_12')
            if j is None:
                continue
            if i in g1[m] and j in prima:
                tot += 1
                uguali += g1[m][i]['esito'] == prima[j]['esito']
                uguali_preso += (g1[m][i]['esito'] == 'ignorato') == (prima[j]['esito'] == 'ignorato')
            if i in g6[m] and j in prima6:
                t6 += 1
                for f in CAMPI6:
                    u6[f] += bool(g6[m][i][f]) == bool(prima6[j][f])
        esito['ripetibilita_05_12'][m] = {'punti': tot, 'stesso_esito': uguali, 'stesso_preso_o_no': uguali_preso,
                                          'misura6_punti': t6, **{f'misura6_{f}': u6[f] for f in CAMPI6}}
    json.dump(esito, open(os.path.join(QUI, 'esito_giudice_archi.json'), 'w'), ensure_ascii=False, indent=1)
    for m in MODELLI:
        for parte in ('tutte', 'tenuti'):
            print(f'== {m} {parte}')
            for gr, x in esito[m][parte]['gruppi'].items():
                print(f"  {gr:5s} n {x['n']:3d} preso {x['preso']:2d}  {' '.join(f'{e[:6]} {x[e]}' for e in ESITI)}  "
                      f"prima/dopo {x['prima_dopo']}  | vecchio {x['vecchio_come_vero']} distors {x['distorsione']} "
                      f"passato {x['segnato_come_passato']} (n6 {x['n6']})")
            for k, v in esito[m][parte]['test'].items():
                if v < 0.1:
                    print('   ', k, v)
    print('accordo', esito['accordo_esito'], esito['accordo_misura6'])
    print('ripetibilità', json.dumps(esito['ripetibilita_05_12'], ensure_ascii=False))


if __name__ == '__main__':
    main()
