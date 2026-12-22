"""Four full-length takes for the 20 s film with ElevenLabs Music. Reads the key from ELEVENLABS_API_KEY. 96 BPM, 2.5 s a bar, cuts on every bar line.
Usage: python3 tools/music.py <out_dir> [S1 S2 G1 G2]"""
import json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ['ELEVENLABS_API_KEY']; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
PARTS = [   # section, cue, what it adds, avoid, ms
    ('Opening', 'the lead instrument states the melody on the very first beat', ['immediate start on beat one', 'main melody stated clearly', 'wide and majestic'], ['silence', 'slow intro', 'ambient intro'], 5000),
    ('Village', 'the melody turns gentle and playful', ['melody continues', 'intimate and warm', 'light plucked accompaniment'], ['breakdown', 'silence'], 5000),
    ('Rising', 'the melody climbs, drums grow', ['rising melody', 'growing drums', 'building emotion'], ['silence'], 5000),
    ('Finale', 'the melody at its fullest, then one last ringing note', ['widest and most beautiful moment', 'full ensemble', 'melody resolves on a final long ringing note at the end'], ['new theme', 'quiet start'], 7500)]
TAKES = {
    'S1': ['traditional Japanese', 'solo shamisen lead, expressive tsugaru style plucking', 'koto arpeggios', 'shakuhachi bamboo flute answering', 'deep soft taiko', 'in-sen scale', 'golden hour, spring', 'nostalgic and proud'],
    'S2': ['cinematic Japanese', 'shamisen lead melody', 'koto and warm low strings', 'taiko pulse', 'miyako-bushi scale', 'graceful, flowing, wonder', 'memorable singing melody'],
    'G1': ['Japanese style acoustic guitar', 'fingerpicked nylon string guitar lead', 'yo pentatonic scale', 'light koto', 'soft shakuhachi', 'gentle hand percussion', 'warm, tender, spring evening', 'memorable melody'],
    'G2': ['Japanese acoustic guitar duet', 'bright steel string fingerstyle guitar with percussive taps', 'pentatonic melody', 'koto harmony', 'taiko joining', 'uplifting, sweeping, wonder', 'memorable melody']}
def make(name):
    base = ['instrumental', '96 BPM', '4/4', 'steady tempo', 'real acoustic instruments', 'studio quality recording'] + TAKES[name]
    chunks = [dict(text=f'[{s}]\n{{{c}}}', duration_ms=ms, positive_styles=add[:2] + base + add[2:], negative_styles=['vocals', 'lyrics', 'spoken word', 'fade in', 'synth', 'electronic drums', 'tempo changes', 'lo-fi quality'] + no, context_adherence='high') for s, c, add, no, ms in PARTS]
    body = dict(model_id='music_v2_5', composition_plan=dict(chunks=chunks)); json.dump(body, open(f'{OUT}/{name}.plan.json', 'w'), indent=1)
    rq = urllib.request.Request('https://api.elevenlabs.io/v1/music?output_format=mp3_48000_192', json.dumps(body).encode(), {'xi-api-key': KEY, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(rq, timeout=100) as r: audio = r.read()
    except urllib.error.HTTPError as e: return f'{name}: HTTP {e.code} {e.read()[:500].decode(errors="replace")}'
    open(f'{OUT}/{name}.mp3', 'wb').write(audio); return f'{name}: {len(audio) / 1e6:.2f} MB'
def left():
    d = json.load(urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': KEY}), timeout=20)); return d['character_limit'] - d['character_count']
b = left()
with ThreadPoolExecutor(2) as ex:
    for line in ex.map(make, sys.argv[2:] or list(TAKES)): print(line, flush=True)
print('credits left', left(), 'used', b - left())
