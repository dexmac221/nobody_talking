"""Banco curiosità (01/12/2026), LABORATORIO the lab machine: guida le corse a blocchi alternati.

Ogni blocco: ferma il clone, archivia la corsa precedente, rimette lo stato iniziale (pieno, o vuoto per il bruco),
avvia nella condizione, aspetta BLOCCO cicli nuovi (o il tempo massimo), ferma. Ordine ruotato per bilanciare l'ora
del giorno. Si ferma da solo all'ora limite (the lab machine la notte è spento; il 02/12 niente banchi) e riprende dai blocchi
non fatti (stato in fatti.json).

    nohup python3 guida.py > guida.log 2>&1 &
"""
import json, os, subprocess, time
from datetime import datetime
B = os.path.expanduser('~/bench')
LAB = os.path.expanduser('~/frida')
PY = os.path.expanduser('~/anaconda3/envs/frida/bin/python')
CHAT = os.path.join(LAB, 'chats/user_2/session_1796100000001/chat_history.txt')
BLOCCO, MAX_MIN, INTERVALLO = 20, 70, '60'
COND = {'B': ('piena', 'shadow'), 'R': ('piena', 'own'), 'X': ('piena', 'foreign'), 'K': ('vuota', 'shadow'),
        'A': ('piena', 'arc')}   # 05/12/2026: la variante ARCHI (un arco del grafo del sogno)
GIRI = [['B', 'R', 'X', 'K'], ['R', 'X', 'K', 'B'], ['X', 'K', 'B', 'R'], ['K', 'B', 'R', 'X'], ['B', 'R', 'X', 'K']]
PIANO = [f'{c}{g + 1}' for g, giro in enumerate(GIRI) for c in giro]
# 04/12/2026 (sua decisione: rilancio fino alle 22:40 partendo da R4, perché R aveva 3 blocchi su 5):
# BANCO_PRIMA=R4,... mette davanti quei blocchi; senza la variabile l'ordine resta il piano.
# 05/12/2026, la variante ARCHI: BANCO_PIANO sostituisce il piano (A1,A2,…), BANCO_FATTI il file di stato.
if os.environ.get('BANCO_PIANO'):
    PIANO = [n.strip() for n in os.environ['BANCO_PIANO'].split(',') if n.strip()]
PRIMA = [n for n in os.environ.get('BANCO_PRIMA', '').split(',') if n in PIANO]
PIANO = PRIMA + [n for n in PIANO if n not in PRIMA]
FATTI = os.path.join(B, os.environ.get('BANCO_FATTI', 'fatti.json'))
STOP_ORA = os.environ.get('BANCO_STOP', '22:40')
GIORNI_NO = {'2026-12-02'}


def log(*a):
    print(datetime.now().strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


def sh(cmd, env=None):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, env={**os.environ, **(env or {})})


def vivo():
    return sh("pgrep -f 'python3 servic[e].py'").stdout.strip() != ''


def ferma():
    sh(f'cd {LAB} && bash stop.sh')
    for _ in range(20):
        if not vivo():
            return True
        time.sleep(3)
    return not vivo()


def cicli():
    try:
        return sum(1 for l in open(CHAT, encoding='utf-8', errors='ignore') if l.startswith('assistant: '))
    except OSError:
        return 0


def tunnel_ok():
    return sh('curl -s -m 5 -o /dev/null -w "%{http_code}" http://127.0.0.1:11436/api/tags').stdout == '200' and \
           sh('curl -s -m 8 -o /dev/null -w "%{http_code}" http://127.0.0.1:18094/frida.jpg').stdout == '200'


def troppo_tardi():
    now = datetime.now()
    return now.strftime('%Y-%m-%d') in GIORNI_NO or now.strftime('%H:%M') >= STOP_ORA


fatti = json.load(open(FATTI)) if os.path.exists(FATTI) else {}
for nome in PIANO:
    if nome in fatti:
        continue
    if troppo_tardi():
        log('ora limite: mi fermo; fatti', len(fatti), 'di', len(PIANO)); break
    if not tunnel_ok():
        log('tunnel giù: mi fermo prima di', nome); break
    stato, modo = COND[nome[0]]
    ferma()
    r = sh(f'{PY} {B}/ripristina.py {stato}', env={'BANCO_INTERVALLO': INTERVALLO})
    log(nome, r.stdout.strip() or r.stderr.strip()[-300:])
    sh(f'cd {LAB} && [ -f logs/frida.log ] && mv logs/frida.log logs/frida.log.prima_{nome}')
    base = cicli()
    r = sh(f'cd {B} && bash start_banco.sh', env={'COND': modo, 'FRIDA_HOUSE_AGENT_INTERVAL_SECONDS': INTERVALLO})
    log(nome, 'avviato', modo, stato, (r.stdout.strip().splitlines() or [''])[-1])
    t0 = time.time()
    while cicli() - base < BLOCCO and time.time() - t0 < MAX_MIN * 60 and not troppo_tardi():
        if not vivo():
            log(nome, 'il clone si è fermato da solo'); break
        time.sleep(30)
    fatto = cicli() - base
    ferma()
    a = sh(f'{PY} {B}/ripristina.py archivia {nome}')
    log(nome, 'fatto:', fatto, 'cicli in', round((time.time() - t0) / 60), 'min;', a.stdout.strip())
    if fatto >= BLOCCO:
        fatti[nome] = {'cicli': fatto, 'fine': datetime.now().isoformat(timespec='seconds')}
        json.dump(fatti, open(FATTI, 'w'), indent=1)
    else:
        log(nome, 'incompleto: si rifà alla prossima ripresa')
        if troppo_tardi():
            break
ferma()
log('fine guida; blocchi fatti', len(fatti), 'di', len(PIANO))
