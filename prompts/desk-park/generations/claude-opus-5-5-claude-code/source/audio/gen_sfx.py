# Generate the game's sound effects with the ElevenLabs sound-generation API. Needs ELEVENLABS_API_KEY.
# usage: python3 gen_sfx.py <list.json> <out-dir>     Prints one line per take and the credits used. Never prints the key.
import json, os, sys, time, urllib.request, urllib.error
lst, out = sys.argv[1], sys.argv[2]
key = os.environ['ELEVENLABS_API_KEY']
os.makedirs(out, exist_ok=True)
def call(method, url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={'xi-api-key': key, 'Content-Type': 'application/json', 'User-Agent': 'sfx-gen/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
def used():
    s, b = call('GET', 'https://api.elevenlabs.io/v1/user/subscription')
    return json.loads(b).get('character_count') if s == 200 else None
start = used()
print('credits used before', start, flush=True)
BUDGET = 3200
for item in json.load(open(lst)):
    for take in range(1, item['takes'] + 1):
        path = os.path.join(out, f"{item['name']}_{take}.mp3")
        if os.path.exists(path) and os.path.getsize(path) > 2000:
            print('have', path, flush=True); continue
        now = used()
        if start is not None and now is not None and now - start > BUDGET:
            print('STOP: budget reached', now - start, flush=True); sys.exit(2)
        body = {'text': item['text'], 'duration_seconds': item['secs'], 'prompt_influence': item['influence'], 'model_id': 'eleven_text_to_sound_v2'}
        if item.get('loop'): body['loop'] = True
        s, b = call('POST', 'https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128', body)
        if s != 200:
            print('FAIL', item['name'], take, s, b[:400].decode('utf-8', 'replace'), flush=True)
            if s in (401, 402, 403): sys.exit(1)
            continue
        open(path, 'wb').write(b)
        print('ok', path, len(b), 'bytes', flush=True)
        time.sleep(0.5)
end = used()
print('credits used after', end, 'spent', (end - start) if start is not None and end is not None else '?', flush=True)
