"""Quanto girano in tondo i cicli autonomi (01/12/2026), prima del ricordo involontario (sua idea del 15/08).

Sulle copie della memoria (30/11 21:06): ogni «Autonomous reflection» salvata è un ciclo. Per ciascuno, contro i
20 cicli precedenti:
  - somiglianza: il coseno più alto fra il suo vettore (quello già nell'indice FAISS) e quelli dei 20 precedenti;
    per confronto, il più alto contro 20 cicli presi a caso fra quelli di più di 30 giorni prima;
  - novità: la parte delle sue parole piene (5+ lettere) che non compare in nessuno dei 20 precedenti.
Per mese, e le parole che tornano di più nelle ultime due settimane rispetto al resto della memoria.
Solo lettura, niente modelli.

    PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="" python storage/banco_richiamo_20261130/cicli_in_tondo.py
"""
import os
import random
import re
import sys
from collections import Counter, defaultdict

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import banco_richiamo as br     # noqa: E402

FINESTRA = 20
PAROLA = re.compile(r"[a-zàèéìòù]{5,}")
VUOTE = set("""autonomous reflection quella quello questa questo sono anche ancora perché quando come dove dopo prima
mentre sempre ogni nella nelle negli della delle degli dalla dalle dagli alla alle agli sulla sulle sugli tutto tutta
tutti tutte niente nulla cosa cose altro altra altri altre essere stato stata stati state hanno avere aveva fatto fare
detto dire così molto poco ormai adesso oggi ieri domani qualcosa qualche nessuno nessuna invece però quindi allora
mentre senza verso sotto sopra dentro fuori ancora soltanto proprio sola solo stessa stesso stesse stessi forse""".split())


def parole(t):
    return {w for w in PAROLA.findall(t.lower()) if w not in VUOTE}


def main():
    os.environ.setdefault('FRIDA_EMBEDDING_DEVICE', 'cpu')
    sys.path.insert(0, br.ROOT)
    sys.path.insert(0, os.path.join(br.ROOT, 'scripts'))
    from memory_system import MemorySystem
    import banco_memoria as bm
    rnd = random.Random(1)
    for scope in ('mentor', 'creative_coach'):
        d = os.path.join(br.COPIE, scope)
        ms = MemorySystem(d, bm.EMBEDDER)
        vs = ms.vector_store
        dstore = vs.docstore._dict
        cicli = []
        for pos, doc_id in vs.index_to_docstore_id.items():
            doc = dstore.get(doc_id)
            if doc is None or not doc.page_content.startswith('Autonomous reflection'):
                continue
            ts = str(doc.metadata.get('timestamp', ''))[:19]
            if ts:
                cicli.append((ts, pos, doc.page_content))
        cicli.sort()
        vett = np.array([vs.index.reconstruct(int(p)) for _, p, _ in cicli], dtype='float32')
        vett /= np.linalg.norm(vett, axis=1, keepdims=True) + 1e-9
        insiemi = [parole(t) for _, _, t in cicli]
        mesi = defaultdict(lambda: defaultdict(list))
        for i in range(FINESTRA, len(cicli)):
            ts = cicli[i][0]
            vicini = vett[i - FINESTRA:i] @ vett[i]
            vecchi_idx = [j for j in range(i) if cicli[j][0] < _meno_giorni(ts, 30)]
            m = mesi['ultime 2 sett.' if ts >= '2026-11-16' else ts[:7]]
            m['sim'].append(float(vicini.max()))
            if len(vecchi_idx) >= FINESTRA:
                campione = rnd.sample(vecchi_idx, FINESTRA)
                m['sim_vecchi'].append(float((vett[campione] @ vett[i]).max()))
            prima = set().union(*insiemi[i - FINESTRA:i])
            if insiemi[i]:
                m['nov'].append(len(insiemi[i] - prima) / len(insiemi[i]))
        print(f'\n== {scope}: {len(cicli)} cicli dal {cicli[0][0][:10]} al {cicli[-1][0][:10]}')
        print('  periodo          cicli  somiglianza ai 20 prima  (a 20 vecchi a caso)  parole nuove')
        for k in sorted(mesi, key=lambda x: (x.startswith('ultime'), x)):
            m = mesi[k]
            sv = f"{np.mean(m['sim_vecchi']):.3f}" if m['sim_vecchi'] else '  -  '
            print(f"  {k:15} {len(m['sim']):5}        {np.mean(m['sim']):.3f}                 {sv}            "
                  f"{100 * np.mean(m['nov']):4.1f}%")
        # le parole che tornano: frequenza nei cicli delle ultime due settimane contro quella in tutti i cicli prima
        recenti = [s for (ts, _, _), s in zip(cicli, insiemi) if ts >= '2026-11-16']
        prima = [s for (ts, _, _), s in zip(cicli, insiemi) if ts < '2026-11-16']
        fr, fp = Counter(), Counter()
        for s in recenti:
            fr.update(s)
        for s in prima:
            fp.update(s)
        lift = sorted(((fr[w] / len(recenti)) / ((fp[w] + 1) / len(prima)), w) for w in fr if fr[w] >= 0.08 * len(recenti))
        print('  tornano nelle ultime 2 settimane (quota dei cicli, e quante volte più di prima):')
        print('   ', ', '.join(f"{w} {100 * fr[w] / len(recenti):.0f}% ×{l:.1f}" for l, w in reversed(lift[-14:])))
        sempre = sorted(((fr[w] / len(recenti)), w) for w in fr)[-12:]
        print('  le più frequenti in assoluto:', ', '.join(f"{w} {100 * q:.0f}%" for q, w in reversed(sempre)))


def _meno_giorni(ts, giorni):
    from datetime import datetime, timedelta
    return (datetime.fromisoformat(ts) - timedelta(days=giorni)).isoformat()


if __name__ == '__main__':
    main()
