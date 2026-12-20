# Make the game's songs with the ElevenLabs Music API from music_list.json. Needs ELEVENLABS_API_KEY.
# usage: python3 gen_music.py <list.json> <out-dir> <take> <song-name...>     One line per song and the credits used. Never prints the key.
import json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
lst, out, take, names = json.load(open(sys.argv[1], encoding='utf-8')), sys.argv[2], sys.argv[3], sys.argv[4:]
key = os.environ['ELEVENLABS_API_KEY']
os.makedirs(out, exist_ok=True)
def call(method, url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method, headers={'xi-api-key': key, 'Content-Type': 'application/json', 'User-Agent': 'music-gen/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=600) as r: return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
def used():
    s, b = call('GET', 'https://api.elevenlabs.io/v1/user/subscription'); return json.loads(b).get('character_count') if s == 200 else None
def make(name):
    song = next(s for s in lst['songs'] if s['name'] == name); path = f'{out}/{name}_{take}.mp3'
    if os.path.exists(path): return f'have {path}'
    chunks = [dict(text=f'[{sec}]\n{{{cue}}}' + ('\n' + words if words else ''), duration_ms=ms, positive_styles=song['styles'] + lst['base'],
                   negative_styles=lst['avoid'] + ([] if words else ['vocals', 'singing']), context_adherence='high') for sec, ms, cue, words in song['parts']]
    s, b = call('POST', 'https://api.elevenlabs.io/v1/music?output_format=mp3_44100_192', dict(model_id='music_v2_5', composition_plan=dict(chunks=chunks)))
    if s != 200: return f'FAIL {name} {s} {b[:600].decode("utf-8", "replace")}'
    open(path, 'wb').write(b); return f'ok {path} {len(b)} bytes'
start = used(); print('credits used before', start, flush=True)
if 121017 - start < 45000 - 0 and '--low' not in sys.argv: print('STOP: under 45,000 credits left'); sys.exit(2)
with ThreadPoolExecutor(2) as ex:  # this plan allows two requests at a time
    for line in ex.map(make, names): print(line, flush=True)
end = used(); print('credits used after', end, 'spent', end - start, flush=True)
