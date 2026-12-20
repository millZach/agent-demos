# Make the racer's sound effects with the ElevenLabs sound-generation API. Needs ELEVENLABS_API_KEY.
# usage: python3 gen_sfx.py <list.json> <out-dir>     One line per take. Never prints the key.
# CAP is for the whole game, not for one run: out-dir/spent.json adds up every take ever made here. Costs come from the reply, or from the list price if it does not say.
import json, os, sys, time, urllib.request, urllib.error
lst, out = sys.argv[1], sys.argv[2]
CAP, GUESS = 1000, 12  # credits in all; credits a second when a reply does not name its price
key = os.environ['ELEVENLABS_API_KEY']
os.makedirs(out, exist_ok=True)
book = os.path.join(out, 'spent.json'); spent = json.load(open(book)) if os.path.exists(book) else {}
def call(method, url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={'xi-api-key': key, 'Content-Type': 'application/json', 'User-Agent': 'sfx-gen/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r: return r.status, r.read(), {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e: return e.code, e.read(), {}
def used():
    s, b, _ = call('GET', 'https://api.elevenlabs.io/v1/user/subscription')
    return json.loads(b).get('character_count') if s == 200 else None
start = used(); print('account: credits used before', start, '| this game so far', sum(spent.values()), flush=True)
for item in json.load(open(lst)):
    for take in item.get('only') or range(1, item['takes'] + 1):
        name = f"{item['name']}_{take}"; path = os.path.join(out, name + '.mp3')
        if os.path.exists(path) and os.path.getsize(path) > 2000: continue
        if sum(spent.values()) + item['secs'] * GUESS > CAP: print('STOP: this take could pass', CAP, 'credits. Spent', sum(spent.values()), flush=True); sys.exit(2)
        body = {'text': item['text'], 'duration_seconds': item['secs'], 'prompt_influence': item['influence'], 'model_id': 'eleven_text_to_sound_v2'}
        if item.get('loop'): body['loop'] = True
        s, b, h = call('POST', 'https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128', body)
        if s != 200:
            print('FAIL', name, s, b[:400].decode('utf-8', 'replace'), flush=True)
            if s in (401, 402, 403): sys.exit(1)
            continue
        open(path, 'wb').write(b)
        told = h.get('character-cost'); cost = float(told) if told else item['secs'] * GUESS
        spent[name] = spent.get(name, 0) + cost; json.dump(spent, open(book, 'w'), indent=1)
        print('ok', name, len(b), 'bytes', cost, 'credits' if told else 'credits (guess)', flush=True); time.sleep(0.3)
end = used(); print('account: credits used after', end, '| this run by the account', (end - start) if None not in (start, end) else '?', '| this game so far', sum(spent.values()), flush=True)
