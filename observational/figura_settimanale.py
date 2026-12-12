"""La figura settimanale del paper dei cicli (12/12/2026): le due misure di cicli_in_tondo.py per settimana.

Stesse copie della memoria (30/11), stesse misure: per ogni ciclo il coseno più alto contro i 20 cicli precedenti
e la parte delle sue parole piene che non compare in quei 20. Qui la media per settimana (lunedì–domenica), per le
due agenti, con le date dei cambi del sistema segnate. Settimane con meno di 10 cicli: non disegnate.
Solo lettura, niente modelli. Scrive documents/paper_cicli/fig_weekly.pdf e i numeri in fig_weekly.json.

    PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="" python storage/banco_richiamo_20261130/figura_settimanale.py
"""
import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import banco_richiamo as br          # noqa: E402
from cicli_in_tondo import FINESTRA, parole   # noqa: E402

USCITA = os.path.join(br.ROOT, 'documents', 'paper_cicli')
MIN_CICLI = 10
# i cambi del sistema (Insociety, tabella dei modelli; ricerca ibrida dal 20/09)
CAMBI = [(date(2026, 9, 1), 'a'), (date(2026, 9, 12), 'b'), (date(2026, 9, 20), 'c'),
         (date(2026, 10, 19), 'd'), (date(2026, 11, 22), 'e')]
# tavolozza di riferimento (dataviz): blu e arancio, validata; linea piena e tratteggiata per il bianco e nero
STILE = {'mentor': ('Agent 1', '#257de0', '-'), 'creative_coach': ('Agent 2', '#f47230', '--')}


def settimane(scope):
    sys.path.insert(0, os.path.join(br.ROOT, 'scripts'))
    from memory_system import MemorySystem
    import banco_memoria as bm
    vs = MemorySystem(os.path.join(br.COPIE, scope), bm.EMBEDDER).vector_store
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
    sett = defaultdict(lambda: {'sim': [], 'nov': []})
    for i in range(FINESTRA, len(cicli)):
        giorno = datetime.fromisoformat(cicli[i][0]).date()
        lun = giorno - timedelta(days=giorno.weekday())
        sett[lun]['sim'].append(float((vett[i - FINESTRA:i] @ vett[i]).max()))
        prima = set().union(*insiemi[i - FINESTRA:i])
        if insiemi[i]:
            sett[lun]['nov'].append(len(insiemi[i] - prima) / len(insiemi[i]))
    righe = [(lun, len(v['sim']), float(np.mean(v['sim'])), float(np.mean(v['nov'])))
             for lun, v in sorted(sett.items()) if len(v['sim']) >= MIN_CICLI]
    print(f'{scope}: {len(cicli)} cicli dal {cicli[0][0][:10]} al {cicli[-1][0][:10]}, {len(righe)} settimane disegnate')
    return righe


def main():
    os.environ.setdefault('FRIDA_EMBEDDING_DEVICE', 'cpu')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    dati = {scope: settimane(scope) for scope in STILE}
    plt.rcParams.update({'font.family': 'serif', 'font.size': 8.5, 'axes.edgecolor': '#666666',
                         'axes.labelcolor': '#191919', 'xtick.color': '#666666', 'ytick.color': '#666666'})
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.3, 3.9), sharex=True, gridspec_kw={'hspace': 0.12})
    for scope, righe in dati.items():
        nome, colore, tratto = STILE[scope]
        x = [r[0] for r in righe]
        a1.plot(x, [r[2] for r in righe], tratto, color=colore, lw=1.4, marker='o', ms=2.6, label=nome)
        a2.plot(x, [100 * r[3] for r in righe], tratto, color=colore, lw=1.4, marker='o', ms=2.6, label=nome)
        # etichetta diretta all'ultimo punto, nel colore del testo
        a1.annotate(nome, (x[-1], righe[-1][2]), xytext=(4, 0), textcoords='offset points', va='center',
                    fontsize=7.5, color='#191919')
    for ax in (a1, a2):
        ax.grid(axis='y', color='#e6e6e6', lw=0.6)
        ax.set_axisbelow(True)
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)
        for giorno, _ in CAMBI:
            ax.axvline(giorno, color='#9c9c9c', lw=0.7, ls=':', zorder=0)
    alto = a1.get_ylim()[1]
    for giorno, lettera in CAMBI:
        a1.text(giorno, alto, lettera, ha='center', va='bottom', fontsize=7.5, color='#666666')
    a1.set_ylabel('similarity to the\n20 previous cycles')
    a2.set_ylabel('new words (%)')
    a1.legend(frameon=False, loc='lower left', fontsize=7.5)
    a2.xaxis.set_major_locator(mdates.MonthLocator())
    a2.xaxis.set_major_formatter(mdates.DateFormatter('%b'))
    a2.set_xlim(date(2026, 6, 1), date(2026, 12, 7))
    fig.savefig(os.path.join(USCITA, 'fig_weekly.pdf'), bbox_inches='tight')
    fig.savefig(os.path.join(USCITA, 'fig_weekly.png'), bbox_inches='tight', dpi=160)
    with open(os.path.join(USCITA, 'fig_weekly.json'), 'w', encoding='utf-8') as f:
        json.dump({STILE[s][0]: [[r[0].isoformat(), r[1], round(r[2], 4), round(r[3], 4)] for r in righe]
                   for s, righe in dati.items()}, f, indent=1)
    print('scritto', os.path.join(USCITA, 'fig_weekly.pdf'))


if __name__ == '__main__':
    main()
