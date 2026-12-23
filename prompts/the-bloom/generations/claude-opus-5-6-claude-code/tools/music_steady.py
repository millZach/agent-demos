"""Steady 40 s patterns that the turntable can wind down, stop and play backwards. ELEVENLABS_API_KEY=... python tools/music_steady.py <out_dir>"""
import json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ['ELEVENLABS_API_KEY']; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
TAKES = {'D': ['minimalist chamber music', 'interlocking marimba and vibraphone patterns', 'warm felt piano melody', 'bowed cello', 'deep soft bass', 'mesmerising, tender, beautiful'],
    'E': ['cinematic rolling harp arpeggios', 'celesta and pizzicato strings', 'lush warm string melody', 'deep soft bass', 'wonder, elegant, luxurious']}
def make(name):
    base = ['instrumental', '120 BPM', '4/4', 'steady tempo', 'continuous hypnotic groove from the first beat', 'four chord progression repeating every four bars', 'real acoustic instruments', 'studio quality recording'] + TAKES[name]
    ch = [dict(text=f'[{s}]\n{{{c}}}', duration_ms=20000, positive_styles=base, negative_styles=['vocals', 'lyrics', 'silence', 'breakdown', 'fade in', 'fade out', 'ending', 'harsh synth', 'tempo changes'], context_adherence='high') for s, c in (('Groove', 'full pattern and melody from beat one, constant energy'), ('Groove', 'the same pattern and melody continue at the same energy'))]
    rq = urllib.request.Request('https://api.elevenlabs.io/v1/music?output_format=mp3_48000_192', json.dumps(dict(model_id='music_v2_5', composition_plan=dict(chunks=ch))).encode(), {'xi-api-key': KEY, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(rq, timeout=80) as r: d = r.read()
    except urllib.error.HTTPError as e: return f'{name} HTTP {e.code} {e.read()[:300].decode(errors="replace")}'
    open(f'{OUT}/{name}.mp3', 'wb').write(d); return f'{name} {len(d) / 1e6:.2f} MB'
with ThreadPoolExecutor(2) as ex:
    for l in ex.map(make, TAKES): print(l, flush=True)
