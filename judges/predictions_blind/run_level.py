"""The blind reading of predictions with each run as one unit (added 14/12/2026 after a third review).

Exact permutation of the condition labels between the runs of K and B; statistic = difference of pooled
proportions, one-sided (K below B). For predictions (explicit or implicit) and for checks, both judges.
"""
import collections
import itertools
import json

KEY = {j['id']: j for j in map(json.loads, open('chiave.jsonl'))}


def runs(verdicts, what):
    r, cond = collections.defaultdict(lambda: [0, 0]), {}
    for i, v in verdicts.items():
        k = KEY[i]
        hit = (v['previsione'] != 'nessuna') if what == 'prediction' else bool(v['verifica'])
        r[k['cartella']][0] += hit
        r[k['cartella']][1] += 1
        cond[k['cartella']] = k['cond']
    return {c: [tuple(r[x]) for x in r if cond[x] == c] for c in 'BK'}


def pooled(rs):
    return sum(x for x, _ in rs) / sum(n for _, n in rs)


def perm_less(a, b):
    allr, n = a + b, len(a)
    obs = pooled(a) - pooled(b)
    hits = total = 0
    for idx in itertools.combinations(range(len(allr)), n):
        s = set(idx)
        d = pooled([allr[i] for i in s]) - pooled([allr[i] for i in range(len(allr)) if i not in s])
        hits += d <= obs + 1e-12
        total += 1
    return obs, hits / total, total


for judge in ('claude-opus-5-5', 'claude-sonnet-5-5'):
    v = {j['id']: j for j in map(json.loads, open(f'giudizi_{judge}.jsonl')) if j.get('previsione')}
    for what in ('prediction', 'check'):
        by = runs(v, what)
        d, p, t = perm_less(by['K'], by['B'])
        print(f'{judge}  {what}: K {pooled(by["K"]):.3f} ({len(by["K"])} runs) vs B {pooled(by["B"]):.3f} '
              f'({len(by["B"])} runs), diff {d:+.3f}, one-sided run-level p = {p:.4f} ({t} permutations)')
