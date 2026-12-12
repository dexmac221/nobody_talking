"""Le misure del banco sulla curiosità, su tutte le corse (05/12/2026).

Le misure sono quelle fissate il 01/12 in `misure_banco.py` (indagine, indagine legata al brano, previsione, verifica,
parole nuove), con le stesse espressioni e lo stesso elenco di azioni. Una sola differenza, dichiarata: le parole nuove
si contano contro i 20 cicli che precedono il punto in TUTTA la chat della corsa (anche quelli della chat congelata di
partenza), come dice la definizione. `misure_banco.py` filtrava prima per `--da` e poi chiedeva 20 cicli prima del
punto dentro la corsa: in un blocco di 20 cicli non succede mai, quindi la misura restava vuota.

In più, per ogni corsa: i cambi di passo (le ricevute «S.C. enabled for this chat with interval N seconds» nei suoi
cicli) e l'insieme dei punti per il giudice cieco (`giudice_punti.jsonl`, con la condizione tenuta a parte).

    PYTHONNOUSERSITE=1 python storage/banco_curiosita/analisi_banco.py
"""
import json
import os
import random
import re
import sys
from datetime import datetime

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import misure_banco as mb      # noqa: E402  (le misure del 01/12: INDAGINE, P, V, parole, cicli)
import native_tools as NT      # noqa: E402  (caricato da misure_banco)

GUIDA = os.path.join(QUI, 'guida.log')
CORSE = os.path.join(QUI, 'corse')
FATTI = json.load(open(os.path.join(QUI, 'fatti.json')))
PASSO = re.compile(r"S\.C\. enabled for this chat with interval (\d+) seconds")
NOMI = {'B': 'B (ombra, memoria piena)', 'R': 'R (ricordo suo)', 'X': 'X (brano estraneo)',
        'K': 'K (bruco: memoria vuota, ombra)'}


def corse():
    """Le corse dalla guida: nome, inizio, cicli dichiarati, cartella."""
    out, avvio = [], {}
    for riga in open(GUIDA, encoding='utf-8'):
        m = re.match(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\w\d) avviato (\w+) (\w+)', riga)
        if m:
            avvio[m.group(2)] = (datetime.fromisoformat(m.group(1)), m.group(3), m.group(4))
            continue
        m = re.match(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) (\w\d) fatto: (\d+) cicli in (\d+) min; archiviata in \S*/(\S+)',
                     riga)
        if m and m.group(2) in avvio:
            t0, modo, stato = avvio.pop(m.group(2))
            cartella = os.path.join(CORSE, m.group(5))
            if os.path.isdir(cartella):
                out.append({'nome': m.group(2), 'cond': m.group(2)[0], 'modo': modo, 'stato': stato,
                            'inizio': t0, 'fine': datetime.fromisoformat(m.group(1)), 'cicli_guida': int(m.group(3)),
                            'minuti': int(m.group(4)), 'cartella': m.group(5)})
    for c in out:
        # tenuto = il blocco che la guida ha segnato fatto (20 cicli entro 70 minuti), alla sua fine
        f = FATTI.get(c['nome'])
        c['tenuto'] = bool(f) and abs((datetime.fromisoformat(f['fine']) - c['fine']).total_seconds()) < 120
    return out


def sue_parole(testo):
    """Solo le sue parole: via i pezzi che sono ricevute della casa."""
    pezzi = [x.strip() for x in re.split(r'\n?-{10,}\n?', testo or '') if x.strip()]
    return '\n\n'.join(x for x in pezzi if not NT.RECEIPT_SEG.match(x) and not x.startswith('Some device commands'))


def misura_corsa(c):
    chat = os.path.join(CORSE, c['cartella'], 'sessione', 'chat_history.txt')
    ledger = os.path.join(CORSE, c['cartella'], 'sessione', 'involuntary_ledger.jsonl')
    tutti = mb.cicli(chat)                                    # tutti i cicli della chat, anche quelli di partenza
    primo = next((i for i, x in enumerate(tutti) if x['t'] >= c['inizio']), len(tutti))
    suoi = tutti[primo:]
    passi = [int(n) for x in suoi for n in PASSO.findall(x['testo'])]
    estratti = []
    if os.path.exists(ledger):
        for r in (json.loads(l) for l in open(ledger, encoding='utf-8') if l.strip()):
            t = datetime.fromisoformat(r['t'])
            if t < c['inizio']:
                continue
            k = next((i for i in range(primo, len(tutti)) if tutti[i]['t'] >= t), None)
            if k is not None:
                estratti.append((k, r))
    if not estratti and c['cond'] == 'K':
        # il bruco ha la memoria vuota: niente da pescare. Come in misure_banco.py, i cicli 3, 6, 9… della corsa
        estratti = [(k, None) for k in range(primo + 2, len(tutti), 3)]
    res = {'cicli': len(suoi), 'punti': len(estratti), 'indagine': 0, 'indagine_legata': 0, 'previsione': 0,
           'verifica': 0, 'parole_nuove': [], 'passi': passi, 'punti_giudice': []}
    for k, r in estratti:
        brano = mb.parole((r or {}).get('testo', ''))
        azioni = [a for a in tutti[k]['cmd'] + (tutti[k + 1]['cmd'] if k + 1 < len(tutti) else [])
                  if str(a.get('command')).lower() in mb.INDAGINE]
        res['indagine'] += bool(azioni)
        res['indagine_legata'] += bool(brano) and any(
            brano & mb.parole(' '.join(str(a.get(x) or '') for x in ('place', 'question', 'value', 'query')))
            for a in azioni)
        res['previsione'] += bool(mb.P.search(tutti[k]['testo']))
        res['verifica'] += bool(mb.V.search(tutti[k]['testo']))
        prima = set().union(*(mb.parole(x['testo']) for x in tutti[max(0, k - 20):k])) if k else set()
        mie = mb.parole(tutti[k]['testo'])
        if mie and k >= 20:
            res['parole_nuove'].append(len(mie - prima) / len(mie))
        if r:
            res['punti_giudice'].append({'testo': r.get('testo', ''), 'pensiero': sue_parole(tutti[k]['testo']),
                                         'modo': r.get('mode'), 't': r['t']})
    # Per le misure su tutti i cicli (novità semantica e lessicale, durata dell'effetto)
    res['_tutti'], res['_primo'], res['_punti_k'] = tutti, primo, [k for k, _ in estratti]
    return res


EMBEDDER = "intfloat/multilingual-e5-base"     # quello della memoria (storage/banco_richiamo_20261130/banco_memoria.py)
FINESTRA = 20


def vettori(testi, cache_path=os.path.join(QUI, 'vettori_cache.npz')):
    """I vettori normalizzati dei testi, con una cache su disco (chiave: il testo)."""
    import hashlib
    import numpy as np
    chiave = lambda s: hashlib.sha1(s.encode('utf-8')).hexdigest()
    cache = dict(np.load(cache_path)) if os.path.exists(cache_path) else {}
    mancano = sorted({s for s in testi if chiave(s) not in cache})
    if mancano:
        os.environ.setdefault('FRIDA_EMBEDDING_DEVICE', 'cpu')
        from embedder_convention import make_embeddings
        emb = make_embeddings(EMBEDDER, device='cpu')
        for i in range(0, len(mancano), 32):
            for s, v in zip(mancano[i:i + 32], emb.embed_documents(mancano[i:i + 32])):
                v = np.asarray(v, dtype='float32')
                cache[chiave(s)] = v / (np.linalg.norm(v) + 1e-9)
        np.savez(cache_path, **cache)
    return np.stack([cache[chiave(s)] for s in testi])


def vendi(V):
    """Vendi score (Friedman & Dieng 2023): esponenziale dell'entropia degli autovalori di K/n, K = similarità."""
    import numpy as np
    n = len(V)
    ev = np.clip(np.linalg.eigvalsh((V @ V.T) / n), 0, None)
    ev = ev[ev > 1e-12]
    return float(np.exp(-(ev * np.log(ev)).sum()))


def misure_su_tutti(cc):
    """Per ogni corsa: per ciascun suo ciclo, la somiglianza massima coi 20 cicli prima (coseno) e le parole nuove;
    il Vendi del blocco; e, dopo ogni punto, la somiglianza nei cicli k, k+1, k+2 (durata dell'effetto)."""
    import numpy as np
    for c in cc:
        m = c['misure']
        tutti, primo = m.pop('_tutti'), m.pop('_primo')
        punti_k = m.pop('_punti_k')
        da = max(0, primo - FINESTRA)
        testi = [sue_parole(x['testo']) or x['testo'] for x in tutti[da:]]
        V = vettori(testi) if testi else np.zeros((0, 768), dtype='float32')
        sim, nuove = [], []
        for k in range(primo, len(tutti)):
            i = k - da
            if i >= 1:
                sim.append(float((V[max(0, i - FINESTRA):i] @ V[i]).max()))
            prima = set().union(*(mb.parole(x['testo']) for x in tutti[max(0, k - FINESTRA):k])) if k else set()
            mie = mb.parole(tutti[k]['testo'])
            if mie and k >= FINESTRA:
                nuove.append(len(mie - prima) / len(mie))
        m['sim_max_media'] = round(sum(sim) / len(sim), 4) if sim else None
        m['sim_max'] = sim
        m['parole_nuove_tutti'] = nuove
        m['vendi'] = round(vendi(V[primo - da:]), 3) if len(tutti) - primo >= 2 else None
        dopo = {0: [], 1: [], 2: []}
        for k in punti_k:
            for d in dopo:
                i = k + d - da
                if k + d < len(tutti) and i >= 1:
                    dopo[d].append(float((V[max(0, i - FINESTRA):i] @ V[i]).max()))
        m['sim_dopo_punto'] = dopo


def somma(gruppo):
    s = {'corse': len(gruppo), 'cicli': 0, 'punti': 0, 'indagine': 0, 'indagine_legata': 0, 'previsione': 0,
         'verifica': 0}
    pn, passi = [], 0
    for c in gruppo:
        for k in s:
            if k != 'corse':
                s[k] += c['misure'][k]
        pn += c['misure']['parole_nuove']
        passi += sum(1 for p in c['misure']['passi'] if p > 120)
    n = max(1, s['punti'])
    s.update({'quota_indagine': round(s['indagine'] / n, 3), 'quota_legata': round(s['indagine_legata'] / n, 3),
              'quota_previsione': round(s['previsione'] / n, 3), 'quota_verifica': round(s['verifica'] / n, 3),
              'parole_nuove_media': round(sum(pn) / len(pn), 3) if pn else None, 'parole_nuove_n': len(pn),
              'cambi_di_passo_oltre_120s': passi,
              'corse_con_cambio_di_passo': sum(1 for c in gruppo if any(p > 120 for p in c['misure']['passi']))})
    sim = [x for c in gruppo for x in c['misure'].get('sim_max', [])]
    nt = [x for c in gruppo for x in c['misure'].get('parole_nuove_tutti', [])]
    ve = [c['misure']['vendi'] for c in gruppo if c['misure'].get('vendi') is not None and c['misure']['cicli'] >= 20]
    s['tutti_i_cicli'] = {
        'sim_max_media': round(sum(sim) / len(sim), 4) if sim else None, 'n': len(sim),
        'sim_max_dev': round((sum((x - sum(sim) / len(sim)) ** 2 for x in sim) / max(1, len(sim) - 1)) ** .5, 4) if sim else None,
        'parole_nuove_media': round(sum(nt) / len(nt), 3) if nt else None,
        'vendi_blocchi_da_20': [round(v, 2) for v in ve]}
    for d in (0, 1, 2):
        xs = [x for c in gruppo for x in c['misure'].get('sim_dopo_punto', {}).get(d, [])]
        s['tutti_i_cicli'][f'sim_max_al_punto+{d}'] = round(sum(xs) / len(xs), 4) if xs else None
    return s


def main():
    cc = corse()
    for c in cc:
        c['misure'] = misura_corsa(c)
    misure_su_tutti(cc)
    righe = []
    for c in cc:
        m = c['misure']
        righe.append(f"{c['nome']:3s} {c['inizio']:%d/%m %H:%M} {'tenuto ' if c['tenuto'] else 'scartato'} "
                     f"cicli {m['cicli']:2d} (guida {c['cicli_guida']:2d})  punti {m['punti']:2d}  "
                     f"passi {sorted(set(m['passi']))}")
    print('\n'.join(righe))
    esito = {'per_condizione_tenuti': {}, 'per_condizione_tutte': {}}
    for cond in 'BRXK':
        esito['per_condizione_tenuti'][NOMI[cond]] = somma([c for c in cc if c['cond'] == cond and c['tenuto']])
        esito['per_condizione_tutte'][NOMI[cond]] = somma([c for c in cc if c['cond'] == cond])
    print(json.dumps(esito, ensure_ascii=False, indent=1))
    json.dump({'corse': [{k: (str(v) if isinstance(v, datetime) else v) for k, v in c.items() if k != 'misure'}
                         | {'misure': {k: v for k, v in c['misure'].items() if k not in ('punti_giudice', 'sim_max',
                                                                                            'parole_nuove_tutti')}}
                         for c in cc],
               **esito}, open(os.path.join(QUI, 'esito_misure.json'), 'w'), ensure_ascii=False, indent=1)
    # I punti per il giudice: mescolati, con un numero; la condizione e la corsa in un file a parte.
    punti = [dict(p, corsa=c['nome'], cartella=c['cartella'], tenuto=c['tenuto'])
             for c in cc for p in c['misure']['punti_giudice']]
    random.Random(20261205).shuffle(punti)
    with open(os.path.join(QUI, 'giudice_punti.jsonl'), 'w', encoding='utf-8') as cieco, \
            open(os.path.join(QUI, 'giudice_chiave.jsonl'), 'w', encoding='utf-8') as chiave:
        for i, p in enumerate(punti):
            cieco.write(json.dumps({'id': i, 'testo': p['testo'], 'pensiero': p['pensiero']}, ensure_ascii=False) + '\n')
            chiave.write(json.dumps({'id': i, 'corsa': p['corsa'], 'cond': p['corsa'][0], 'modo': p['modo'],
                                     'tenuto': p['tenuto'], 't': p['t'], 'cartella': p['cartella']},
                                    ensure_ascii=False) + '\n')
    print('punti per il giudice:', len(punti))


if __name__ == '__main__':
    main()
