"""Between Beats: two solo piano takes from ElevenLabs Music. The key comes from the environment (ELEVENLABS_API_KEY).   python3 piano.py <out_dir> D | E
The film uses take E. Every run gives another performance, so ours cannot be made again. Music for film seconds 2.5 to 42 and for the end from 46.8 (the last section, cut off and placed there)."""
import json, os, sys, urllib.request, urllib.error
KEY = os.environ['ELEVENLABS_API_KEY']; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
STYLE = dict(
 D=['solo acoustic grand piano', 'one pianist, real live performance', 'intimate close felt piano sound', 'warm wooden room', 'D major', 'slow, 66 BPM, gentle rubato', 'tender, wide-eyed wonder', 'expressive touch, long pedal', 'singing memorable melody'],
 E=['solo acoustic concert grand piano in front', 'one pianist, real live performance', 'very soft distant string section far behind', 'spacious hall', 'F major with lydian colour', 'slow flowing, 72 BPM', 'luminous, awe, discovering something enormous', 'rolling left hand, lyrical right hand', 'natural dynamics'])
NEG = ['vocals', 'choir', 'drums', 'percussion', 'beat', 'synthesizer', 'electronic', 'bass guitar', 'guitar', 'jazz', 'ragtime', 'pop song', 'fast tempo', 'dark', 'sad', 'dissonant', 'lo-fi quality', 'fade in']
PARTS = [('Curious', 10500, 'the piano enters quietly with a few single notes and a small curious melody', ['very quiet and sparse', 'small tender melody, single notes', 'soft open harmony below'], ['loud', 'busy']),
 ('Discovering', 10000, 'the melody grows warmer and begins to flow, step by step', ['same melody grows', 'flowing broken chords in the left hand', 'warmer and fuller, gently rising'], ['sudden change']),
 ('Wonder', 5000, 'the widest and most beautiful moment, the melody soars over full rich chords', ['emotional high point', 'melody soars high and sings', 'full rich warm chords, still tender'], ['quiet', 'aggressive']),
 ('Crystal', 4000, 'calm again, crystalline high notes like light on snow', ['calmer and softer', 'high register, crystalline, delicate', 'long resonance'], ['loud', 'low register']),
 ('Emptiness', 10000, 'only single far-apart notes ringing out into a vast silence', ['extremely sparse', 'single notes with long silence between them', 'long ringing decay, near silence at the end'], ['chords', 'busy', 'melody runs', 'loud', 'rhythm']),
 ('Home', 6000, 'the small melody from the beginning returns, simple and quiet, and closes on one gentle final chord that rings out', ['first melody returns, simple and quiet', 'peaceful ending', 'final chord D major' , 'rings out'], ['loud', 'new section', 'abrupt stop'])]
name = sys.argv[2]; base = ['instrumental', 'studio quality recording'] + STYLE[name[0]]
chunks = [dict(text=f'[{n}]\n{{{cue}}}', duration_ms=ms, positive_styles=[(a if name[0] == 'D' else a.replace('D major', 'F major')) for a in add[:3]] + base + [(a if name[0] == 'D' else a.replace('D major', 'F major')) for a in add[3:]], negative_styles=NEG + avoid, context_adherence='high' if n != 'Curious' else 'medium') for n, ms, cue, add, avoid in PARTS]
body = dict(model_id='music_v2_5', composition_plan=dict(chunks=chunks)); json.dump(body, open(f'{OUT}/{name}.plan.json', 'w'), indent=1)
def left():
    d = json.load(urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': KEY}), timeout=30)); return d['character_limit'] - d['character_count']
a = left(); print('credits before', a, flush=True); done = False
for fmt in ('mp3_48000_192', 'mp3_44100_192', 'mp3_48000_128'):
    rq = urllib.request.Request('https://api.elevenlabs.io/v1/music?output_format=' + fmt, json.dumps(body).encode(), {'xi-api-key': KEY, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(rq, timeout=420) as r: audio = r.read()
        open(f'{OUT}/{name}.mp3', 'wb').write(audio); print(name, f'{len(audio) / 1e6:.2f} MB', fmt, f'{sum(p[1] for p in PARTS) / 1000:.1f} s asked'); break
    except urllib.error.HTTPError as e:
        m = e.read()[:600].decode(errors='replace'); print('HTTP', e.code, m)
        if not (e.code in (400, 403, 422) and 'format' in m): break
print('credits after', left())
