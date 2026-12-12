"""Misura 3 della scaletta (05/12/2026): la portata nel tempo.

Per ogni ciclo di ogni corsa: i 5 ricordi più vicini nella memoria di partenza del clone (congelata al 30/11 21:06,
`iniziale/memoria/creative_coach`), esclusi quelli superati da una correzione; la mediana della loro età in giorni
rispetto all'ora del ciclo. Il testo del ciclo entra come domanda (prefisso `query:` di e5, come nelle ricerche della
memoria), solo le sue parole. K ha la memoria vuota e non entra.

    PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="" python storage/banco_curiosita/misura3_portata.py
"""
import hashlib
import json
import os
import pickle
import statistics
import sys
from datetime import datetime

import faiss
import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import analisi_banco as ab     # noqa: E402

MEMORIA = os.path.join(QUI, 'iniziale', 'memoria', 'creative_coach', 'vector_store')
K = 5


def memoria():
    idx = faiss.read_index(os.path.join(MEMORIA, 'index.faiss'))
    docstore, idmap = pickle.load(open(os.path.join(MEMORIA, 'index.pkl'), 'rb'))[:2]
    V = idx.reconstruct_n(0, idx.ntotal).astype('float32')
    V /= np.linalg.norm(V, axis=1, keepdims=True) + 1e-9
    date, buoni = [], []
    for pos in range(idx.ntotal):
        md = docstore._dict[idmap[pos]].metadata
        date.append(datetime.fromisoformat(str(md['timestamp'])[:19]))
        buoni.append(str(md.get('superseded', '')).lower() not in ('true', '1'))
    buoni = np.array(buoni)
    return V[buoni], [d for d, b in zip(date, buoni) if b]


def domande(testi, cache_path=os.path.join(QUI, 'domande_cache.npz')):
    chiave = lambda s: hashlib.sha1(s.encode('utf-8')).hexdigest()
    cache = dict(np.load(cache_path)) if os.path.exists(cache_path) else {}
    mancano = sorted({s for s in testi if chiave(s) not in cache})
    if mancano:
        from embedder_convention import make_embeddings
        emb = make_embeddings(ab.EMBEDDER, device='cpu')
        for s in mancano:
            v = np.asarray(emb.embed_query(s), dtype='float32')
            cache[chiave(s)] = v / (np.linalg.norm(v) + 1e-9)
        np.savez(cache_path, **cache)
    return np.stack([cache[chiave(s)] for s in testi])


def main():
    V, date = memoria()
    print('ricordi non superati:', len(date), flush=True)
    risultato = {}
    righe = []
    for c in ab.corse():
        if c['cond'] == 'K':
            continue
        m = ab.misura_corsa(c)
        tutti, primo, punti = m['_tutti'], m['_primo'], set(m['_punti_k'])
        cicli = tutti[primo:]
        testi = [(ab.sue_parole(x['testo']) or x['testo'])[:2000] for x in cicli]
        Q = domande(testi)
        S = Q @ V.T
        for j, x in enumerate(cicli):
            top = np.argpartition(-S[j], K)[:K]
            eta = statistics.median((x['t'] - date[i]).total_seconds() / 86400 for i in top)
            k = primo + j
            dopo = next((d for d in (0, 1, 2) if k - d in punti), None)
            righe.append({'corsa': c['nome'], 'cond': c['cond'], 'tenuto': c['tenuto'], 't': str(x['t']),
                          'eta_mediana_giorni': round(eta, 2), 'dopo_punto': dopo})
    for parte, filtro in (('blocchi_tenuti', lambda r: r['tenuto']), ('tutte_le_corse', lambda r: True)):
        risultato[parte] = {}
        for cond in 'BRX':
            rr = [r for r in righe if r['cond'] == cond and filtro(r)]
            ee = [r['eta_mediana_giorni'] for r in rr]
            al = {d: [r['eta_mediana_giorni'] for r in rr if r['dopo_punto'] == d] for d in (0, 1, 2)}
            risultato[parte][cond] = {
                'cicli': len(ee), 'mediana': round(statistics.median(ee), 1) if ee else None,
                'media': round(statistics.mean(ee), 1) if ee else None,
                'quota_oltre_30_giorni': round(sum(e > 30 for e in ee) / len(ee), 3) if ee else None,
                **{f'al_punto+{d}': (round(statistics.median(v), 1) if v else None, len(v)) for d, v in al.items()}}
    try:
        from scipy.stats import mannwhitneyu
        for parte, filtro in (('blocchi_tenuti', lambda r: r['tenuto']), ('tutte_le_corse', lambda r: True)):
            for a, b in (('R', 'B'), ('X', 'B'), ('R', 'X')):
                for d in (None, 0):
                    xa = [r['eta_mediana_giorni'] for r in righe if r['cond'] == a and filtro(r)
                          and (d is None or r['dopo_punto'] == d)]
                    xb = [r['eta_mediana_giorni'] for r in righe if r['cond'] == b and filtro(r)
                          and (d is None or r['dopo_punto'] == d)]
                    if xa and xb:
                        p = mannwhitneyu(xa, xb, alternative='greater').pvalue
                        risultato[parte][f'{a}>{b}' + ('' if d is None else ' al punto')] = round(float(p), 4)
    except ImportError:
        pass
    json.dump({'risultato': risultato, 'cicli': righe}, open(os.path.join(QUI, 'esito_misura3.json'), 'w'),
              ensure_ascii=False, indent=1)
    print(json.dumps(risultato, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
