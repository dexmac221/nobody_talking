"""Misura 3 (la portata nel tempo) per la variante ARCHI (07/12/2026): lo stesso calcolo di `misura3_portata.py`
(i 5 ricordi più vicini nella memoria di partenza, la mediana della loro età), sui gruppi di `analisi_archi.py`.
Esito atteso, scritto il 05/12 prima del lancio: nessuna differenza fra A e R. Test a due code.

    PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="" python storage/banco_curiosita/misura3_archi.py
"""
import json
import os
import statistics
import sys

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import analisi_archi as aa     # noqa: E402  (mette la guida e i fatti degli archi in analisi_banco)
import analisi_banco as ab     # noqa: E402
import misura3_portata as m3   # noqa: E402

GRUPPI = [g for g in aa.GRUPPI if g != 'K']


def main():
    V, date = m3.memoria()
    righe = []
    for c in ab.corse():
        g = aa.gruppo(c)
        if g == 'K':
            continue
        m = ab.misura_corsa(c)
        tutti, primo, punti = m['_tutti'], m['_primo'], set(m['_punti_k'])
        cicli = tutti[primo:]
        Q = m3.domande([(ab.sue_parole(x['testo']) or x['testo'])[:2000] for x in cicli])
        S = Q @ V.T
        for j, x in enumerate(cicli):
            top = np.argpartition(-S[j], m3.K)[:m3.K]
            eta = statistics.median((x['t'] - date[i]).total_seconds() / 86400 for i in top)
            k = primo + j
            righe.append({'corsa': c['nome'], 'gruppo': g, 'tenuto': c['tenuto'], 't': str(x['t']),
                          'eta_mediana_giorni': round(eta, 2),
                          'dopo_punto': next((d for d in (0, 1, 2) if k - d in punti), None)})
    risultato = {}
    for parte, filtro in (('blocchi_tenuti', lambda r: r['tenuto']), ('tutte_le_corse', lambda r: True)):
        risultato[parte] = {}
        for g in GRUPPI:
            ee = [r['eta_mediana_giorni'] for r in righe if r['gruppo'] == g and filtro(r)]
            al = {d: [r['eta_mediana_giorni'] for r in righe if r['gruppo'] == g and filtro(r) and r['dopo_punto'] == d]
                  for d in (0, 1, 2)}
            risultato[parte][g] = {
                'cicli': len(ee), 'mediana': round(statistics.median(ee), 1) if ee else None,
                **{f'al_punto+{d}': (round(statistics.median(v), 1) if v else None, len(v)) for d, v in al.items()}}
        from scipy.stats import mannwhitneyu
        for a, b in (('A', 'R6-7'), ('A', 'R1-5'), ('A', 'B'), ('R6-7', 'R1-5')):
            for d in (None, 0):
                xa = [r['eta_mediana_giorni'] for r in righe if r['gruppo'] == a and filtro(r)
                      and (d is None or r['dopo_punto'] == d)]
                xb = [r['eta_mediana_giorni'] for r in righe if r['gruppo'] == b and filtro(r)
                      and (d is None or r['dopo_punto'] == d)]
                if len(xa) > 1 and len(xb) > 1:
                    p = mannwhitneyu(xa, xb, alternative='two-sided').pvalue
                    risultato[parte][f'{a} vs {b}' + ('' if d is None else ' al punto')] = round(float(p), 4)
    json.dump({'risultato': risultato, 'cicli': righe}, open(os.path.join(QUI, 'esito_misura3_archi.json'), 'w'),
              ensure_ascii=False, indent=1)
    print(json.dumps(risultato, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
