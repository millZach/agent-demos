"""The Last Minute: music cues from ElevenLabs Music. Needs your own key in the environment variable ELEVENLABS_API_KEY. Costs credits.
python3 ai_music.py <out_dir> A1 A2 A3 B1 ... (letter = version, number = cue, a trailing letter = another take: A3b)"""
import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ['ELEVENLABS_API_KEY']; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
STYLE = dict(
 A=['cinematic symphony orchestra', 'live recording in a large concert hall', 'noble French horns', 'warm full strings', 'timpani and orchestral bass drum', 'majestic, awe turning into hope', 'natural dynamics'],
 B=['intimate chamber music', 'close felt piano', 'expressive solo violin', 'solo cello', 'harp and celesta', 'tender, luminous, full of wonder', 'natural dynamics', 'live recording'],
 C=['orchestral score driven by struck metal', 'anvils, brake drums, chains and steel plates played as percussion', 'marimba and low spiccato strings', 'low brass', 'huge bass drums', 'hand-played, human, powerful', 'live recording in a vast steel hall'])
NEG = ['vocals', 'lyrics', 'choir singing words', 'spoken word', 'synthesizer', 'electronic beat', 'electric guitar', 'drum kit', 'fade in', 'lo-fi quality', 'tempo changes']
# the tune of the film is played by our own recorded orchestra (music.py); these cues are original music around it
# one mood per cue, so that it runs evenly and can be locked to the picture. D minor below, D major for everything hopeful
def cue(ms, text, add, avoid=()): return [('Cue', ms, text, add, list(avoid))]
CUES = {
 'f': cue(9000, 'one single long crescendo from almost silent to overwhelming, ending at its loudest', ['key of D minor', 'one unbroken crescendo', 'low tremolo strings', 'bass drum and timpani roll', 'falling into the dark', 'suspense'], ['melody', 'steady beat', 'major key']),
 'm': cue(10000, 'a huge machine turning: heavy driving ostinato at full power from the first beat to the last', ['key of D minor', 'relentless eighth-note ostinato', 'heavy accents on every beat', 'dark, powerful, exciting', 'immediate start on beat one', 'same energy throughout'], ['quiet', 'slow intro', 'ending', 'major key']),
 't': cue(12000, 'a broad noble theme that enters at once and grows to a glorious climax', ['key of D major', 'original slow theme in long singing notes', 'like an old folk hymn', 'wide warm harmony', 'awe and dignity', 'immediate start on beat one', 'steadily growing'], ['minor key', 'fast', 'busy percussion', 'quiet ending']),
 'l': cue(10000, 'weightless light: a slow shimmer that sparkles and glows', ['key of D major', 'crystalline', 'soft high tremolo strings', 'rippling arpeggios', 'pure and new', 'immediate start'], ['minor key', 'heavy drums', 'loud brass', 'dark']),
 'b': cue(13000, 'hope rising: a driving build that climbs higher and higher, louder every bar, racing at the end', ['key of D major', 'accents once every two beats', 'rising harmony', 'running sixteenth notes', 'exhilarating', 'maximum energy at the very end', 'abrupt cut'], ['minor key', 'sad', 'outro', 'fade out', 'slow']),
 'e': cue(10000, 'midnight: one radiant D major chord held by everyone at full power while all the church bells of a city ring', ['key of D major', 'bright D major chord with F sharp', 'no chord changes, no melody', 'many church bells ringing', 'cymbal crash on beat one', 'timpani and bass drum on every beat', 'overwhelming joy', 'immediate start on beat one'], ['minor key', 'quiet', 'slow intro', 'sad', 'melody']),
}
def make(name, tries=0):
    v, c = name[0], name[1]; base = ['instrumental', '120 BPM', '4/4', 'steady tempo', 'studio quality'] + STYLE[v]
    chunks = [dict(text=f'[{n}]\n{{{cue}}}', duration_ms=ms, positive_styles=add[:3] + base + add[3:], negative_styles=NEG + avoid, context_adherence='medium') for n, ms, cue, add, avoid in CUES[c]]; body = dict(model_id='music_v2_5', composition_plan=dict(chunks=chunks)); json.dump(body, open(f'{OUT}/{name}.plan.json', 'w'), indent=1)
    for fmt in ('mp3_48000_192', 'mp3_44100_192', 'mp3_48000_128'):
        rq = urllib.request.Request('https://api.elevenlabs.io/v1/music?output_format=' + fmt, json.dumps(body).encode(), {'xi-api-key': KEY, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(rq, timeout=420) as r: audio = r.read()
            open(f'{OUT}/{name}.mp3', 'wb').write(audio); return f'{name}: {len(audio) / 1e6:.2f} MB {fmt}, {sum(x[1] for x in CUES[c]) / 1000:.0f} s asked'
        except urllib.error.HTTPError as e:
            if e.code == 429 and tries < 25: time.sleep(12); return make(name, tries + 1)      # another project is using the service: wait for our turn
            m = e.read()[:500].decode(errors='replace')
            if e.code in (400, 422, 403) and 'format' in m: continue
            return f'{name}: HTTP {e.code} {m}'
        except Exception as e: return f'{name}: {type(e).__name__} {e}'
def left():
    d = json.load(urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': KEY}), timeout=30)); return d['character_limit'] - d['character_count']
if __name__ == '__main__':
    a = left(); print('credits before', a, flush=True)
    with ThreadPoolExecutor(1) as ex:
        for l in ex.map(make, sys.argv[2:]): print(l, flush=True)
    b = left(); print('credits after', b, 'spent', a - b, flush=True)
