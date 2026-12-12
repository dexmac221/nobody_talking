"""Banco curiosità (01/12/2026), sul LABORATORIO the lab machine: rimette il clone di Agent 2 allo stato iniziale.

    python3 ripristina.py piena     memoria, chat, note delle telecamere e diario del 30/11 22:08
    python3 ripristina.py vuota     il bruco: stessa scheda, niente memoria, niente chat, niente note, niente diario
    python3 ripristina.py archivia <nome>   copia la corsa appena fatta in corse/<nome>_<ora>/ (prima di ripristinare)

Lab Frida va FERMATO prima. Tocca solo: memory/personalities/creative_coach, chats/user_2/session_<CHAT>,
le righe di diario di quel CHAT nel DB del laboratorio.
"""
import json, os, re, shutil, sys, time
LAB = os.path.expanduser('~/frida')
BANCO = os.path.expanduser('~/bench')
INI = os.path.join(BANCO, 'iniziale')
CHAT = '1796100000001'
USER = 2
MEM = os.path.join(LAB, 'memory', 'personalities', 'creative_coach')
SES = os.path.join(LAB, 'chats', f'user_{USER}', f'session_{CHAT}')
INTERVALLO = int(os.environ.get('BANCO_INTERVALLO', '150'))


def db():
    import psycopg2
    url = re.search(r"^export DATABASE_URL=['\"]?([^'\"\n]+)", open(os.path.join(LAB, 'start.sh')).read(), re.M).group(1)
    return psycopg2.connect(url)


def diario(righe):
    con = db(); cur = con.cursor()
    cur.execute("delete from diary_entries where user_id=%s and chat_id=%s", (USER, CHAT))
    for r in righe:
        cur.execute("""insert into diary_entries (user_id, chat_id, personality_slug, author_type, entry_type, source_type,
                       source_event_id, title, content_text, entry_json, tags_json, importance, pinned, created_at, updated_at)
                       values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (USER, CHAT, r['personality_slug'], r['author_type'], r['entry_type'], r['source_type'],
                     r['source_event_id'], r['title'], r['content_text'],
                     json.dumps(r['entry_json']) if r['entry_json'] is not None else None,
                     json.dumps(r['tags_json']) if r['tags_json'] is not None else None,
                     r['importance'], r['pinned'], r['created_at'], r['updated_at']))
    con.commit()
    return len(righe)


def ripristina(stato):
    if os.path.exists(MEM):
        shutil.rmtree(MEM)
    if stato == 'piena':
        shutil.copytree(os.path.join(INI, 'memoria', 'creative_coach'), MEM)
    else:
        os.makedirs(MEM)
    if os.path.exists(SES):
        shutil.rmtree(SES)
    os.makedirs(SES)
    if stato == 'piena':
        for f in os.listdir(os.path.join(INI, 'sessione')):
            shutil.copy2(os.path.join(INI, 'sessione', f), SES)
    else:
        open(os.path.join(SES, 'chat_history.txt'), 'w').close()
    json.dump({'personality': 'creative_coach', 'language': 'it', 'house_agent': True,
               'house_agent_interval_seconds': INTERVALLO}, open(os.path.join(SES, 'chat_config.json'), 'w'))
    json.dump({'alarms': [], 'agents': [], 'pending_events': []}, open(os.path.join(SES, 'house_agent_state.json'), 'w'))
    n = diario(json.load(open(os.path.join(INI, 'diario.json'))) if stato == 'piena' else [])
    print(f'ripristinato: {stato}; memoria {sum(len(fs) for _, _, fs in os.walk(MEM))} file; diario {n} voci; '
          f'sessione {sorted(os.listdir(SES))}; intervallo {INTERVALLO} s')


def archivia(nome):
    dest = os.path.join(BANCO, 'corse', f"{nome}_{time.strftime('%Y%m%d_%H%M%S')}")
    os.makedirs(dest)
    shutil.copytree(SES, os.path.join(dest, 'sessione'))
    for f in ('frida.log',):
        p = os.path.join(LAB, 'logs', f)
        if os.path.exists(p):
            shutil.copy2(p, dest)
    con = db(); cur = con.cursor()
    cur.execute("select created_at, title, content_text from diary_entries where user_id=%s and chat_id=%s "
                "and created_at >= '2026-12-01' order by created_at", (USER, CHAT))
    json.dump([list(map(str, r)) for r in cur.fetchall()], open(os.path.join(dest, 'diario_nuovo.json'), 'w'), ensure_ascii=False)
    print('archiviata in', dest)


if __name__ == '__main__':
    if sys.argv[1] == 'archivia':
        archivia(sys.argv[2])
    else:
        ripristina(sys.argv[1])
