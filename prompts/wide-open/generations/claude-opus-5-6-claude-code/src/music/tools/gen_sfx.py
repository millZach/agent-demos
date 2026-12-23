"""Single sounds for Wide Open from the ElevenLabs effect generator. Reads the key from ELEVENLABS_API_KEY. python3 gen_sfx.py <out> [name ...]   stops at LIMIT credits a run"""
import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ['ELEVENLABS_API_KEY']; OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
E = ', realistic field recording, no music, no speech'
FX = dict(
 river=(16., 'Wide calm Amazon river at dusk lapping gently against wooden posts, close quiet water' + E, 1),
 insects=(15., 'Tropical night insects and tree frogs at dusk in the Amazon, soft steady chorus, distant' + E, 1),
 dusk_birds=(9., 'A few evening jungle birds calling far and near across a quiet river, sparse' + E, 0),
 dawn=(18., 'Tropical dawn chorus, first morning birds singing near and far over a quiet river, fresh and joyful' + E, 0),
 leaves=(8., 'A bundle of dry palm leaves shaken by hand in a steady slow rhythm, one short crisp rustle at a time with a pause between, close and dry' + E, 0),
 swallow=(2., 'One soft natural swallow of a sip of liquid, very close, from inside the head, quiet' + E, 0),
 lips=(1.5, 'Lips leave the rim of a wooden cup, tiny wet sound and a soft breath out, very close' + E, 0),
 breath=(8., 'Slow relaxed breathing through the nose, first person, very close, calm' + E, 0),
 wings=(4., 'One large butterfly flutters close past the ear, soft papery wingbeats, dry and delicate' + E, 0),
 grow=(8., 'Living wood creaking and stretching as a tree grows fast, bark crackling softly, warm and gentle' + E, 0),
 unroll=(4., 'Big fresh leaves unrolling and opening, soft leathery rustle, close' + E, 0),
 pops=(5., 'Fresh flower buds popping open one after another, small soft moist pops with pauses between, close' + E, 0),
 wheel=(8., 'A huge old wooden wheel starts to turn, heavy timber groaning slowly, faster and faster' + E, 0),
 rush=(4., 'A huge warm rush of air bursts upward and opens into wide space, deep soft whoosh' + E, 0),
 bell=(3., 'One small crystal glass bell struck once, pure clear tone, long ringing decay' + E, 0),
 sparkle=(5., 'Fingertips trail through sparkling shallow water, light glittering droplets' + E, 0),
 flock=(5., 'A large flock of birds sweeps close overhead, hundreds of soft wings, joyful distant calls' + E, 0),
 baby=(2.5, 'A happy baby laughs, bubbly giggle' + E, 0),
 child=(2.5, 'A small child laughs with delight, running past outdoors' + E, 0),
 whale=(5., 'A humpback whale sings far away in the deep sea, gentle and warm' + E, 0),
 ocean=(3.5, 'Bright ocean swell breaking softly, open sea air' + E, 0),
 reef=(3.5, 'Coral reef underwater, crackling shrimp and streams of bubbles' + E, 0),
 glass=(3.5, 'A forest of glass leaves tinkling in the wind, delicate, many tiny clear chimes' + E, 0),
 feathers=(3., 'Thousands of soft feathers ruffling in a warm breeze, close' + E, 0),
 call1=(1.8, 'One woman far away gives a joyful wordless whoop of greeting, echoing outdoors' + E, 0),
 call2=(1.8, 'One man far away gives a happy wordless shout of welcome, echoing outdoors' + E, 0),
 call3=(1.8, 'Two children far away squeal with delight, outdoors' + E, 0),
 heart=(5., 'Slow deep human heartbeat heard from inside the body, soft, warm' + E, 0),
 under=(9., 'Underwater quiet, soft deep water hum with a few slow bubbles' + E, 0),
 gulp=(1.5, 'One enormous deep gulp heard from inside, liquid and round' + E, 0),
 pour=(3., 'A great rush of thick warm liquid pouring down a tunnel past us, deep, flowing' + E, 0),
 laughs=(8., 'Ten friends of mixed ages burst out laughing together with joy in an open wooden house' + E, 0),
 claps=(6., 'Ten people clapping happily and loosely in an open wooden house' + E, 0),
 swarm=(7., 'Thousands of butterflies take off at once, a soft storm of papery wings all around, no buzzing' + E, 0),
 squeeze=(1.2, 'A warm hand grabs and squeezes another hand, soft skin and sleeve cloth, very close' + E, 0),
 man=(2.5, 'One man in his forties laughs with warm surprised happiness, close, natural' + E, 0),
 flap=(3., 'A light paper fan flapping quickly right next to the microphone, about ten distinct soft papery flaps a second, loud and dry, no hum' + E, 0),
 storm=(6., 'A huge flock of small birds takes off at once all around, loud rushing storm of fluttering wings, no calls' + E, 0),
 sigh=(1.5, 'A soft contented breath out through the open mouth after drinking, airy, unvoiced, very close' + E, 0),
 shake=(3., 'One single short crisp shake of a bundle of dry palm leaves, then silence, loud and close' + E, 0),
 leave=(2.5, 'One butterfly takes off and flutters away into the distance, soft papery wings, fading' + E, 0),
)
def left(): d = json.load(urllib.request.urlopen(urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': KEY}), timeout=20)); return d['character_limit'] - d['character_count']
def make(n):
    if os.path.exists(f'{OUT}/{n}.mp3'): return f'{n}: there already'
    d, p, loop = FX[n]; b = dict(text=p, duration_seconds=d, prompt_influence=.5); loop and b.update(loop=True, model_id='eleven_text_to_sound_v2')
    for _ in range(4):
        rq = urllib.request.Request('https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_192', json.dumps(b).encode(), {'xi-api-key': KEY, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(rq, timeout=120) as r: open(f'{OUT}/{n}.mp3', 'wb').write(r.read()); return f'{n}: {d} s, credits {r.headers.get("character-cost")}'
        except urllib.error.HTTPError as e:
            if e.code != 429: return f'{n}: HTTP {e.code} {e.read()[:300].decode(errors="replace")}'
            time.sleep(4)
    return f'{n}: busy, not made'
names = sys.argv[2:] or list(FX); print('credits left', left(), 'seconds asked for', sum(FX[n][0] for n in names), flush=True)
with ThreadPoolExecutor(3) as ex:
    for l in ex.map(make, names): print(l, flush=True)
