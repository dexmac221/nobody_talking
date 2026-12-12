"""Il controllo X del banco sulla curiosità (01/12/2026): brani che non sono suoi, pescati a caso da Wikipedia in italiano.
Fissati una volta in un file, così ogni clone pesca dallo stesso mazzo. Solo l'introduzione pubblica della voce.
Poche richieste, 20 voci l'una, con pause lunghe (le regole di Wikimedia): al primo 429 si ferma e tiene quello che ha."""
import json, sys, time, urllib.parse, urllib.request, urllib.error
OUT, N = 'brani_estranei.jsonl', 300
try:
    righe = [json.loads(l) for l in open(OUT, encoding='utf-8')]
except OSError:
    righe = []
visti = {r['title'] for r in righe}
q = {'action': 'query', 'format': 'json', 'generator': 'random', 'grnnamespace': 0, 'grnlimit': 20,
     'prop': 'extracts|info', 'exintro': 1, 'explaintext': 1, 'exlimit': 20, 'inprop': 'url'}
while len(righe) < N:
    url = 'https://it.wikipedia.org/w/api.php?' + urllib.parse.urlencode(q)
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'bench-client/1.0'}), timeout=20))
    except urllib.error.HTTPError as e:
        print('fermo:', e.code); break
    for p in (d.get('query') or {}).get('pages', {}).values():
        t = ' '.join(str(p.get('extract') or '').split())
        if len(t) >= 200 and p.get('title') not in visti and 'disambigua' not in t[:200].lower():
            visti.add(p['title']); righe.append({'title': p['title'], 'url': p.get('fullurl', ''), 'text': t[:1500]})
    print(len(righe), flush=True)
    time.sleep(10)
with open(OUT, 'w', encoding='utf-8') as h:
    for r in righe[:N]:
        h.write(json.dumps(r, ensure_ascii=False) + '\n')
print('scritti', min(len(righe), N))
