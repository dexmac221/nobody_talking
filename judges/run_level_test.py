"""Run-level check of the take-up test (added 14/12/2026 after a review).

The points of one run are not independent. Here each run (bench folder) is one unit: an exact permutation
test of the condition labels over the runs, statistic = difference of pooled take-up proportions,
one-sided. Reads the key and the verdicts of both judges from this folder.
"""
import collections, itertools, json

KEY = {j['id']: j for j in map(json.loads, open('giudice_chiave.jsonl'))}

def runs_of(verdicts):
    runs, cond = collections.defaultdict(lambda: [0, 0]), {}
    for i, k in KEY.items():
        if i not in verdicts:
            continue
        r = runs[k['cartella']]
        r[0] += verdicts[i]['esito'] != 'ignorato'
        r[1] += 1
        cond[k['cartella']] = k['cond']
    return {c: [tuple(runs[r]) for r in runs if cond[r] == c] for c in 'BRX'}

def pooled(rs):
    return sum(x for x, _ in rs) / sum(n for _, n in rs)

def perm(a, b):
    allr, n = a + b, len(a)
    obs = pooled(a) - pooled(b)
    hits = total = 0
    for idx in itertools.combinations(range(len(allr)), n):
        s = set(idx)
        d = pooled([allr[i] for i in s]) - pooled([allr[i] for i in range(len(allr)) if i not in s])
        hits += d >= obs - 1e-12
        total += 1
    return obs, hits / total, total

for judge in ('claude-opus-5-5', 'claude-sonnet-5-5'):
    v = {j['id']: j for j in map(json.loads, open(f'giudizi_{judge}.jsonl'))}
    by = runs_of(v)
    for a, b in (('R', 'B'), ('R', 'X'), ('X', 'B')):
        d, p, t = perm(by[a], by[b])
        print(f'{judge}  {a} vs {b}: runs {len(by[a])}/{len(by[b])}, diff {d:.3f}, one-sided p = {p:.4f} ({t} permutations)')


# --- added the same day after a second review: effect sizes, cluster bootstrap, leave-one-run-out ---
import numpy as np
from scipy.stats import fisher_exact

def fisher(a, b):
    xa, na = sum(x for x, _ in a), sum(n for _, n in a)
    xb, nb = sum(x for x, _ in b), sum(n for _, n in b)
    return fisher_exact([[xa, na - xa], [xb, nb - xb]], alternative='greater')

def boot(a, b, reps=20000, seed=20261214):
    rng = np.random.default_rng(seed)
    a, b = np.array(a), np.array(b)
    out = []
    for _ in range(reps):
        A = a[rng.integers(0, len(a), len(a))]
        B = b[rng.integers(0, len(b), len(b))]
        out.append(A[:, 0].sum() / A[:, 1].sum() - B[:, 0].sum() / B[:, 1].sum())
    return np.percentile(out, [2.5, 97.5])

def leave_one_out(a, b):
    ps = [fisher(a[:i] + a[i + 1:], b)[1] for i in range(len(a))]
    ps += [fisher(a, b[:i] + b[i + 1:])[1] for i in range(len(b))]
    return min(ps), max(ps)

for judge in ('claude-opus-5-5', 'claude-sonnet-5-5'):
    v = {j['id']: j for j in map(json.loads, open(f'giudizi_{judge}.jsonl'))}
    by = runs_of(v)
    for a, b in (('R', 'B'), ('R', 'X'), ('X', 'B')):
        odds, p = fisher(by[a], by[b])
        lo, hi = boot(by[a], by[b])
        pmin, pmax = leave_one_out(by[a], by[b])
        print(f'{judge}  {a} vs {b}: risk difference {pooled(by[a]) - pooled(by[b]):+.3f} '
              f'[{lo:+.3f}, {hi:+.3f}] (run bootstrap), odds ratio {odds:.2f}, Fisher p = {p:.4f}, '
              f'leave-one-run-out p in [{pmin:.4f}, {pmax:.4f}]')
