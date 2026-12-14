"""I temi dei cicli nel tempo (14/12/2026): una verifica del «niente collasso» chiesta da un revisore.

Stesse copie della memoria (30/11) e stessi cicli della figura settimanale. Per ogni agente:
  - k-means sui vettori di tutti i cicli (k = 15, 30, 50, scelti prima di guardare), e per mese l'entropia
    normalizzata della distribuzione sui temi e la quota del tema più frequente;
  - il Vendi score per mese (nucleo coseno) su 150 cicli presi a caso, media di 20 estrazioni.
Se i cicli collassassero su pochi temi, l'entropia e il Vendi calerebbero e la quota del primo tema salirebbe.
Solo lettura, niente modelli. Scrive temi_nel_tempo.json.
"""
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import banco_richiamo as br          # noqa: E402

SEME = 20261214


def cicli(scope):
    sys.path.insert(0, os.path.join(br.ROOT, 'scripts'))
    from memory_system import MemorySystem
    import banco_memoria as bm
    vs = MemorySystem(os.path.join(br.COPIE, scope), bm.EMBEDDER).vector_store
    out = []
    for pos, doc_id in vs.index_to_docstore_id.items():
        doc = vs.docstore._dict.get(doc_id)
        if doc is None or not doc.page_content.startswith('Autonomous reflection'):
            continue
        ts = str(doc.metadata.get('timestamp', ''))[:19]
        if ts:
            out.append((ts, pos))
    out.sort()
    v = np.array([vs.index.reconstruct(int(p)) for _, p in out], dtype='float64')
    v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-12
    return [t[:7] for t, _ in out], v


def kmeans(x, k, rng, giri=60):
    c = x[rng.choice(len(x), k, replace=False)]
    for _ in range(giri):
        lab = np.argmax(x @ c.T, axis=1)          # vettori normalizzati: coseno
        nuovi = np.array([x[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
        nuovi /= np.linalg.norm(nuovi, axis=1, keepdims=True) + 1e-12
        if np.allclose(nuovi, c):
            break
        c = nuovi
    return lab


def vendi(x):
    kmat = np.clip(x @ x.T, 0, None) / len(x)
    ev = np.linalg.eigvalsh(kmat)
    ev = ev[ev > 1e-12]
    return float(np.exp(-(ev * np.log(ev)).sum()))


def main():
    os.environ.setdefault('FRIDA_EMBEDDING_DEVICE', 'cpu')
    rng = np.random.default_rng(SEME)
    tutto = {}
    for scope, nome in (('mentor', 'Agent 1'), ('creative_coach', 'Agent 2')):
        mesi, v = cicli(scope)
        ris = {}
        per_mese = defaultdict(list)
        for i, m in enumerate(mesi):
            per_mese[m].append(i)
        for k in (15, 30, 50):
            lab = kmeans(v, k, rng)
            for m, idx in sorted(per_mese.items()):
                if len(idx) < 100:
                    continue
                cnt = Counter(lab[idx])
                p = np.array(list(cnt.values()), dtype=float) / len(idx)
                ris.setdefault(m, {'n': len(idx)})
                ris[m][f'H{k}'] = round(float(-(p * np.log(p)).sum() / np.log(k)), 3)
                ris[m][f'top{k}'] = round(float(p.max()), 3)
        for m, idx in sorted(per_mese.items()):
            if m not in ris:
                continue
            vals = [vendi(v[rng.choice(idx, 150, replace=False)]) for _ in range(20)]
            ris[m]['vendi150'] = round(float(np.mean(vals)), 2)
        tutto[nome] = ris
        print(nome)
        for m, r in sorted(ris.items()):
            print(' ', m, r)
    json.dump(tutto, open(os.path.join(QUI, 'temi_nel_tempo.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
