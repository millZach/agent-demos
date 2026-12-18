"""Sound for the film: ElevenLabs effects and music, placed on the frame where each thing happens.
python sound.py plan            what would be made, and the cost. Sends nothing.
python sound.py check           asks the service for the plan and remaining credits. Costs nothing.
python sound.py make            makes whatever is missing (finished files are kept in sound/)
python sound.py mix in.mp4 out.mp4
The key is read from ELEVENLABS_API_KEY or ~/.elevenlabs_api_key and is never printed."""
import sys, os, re, json, hashlib, subprocess, urllib.request, urllib.error
import numpy as np
SR = 48000; HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, 'sound'); API = 'https://api.elevenlabs.io/v1/'
START = dict(cockpit=0., time=153 / 24, swap=342 / 24, planet=506 / 24, crowd=718 / 24, paper=878 / 24, home=1103 / 24); END = 1281 / 24; LINE = 2.5  # LINE: the thread-and-bead scene starts this far into 'paper'

# name: (what to ask for, seconds)
FX = dict(
    hum=('Small spaceship cabin room tone, low warm engine hum, faint electronic ticking, steady, no music', 8.),
    drum=('Fingertips drumming quickly on a metal table, repeated impatient four finger rolls, close microphone', 2.),
    servo=('Small friendly robot turning its head, short soft servo whirr', .7),
    servo_up=('Small robot arm rising slowly and reluctantly, quiet servo whine ending in a click', 1.2),
    tap=('Tiny metal claw tapping quickly on a plastic knob, close, dry', .6),
    slam=('Heavy metal lever slammed down hard into its stop, mechanical clunk', .8),
    boom=('Deep cinematic impact with a rush of air, spaceship lurching sideways, metal rattling', 2.5),
    vortex=('Swirling wormhole rushing past, airy roaring wind with shimmering tones, continuous', 5.),
    blob=('Blob of liquid wobbling weightlessly in the air, soft gloopy sound', 1.8),
    dive=('Fast whoosh rushing forward that ends suddenly muffled as if plunging underwater', 1.1),
    shimmer=('Many porcelain figurines chiming softly as they glide past, delicate glassy shimmer', 2.5),
    tink=('Teaspoon tapping a porcelain teacup once, bright clear ring, close microphone', 1.),
    ripple=('Long row of porcelain plates rattling in a wave from left to right, rising in pitch', 1.8),
    yelp=('Cartoon middle aged man yelps in surprise, one short wordless shout', .8),
    chuckle=('Very old man chuckling wheezily to himself, wordless', 1.8),
    ratchet=('Clockwork robot head turning one notch, crisp mechanical ratchet click', .5),
    buzzer=('Small comedy nose lamp buzzing like a silly electric buzzer, short', .8),
    huff=('Grumpy small man huffs and takes an indignant breath through his nose, wordless', .9),
    hop=('Ball of wool making two soft little hops, muffled felt thuds', .8),
    stab=('Small wooden flag pole planted firmly into thick rope, dull thunk', .6),
    sniff=('Giant slow nose sniffing twice, deep and breathy', 1.),
    inhale=('Giant taking a huge shaky breath in before a sneeze, building', 1.6),
    sneeze=('Enormous comical explosive sneeze from a giant, with a blast of wind', 1.6),
    unwind=('Thick yarn unspooling extremely fast from a huge ball, fluttering whirr, slowing at the end', 3.),
    crowd_l=('Large crowd of grumpy men shouting one short wordless chant in unison, outdoors', .8),
    crowd_r=('Large crowd of small robots answering with one short chirpy beep chant in unison', .8),
    sink=('A whole city softly sinking into thick paper and powder, deep muffled rumble fading into silence', 2.2),
    thread=('Thread pulled quickly along paper, light zip', .5),
    wind=('Rope winding round and round very fast, accelerating whirr', 1.1),
    taut=('Coiled rope pulled suddenly tight, stretching creak ending in a snap', 1.),
    shrink=('Small toy robot folding itself away, descending series of tiny clicks and pops', 1.),
    bead=('Glass bead bouncing once and settling on thick paper', .7),
    stitch=('Needle and thread punching through heavy paper three times quickly, close', .7),
    unpick=('Stitches being pulled out of paper one after another, light snapping threads', 1.2),
    nudge=('Glass marble rolling a short distance over a wooden table and stopping, close microphone', 1.5),
    drip=('One heavy drop falling and landing on thick paper, wet splat', .7),
    soak=('Liquid soaking rapidly through paper, spreading fizzing whisper', 1.2),
    plops=('Coffee splashing into a ceramic mug in quick plops, close microphone', 1.4),
    flump=('Heavy folded blanket dropped onto a sofa, one soft muffled thump, close microphone', .9),
    settle=('Spaceship cabin dropping gently back onto its floor, soft creak and rattle', 1.2),
    fray=('Knitted glove unravelling quickly, soft fluttering yarn falling onto a desk', 1.2),
    ding=('Small dashboard indicator changing over, friendly soft two note chime', .7),
    turn=('Spaceship banking gently away, engine rising and fading into the distance', 1.8))

# scene, seconds into it, effect, gain in dB, pan (-1 left to 1 right)
CUES = [('cockpit', 0., 'hum', -20, 0), ('cockpit', .86, 'servo', -12, .5), ('cockpit', .95, 'drum', -14, -.5), ('cockpit', 1.80, 'servo', -15, .5), ('cockpit', 2.56, 'tap', -13, .3), ('cockpit', 3.0, 'servo', -15, .5), ('cockpit', 4.0, 'slam', -5, .2), ('cockpit', 4.08, 'boom', -5, 0), ('cockpit', 4.10, 'vortex', -15, 0), ('cockpit', 4.15, 'blob', -11, 0), ('cockpit', 5.70, 'dive', -5, 0),
    ('time', .95, 'shimmer', -13, 0), ('time', 3.55, 'tink', -7, -.4), ('time', 3.72, 'ripple', -10, 0), ('time', 4.97, 'yelp', -7, 0), ('time', 5.75, 'chuckle', -15, .4), ('time', 6.85, 'dive', -9, 0),
    ('swap', .60, 'hum', -23, 0), ('swap', 1.00, 'ratchet', -11, -.3), ('swap', 1.27, 'ratchet', -11, -.3), ('swap', 1.55, 'ratchet', -10, -.3), ('swap', 2.10, 'buzzer', -14, -.3), ('swap', 2.35, 'huff', -10, .4), ('swap', 3.48, 'ratchet', -9, -.3), ('swap', 3.50, 'buzzer', -16, -.3), ('swap', 4.35, 'slam', -5, .1), ('swap', 4.43, 'boom', -6, 0), ('swap', 4.45, 'vortex', -17, 0), ('swap', 5.85, 'dive', -10, 0),
    ('planet', 1.33, 'hop', -12, 0), ('planet', 2.03, 'stab', -7, .2), ('planet', 2.98, 'sniff', -10, 0), ('planet', 3.72, 'sniff', -12, 0), ('planet', 3.90, 'inhale', -9, 0), ('planet', 5.43, 'sneeze', -3, 0), ('planet', 5.60, 'unwind', -10, 0), ('planet', 8.0, 'dive', -4, 0),
    ('crowd', 4.70, 'sink', -8, 0),
    ('paper', .40, 'thread', -13, -.6), ('paper', .60, 'wind', -11, -.3), ('paper', .72, 'shrink', -14, .4), ('paper', 1.54, 'taut', -9, -.3), ('paper', 1.88, 'bead', -11, .4),
    ('paper', LINE + .52, 'stitch', -15, -.4), ('paper', LINE + 1.28, 'stitch', -15, .4), ('paper', LINE + 1.30, 'bead', -15, .4), ('paper', LINE + 1.92, 'stitch', -14, -.4), ('paper', LINE + 2.23, 'stitch', -14, .4), ('paper', LINE + 2.58, 'stitch', -13, -.4), ('paper', LINE + 2.70, 'stitch', -13, .4), ('paper', LINE + 3.70, 'unpick', -15, 0), ('paper', LINE + 5.20, 'nudge', -11, .3), ('paper', LINE + 6.0, 'drip', -6, .1), ('paper', LINE + 6.12, 'soak', -11, 0),
    ('home', .38, 'plops', -11, -.2), ('home', .50, 'hum', -20, 0), ('home', .93, 'flump', -12, -.3), ('home', .95, 'settle', -10, 0), ('home', 2.18, 'fray', -10, -.2), ('home', 4.45, 'servo_up', -11, .4), ('home', 5.47, 'ding', -12, .3), ('home', 5.70, 'turn', -11, 0)]
CUES += [('crowd', .92 * i + (0 if side < 0 else .46) + .05, 'crowd_l' if side < 0 else 'crowd_r', -13 + 3 * min(1, i / 4) if i else -18, .45 * side) for i in range(1, 5) for side in (-1, 1)]
LIFT = dict(servo=3, drum=4, tap=4, ripple=3, chuckle=8, buzzer=2, unwind=4, sink=9, thread=4, plops=7, fray=6, servo_up=8, crowd_l=5, crowd_r=5)  # raised after measuring them against the music
CUES = [(s, t, n, g + LIFT.get(n, 0), p) for s, t, n, g, p in CUES]

# Every world has its own band; the lounge trio from the start comes home at the end. Section edges are the film's own cuts and hits.
BASE = ['instrumental', 'playful film score']; NOT = ['vocals', 'singing', 'lyrics']
MUSIC = [('Bickering', 0., 4.083, ['deadpan spy lounge jazz trio', 'plucked upright bass', 'brushed snare', 'muted vibraphone', '112 bpm'], NOT), ('Wrong turn', 4.083, 14.25, ['dreamy music box waltz in 3/4', 'celesta and glass harmonica', 'swooping theremin', 'harp glissandos', 'weightless, no drums'], NOT + ['drums', 'bass guitar']),
    ('Swapped', 14.25, 21.083, ['wonky clockwork march', 'ticking clocks and woodblocks', 'comic bassoon solo', 'detuned toy piano'], NOT + ['vibraphone']), ('Planet', 21.083, 26.53, ['tiptoeing pizzicato strings', 'solo tuba', 'sparse and suspenseful', 'rising tremolo strings into a held breath'], NOT + ['drum kit']),
    ('Sneeze', 26.53, 29.917, ['frantic orchestral gallop, 180 bpm', 'racing violins', 'xylophone runs', 'cymbal crashes', 'full orchestra'], NOT), ('City', 29.917, 34.67, ['pompous military brass band march', 'trumpets and trombones', 'snare drum rolls and bass drum', 'loud and triumphant'], NOT + ['strings']),
    ('Almost nothing', 34.67, 45.958, ['very quiet solo felt piano', 'single slow notes with long silences', 'tender and intimate', 'one soft bowed cello note', 'no percussion'], NOT + ['drums', 'brass', 'bass', 'orchestra']), ('Home', 45.958, END, ['deadpan spy lounge jazz trio', 'plucked upright bass', 'brushed snare', 'warm vibraphone melody', 'gentle final chord'], NOT + ['orchestra'])]
# The lounge trio is its own short piece, so the opening and the ending are the same band: opening, return, last chord.
TRIO = [('Opening', 4083, ['deadpan spy lounge jazz trio', 'plucked upright bass', 'brushed snare', 'muted vibraphone melody', '112 bpm']), ('Return', 4417, ['deadpan spy lounge jazz trio', 'plucked upright bass', 'brushed snare', 'vibraphone melody continues', '112 bpm']), ('Last bar', 3000, ['same jazz trio', 'final vibraphone flourish', 'ends on one ringing chord'])]
LEVEL = {'Bickering': -25., 'Wrong turn': -25., 'Swapped': -26., 'Planet': -27., 'Sneeze': -23., 'City': -23., 'Almost nothing': -30., 'Home': -25.}  # how loud the music sits in each world, dB

def key():
    k = os.environ.get('ELEVENLABS_API_KEY'); f = os.path.expanduser('~/.elevenlabs_api_key')
    if not k and os.path.exists(f): k = open(f, encoding='utf-8-sig').read()
    if not k or not k.strip(): sys.exit('No ElevenLabs key found (ELEVENLABS_API_KEY or ~/.elevenlabs_api_key)')
    return k.strip()
def call(path, body=None):
    r = urllib.request.Request(API + path, data=None if body is None else json.dumps(body).encode(), headers={'xi-api-key': key(), 'Content-Type': 'application/json'})
    try: return urllib.request.urlopen(r, timeout=300).read()
    except urllib.error.HTTPError as e: sys.exit(f'ElevenLabs said {e.code}: {e.read().decode(errors="replace")[:400]}')
def file_for(name, body): return os.path.join(DIR, name + '_' + hashlib.md5(json.dumps(body, sort_keys=True).encode()).hexdigest()[:6] + '.mp3')
def save(f, b):
    if len(b) < 2000: sys.exit(f'too small to be audio: {len(b)} bytes')
    open(f + '.part', 'wb').write(b); os.replace(f + '.part', f)
def fx_body(n): return dict(text=FX[n][0], duration_seconds=FX[n][1], prompt_influence=.5, model_id='eleven_text_to_sound_v3')
def music_body():
    ms = [round(b * 1000) - round(a * 1000) for _, a, b, *_ in MUSIC]; assert min(ms) >= 3000 and abs(sum(ms) - END * 1000) < 2, ms
    return dict(model_id='music_v2_5', composition_plan=dict(chunks=[dict(text=f'[{n}]', duration_ms=d, positive_styles=st + BASE, negative_styles=no, context_adherence='low') for (n, _, _, st, no), d in zip(MUSIC, ms)]))
def trio_body(): return dict(model_id='music_v2_5', composition_plan=dict(chunks=[dict(text=f'[{n}]', duration_ms=d, positive_styles=st + BASE, negative_styles=NOT + ['orchestra']) for n, d, st in TRIO]))
def score():
    """The whole background track: each world set to its own level, the trio at both ends."""
    N = int(END * SR); m = np.zeros((N, 2), np.float32); a = load(file_for('music', music_body())); t = load(file_for('trio', trio_body())); k = round(TRIO[0][1] * SR / 1000)
    for i, (n, b, e, *_) in enumerate(MUSIC):
        x = {'Bickering': t[:k], 'Home': t[k:]}.get(n); x = a[int(b * SR):int(e * SR)] if x is None else x; x = x * 10 ** (LEVEL[n] / 20) / np.sqrt((x ** 2).mean()); w = int(.03 * SR); x[:w] *= np.linspace(0, 1, w)[:, None]; x[-w:] *= np.linspace(1, 0, w)[:, None]; j = int(b * SR); m[j:j + len(x)] += x[:N - j]
    return m
def used(): return sorted({c[2] for c in CUES})
def todo(): return [n for n in used() if not os.path.exists(file_for(n, fx_body(n)))]

def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
def smooth(x, sec): w = int(sec * SR) | 1; c = np.cumsum(np.concatenate([[0.], np.pad(x.astype(np.float64), w // 2)])); return (c[w:] - c[:-w]) / w
def ready(a):
    """Cut the silence in front of the sound and set it to a common loudness (loudest 50 ms)."""
    w = int(.01 * SR); r = np.sqrt((a[:len(a) // w * w] ** 2).mean(1).reshape(-1, w).mean(1)); on = max(0, int(np.argmax(r > .15 * np.sort(r)[-3])) * w - int(.006 * SR)); a = a[on:]
    return a * .2 / max(1e-5, np.sqrt(smooth((a ** 2).mean(1), .05).max()))
def mix(src, out, stems=None):
    N = int(END * SR); fx = np.zeros((N + SR * 12, 2), np.float32); get = stems or (lambda n: load(file_for(n, fx_body(n)))); cache = {}
    for s, t, n, g, p in CUES:
        if n not in cache: cache[n] = get(n) if stems else ready(get(n))
        a = cache[n].copy(); L = int(.003 * SR); a[:L] *= np.linspace(0, 1, L)[:, None]; R = min(len(a), int(.08 * SR)); a[-R:] *= np.linspace(1, 0, R)[:, None]; i = int((START[s] + t) * SR); a *= 10 ** (g / 20) * np.array([min(1, 1 - p * .7), min(1, 1 + p * .7)]); fx[i:i + len(a)] += a
    fx = fx[:N]; m = get('music') if stems else score()
    e = smooth(smooth(smooth(np.abs(fx).max(1), .05), .14), .14); m *= (1 - .62 * np.clip(e / .12, 0, 1))[:, None]  # music steps back for the effects
    y = fx + m; tail = int(.35 * SR); y[-tail:] *= np.linspace(1, 0, tail)[:, None]; wav = os.path.join(DIR, 'mix.f32'); np.float32(y).tofile(wav); pcm = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', wav]
    q = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *pcm, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; lufs = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', q)[-1]); up = -15.5 - lufs if lufs > -60 else 0.
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, *pcm, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', f'volume={up:.2f}dB,aresample=192000,alimiter=limit=0.8:attack=3:release=80:level=0,aresample={SR}', '-ar', str(SR), '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out], check=True); os.remove(wav); mix.parts = fx, m; return y

if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True); cmd = sys.argv[1] if len(sys.argv) > 1 else 'plan'
    if cmd == 'plan':
        q = todo(); sec = sum(FX[n][1] for n in q); print(len(CUES), 'cues from', len(used()), 'effects;', len(q), 'to make,', round(sec, 1), 's, about', round(sec * 40), 'credits; music', round(END, 2), 's in', len(MUSIC), 'sections'); music_body()
        print('unused:', sorted(set(FX) - set(used()))); [print(f'{START[s] + t:6.2f}  {n}') for s, t, n, *_ in sorted(CUES, key=lambda c: START[c[0]] + c[1])]
    elif cmd == 'check': d = json.loads(call('user/subscription')); print({k: d.get(k) for k in ('tier', 'status', 'character_count', 'character_limit')})
    elif cmd == 'make':
        only = sys.argv[2:]
        for n in todo():
            if only and n not in only: continue
            save(file_for(n, fx_body(n)), call('sound-generation', fx_body(n))); print('made', n, flush=True)
        for n, b in (('music', music_body()), ('trio', trio_body())):
            if not os.path.exists(file_for(n, b)) and (not only or n in only): save(file_for(n, b), call('music', b)); print('made', n)
    elif cmd == 'mix': mix(sys.argv[2], sys.argv[3]); print('mixed', sys.argv[3])
