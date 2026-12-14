"""Lo spoglio della lettura cieca delle predizioni (14/12/2026), secondo CRITERI.md."""
import json
import os
from collections import defaultdict

from scipy.stats import fisher_exact

QUI = os.path.dirname(os.path.abspath(__file__))
K = {j['id']: j for j in map(json.loads, open(os.path.join(QUI, 'chiave.jsonl')))}


def carica(m):
    return {j['id']: j for j in map(json.loads, open(os.path.join(QUI, f'giudizi_{m}.jsonl'))) if j.get('previsione')}


def kappa(a, b):
    ids = [i for i in a if i in b]
    x = [a[i] for i in ids]; y = [b[i] for i in ids]
    po = sum(p == q for p, q in zip(x, y)) / len(ids)
    cats = set(x) | set(y)
    pe = sum((x.count(c) / len(ids)) * (y.count(c) / len(ids)) for c in cats)
    return round((po - pe) / (1 - pe), 2), len(ids)


out = {}
G = {m: carica(m) for m in ('claude-opus-5-5', 'claude-sonnet-5-5')}
for m, g in G.items():
    res = {}
    for nome, filtro in (('tutti i cicli', lambda k: True), ('punti', lambda k: k['punto']),
                         ('tenuti', lambda k: k['tenuto']), ('punti tenuti', lambda k: k['punto'] and k['tenuto'])):
        t = defaultdict(lambda: {'n': 0, 'prev': 0, 'esplicita': 0, 'implicita': 0, 'verifica': 0, 'P': 0})
        for i, v in g.items():
            k = K[i]
            if not filtro(k):
                continue
            s = t[k['cond']]
            s['n'] += 1
            s['prev'] += v['previsione'] != 'nessuna'
            s[v['previsione']] = s.get(v['previsione'], 0) + 1
            s['verifica'] += v['verifica']
            s['P'] += k['P']
        for c, s in t.items():
            s['quota_prev'] = round(s['prev'] / s['n'], 3)
            s['quota_ver'] = round(s['verifica'] / s['n'], 3)
        kb, bb = t['K'], t['B']
        _, p = fisher_exact([[kb['prev'], kb['n'] - kb['prev']], [bb['prev'], bb['n'] - bb['prev']]], alternative='less')
        _, pv = fisher_exact([[kb['verifica'], kb['n'] - kb['verifica']], [bb['verifica'], bb['n'] - bb['verifica']]],
                             alternative='less')
        res[nome] = {'per_condizione': {c: dict(t[c]) for c in 'BRXK'}, 'K<B predizione p': round(p, 4),
                     'K<B verifica p': round(pv, 4)}
    # accordo con le espressioni fisse
    acc = sum((v['previsione'] != 'nessuna') == K[i]['P'] for i, v in g.items()) / len(g)
    res['accordo con le espressioni fisse'] = round(acc, 3)
    out[m] = res
a, b = G['claude-opus-5-5'], G['claude-sonnet-5-5']
out['kappa predizione sì/no'] = kappa({i: v['previsione'] != 'nessuna' for i, v in a.items()},
                                      {i: v['previsione'] != 'nessuna' for i, v in b.items()})
out['kappa verifica'] = kappa({i: v['verifica'] for i, v in a.items()}, {i: v['verifica'] for i, v in b.items()})
json.dump(out, open(os.path.join(QUI, 'esito.json'), 'w'), ensure_ascii=False, indent=1)
for m in G:
    print('==', m)
    for nome in ('tutti i cicli', 'punti', 'tenuti'):
        r = out[m][nome]
        print(' ', nome, {c: (s['prev'], s['n'], s['quota_prev'], 'impl', s.get('implicita', 0), 'ver', s['quota_ver'])
                          for c, s in r['per_condizione'].items()}, 'K<B p', r['K<B predizione p'], 'ver p', r['K<B verifica p'])
    print('  accordo con le espressioni fisse', out[m]['accordo con le espressioni fisse'])
print('kappa', out['kappa predizione sì/no'], out['kappa verifica'])
