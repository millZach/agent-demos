"""Second round, 22 December evening: instrumental, 102.75 BPM (asked for as 103), handpan (D) and strings (E). Reads the key from ELEVENLABS_API_KEY.
python3 gen_music2.py <out_dir> D1 E1     refuses a take that exists, a third attempt, and anything that would leave less than KEEP credits"""
import json, os, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ['ELEVENLABS_API_KEY']; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
BAR = 240000 / 103; KEEP = 4000; COST = 1050
HARM = ['D major', 'chords D major, G major, D major, A major, one bar each', 'deep D pedal']
BASE = ['instrumental', '103 BPM', '4/4', 'steady tempo', 'real acoustic instruments recorded close', 'studio quality'] + HARM
NEG = ['vocals', 'singing', 'humming', 'choir', 'spoken word', 'lyrics', 'synth lead', 'supersaw', 'acid synth', 'EDM snare roll', 'siren riser', 'minor key', 'dark', 'sad', 'aggressive', 'tempo changes', 'fade in', 'lo-fi quality', 'distorted']
P = {
 'D': dict(style=['handpan trance', 'organic downtempo', 'solo handpan (hang drum) in D Sabye leads', 'warm ringing metal overtones, fingertips and ghost notes', 'hypnotic, floating, happy'],
      pat='a hypnotic rolling handpan pattern', tune='the handpan plays a wide singing melody over its own rolling pattern', solo='solo handpan', big='bowed string ensemble pad glows behind the handpan', rise=['rolling handpan gets denser and higher', 'low bowed strings swell upward'], bad=['piano', 'guitar', 'violin solo']),
 'E': dict(style=['organic string trance', 'kora and concert harp carry the pattern', 'hammered dulcimer sparkle', 'solo cello and solo violin sing the melody', 'hypnotic, soaring, happy'],
      pat='a hypnotic rolling plucked pattern on kora and harp', tune='solo violin and cello sing one wide soaring melody over the rolling plucked strings', solo='solo cello with a few harp notes', big='full warm bowed string ensemble', rise=['tremolo strings climb higher', 'pizzicato and harp get denser'], bad=['piano', 'electric guitar', 'handpan', 'country fiddle'])}
def sections(p):
    S = [ # name, bars, direction, first styles, avoid, adherence
     ('Pattern', 4, f'{p["pat"]} starts on the very first beat, warm deep bass and a soft pulse under it', [p['pat'], 'starts at once on beat one', 'warm deep round sub bass', 'soft muted pulse on every beat'], ['big drums', 'silence', 'slow intro', 'crash cymbal'], 'medium'),
     ('Bloom', 4, 'frame drum, hand drums and shakers join one after the other, a new layer with every bar', ['frame drum and hand drums join', 'shakers', 'a new layer every bar', p['pat'] + ' continues'], ['breakdown', 'quiet'], 'medium'),
     ('Build', 3, 'no kick and no bass, the pattern gets denser and climbs, everything rises toward the drop', p['rise'] + ['no kick drum', 'growing anticipation', 'frame drum roll'], ['steady groove', 'drop', 'bass line', 'electronic riser'], 'medium'),
     ('Drop', 4, 'the drop on the first beat: soft round kick on every beat, deep rolling bass, the melody wide and free', ['soft round four on the floor kick', 'deep rolling bass', p['tune'], 'euphoric and open'], ['slow build', 'quiet', 'breakdown'], 'medium'),
     ('Drop 2', 4, 'full groove continues, brighter, the melody soars higher, answered by its own echo', ['full kick, bass and hand drums continue', 'melody soars higher with long echoes', p['big']], ['quiet', 'breakdown'], 'medium'),
     ('Breakdown', 4, f'all drums and bass stop. Only {p["solo"]}, slow and tender, over one soft held warm chord', [p['solo'] + ' alone', 'no drums at all', 'no bass', 'one soft held warm chord', 'tender, intimate, slow single notes'], ['drums', 'kick drum', 'percussion', 'shaker', 'bass line', 'loud', 'energetic', 'fast pattern'], 'low'),
     ('Final Drop', 4, 'the biggest and happiest drop on the first beat, everything plays together', ['biggest happiest moment', 'full soft kick and deep rolling bass from the first beat', p['big'], p['tune'], 'hand drums, claps and shakers'], ['slow build', 'quiet', 'breakdown'], 'medium'),
     ('Outro', 4, f'the beat is gone. Only {p["solo"]}, soft single notes far apart, ringing out', [p['solo'] + ' alone', 'soft single notes far apart', 'long natural ringing', 'peaceful sunrise'], ['drums', 'kick drum', 'bass line', 'loud', 'energetic', 'fast pattern'], 'low')]
    return S
def left(): d = json.load(urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': KEY}), timeout=20)); return d['character_limit'] - d['character_count']
def make(tag):
    p = P[tag[0]]; f = f'{OUT}/{tag}.sections.json'; S = json.load(open(f)) if os.path.exists(f) else sections(p); ch = []; done = 0
    for name, bars, cue, first, bad, adh in S:
        ms = round((done + bars) * BAR) - round(done * BAR); done += bars; ch.append(dict(text=f'[{name}]\n{{{cue}}}', duration_ms=ms, positive_styles=first + p['style'] + BASE, negative_styles=NEG + p['bad'] + bad, context_adherence=adh))
    plan = dict(model_id='music_v2_5', composition_plan=dict(chunks=ch)); json.dump(plan, open(f'{OUT}/{tag}.plan.json', 'w'), indent=1)
    rq = urllib.request.Request('https://api.elevenlabs.io/v1/music?output_format=mp3_48000_192', json.dumps(plan).encode(), {'xi-api-key': KEY, 'Content-Type': 'application/json'})
    import time
    for k in range(20):
        try:
            with urllib.request.urlopen(rq, timeout=420) as r: d = r.read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < 19: time.sleep(5); continue      # the account is shared, wait for a free place
            return f'{tag}: HTTP {e.code} {e.read()[:700].decode(errors="replace")}'
    open(f'{OUT}/{tag}.mp3', 'wb').write(d); return f'{tag}: {len(d) / 1e6:.2f} MB'
tags = sys.argv[2:]; n = left(); print('credits before', n, flush=True)
if any(t[1:] not in ('1', '2') or os.path.exists(f'{OUT}/{t}.mp3') for t in tags): sys.exit('refused: over the limit or already made')
if n - COST * len(tags) < KEEP: sys.exit(f'refused: would leave less than {KEEP}')
with ThreadPoolExecutor(2) as ex:
    for l in ex.map(make, tags): print(l, flush=True)
import time; time.sleep(6); print('credits left', left())
