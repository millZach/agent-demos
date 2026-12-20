# Cut the raw ElevenLabs takes into the racer's sounds: trimmed hits and seamless loops, plus sfx.json. usage: python audio/build_sfx.py [out-dir=game/assets/sfx]
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 44100
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'game', 'assets', 'sfx')
os.makedirs(OUT, exist_ok=True)
# hits: take, from, to (seconds), chosen from levels.py (shape) and recognise.py (what it sounds like). The fade out covers the last third.
HITS = {
    'launch': [('launch_1', 0, .55)], 'bump': [('bump_1', .012, .130), ('bump_2', 0, .170), ('bump_3', 0, .100)],
    'land': [('land_1', 0, .36), ('land_2', 0, .36), ('land_3', 0, .30)], 'wreck': [('wreck_1', .19, 1.13), ('wreck_2', 0, 1.10)],
    'scrape': [('scrape_1', .06, .53), ('scrape_2', 0, .53)], 'skid': [('skid_1', 0, .75), ('skid_2', 0, .77)],
    'rocket': [('rocket_1', 0, .85), ('rocket_2', 0, .85)], 'boom': [('boom_1', .02, .55)], 'marbles': [('marbles_1', 0, 1.1), ('marbles_2', 0, 1.1)],
    'shock': [('shock_1', 0, .65), ('shock_2', 0, .65)], 'nitro': [('nitro_1', 0, 1.98)],
    'jaw_wind': [('jaw_wind_1', 0, .56)], 'jaw_snap': [('jaw_snap_3', .06, .42)], 'chomp': [('chomp_1', 0, .70)],
    'hiss': [('hiss_1', 0, .62), ('hiss_2', 0, .42)], 'swipe': [('swipe_1', 0, .36)], 'swat': [('swat_1', 0, .34), ('swat_2', 0, .34)],
    'pickup': [('pickup_1', 0, .21), ('pickup_2', 0, .11)], 'sticks': [('sticks_1', 0, .17), ('sticks_2', .005, .15)], 'gate': [('gate_1', 0, .36)],
    'bell': [('bell_1', 0, 1.28)], 'popper': [('popper_1', .15, .85), ('popper_2', 0, .55)], 'whoosh': [('whoosh_4', .06, .60)],
    # the four stunts
    'vac_hit': [('vac_hit_1', 0, .62), ('vac_hit_2', 0, .52)], 'clang': [('clang_2', 0, .62), ('clang_1', .04, .50)], 'tip': [('tip_1', 0, .42)], 'pour': [('pour_1', 0, 1.45), ('pour_2', 0, 1.25)],
    'topple': [('topple_1', .08, .74)], 'thud': [('thud_2', 0, .34)],
}
SOFT = {'rocket': .04, 'nitro': .03}  # seconds to full level, for takes that start like a bang
# loops: take, from, length, crossfade, loudness
LOOPS = {'roll': ('roll_1', .1, 3.4, .25, .1), 'booster': ('booster_1', .3, 2.2, .25, .1), 'purr': ('purr_1', .1, 3.3, .25, .1), 'room': ('room_1', .2, 6.3, .4, .02), 'vac': ('vac_1', .85, 1.85, .25, .1)}
MARGIN = .1  # a little of the loop repeated at each end, so the padding an mp3 adds never lands inside it


def load(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'raw', name + '.mp3'), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def save(name, x):
    path = os.path.join(OUT, name + '.mp3')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '96k', path], input=np.clip(x, -1, 1).astype(np.float32).tobytes(), check=True)
    return os.path.getsize(path)


info, total = {}, 0
for name, takes in HITS.items():
    files = []
    for k, (src, a, b) in enumerate(takes, 1):
        x = load(src)[int(a * SR):int(b * SR)]
        n = len(x); f = n // 3
        x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
        s = int(SOFT.get(name, .001) * SR); x[:s] *= np.linspace(0, 1, s)
        x *= .8 / np.abs(x).max()
        total += save(f'{name}_{k}', x); files.append(f'{name}_{k}.mp3')
    info[name] = {'files': files}
for name, (src, a, length, fade, loud) in LOOPS.items():
    x = load(src); s, n, f = int(a * SR), int(length * SR), int(fade * SR)
    seg = x[s:s + n + f]
    assert len(seg) == n + f, (name, len(seg), n + f)
    t = np.linspace(0, np.pi / 2, f)
    loop = seg[:n].copy(); loop[:f] = seg[:f] * np.sin(t) + seg[n:] * np.cos(t)
    # even out slow swells, then bring every loop to the same level
    w = int(.12 * SR); env = np.sqrt(np.convolve(np.concatenate([loop[-w:], loop, loop[:w]]) ** 2, np.ones(w) / w, 'same'))[w:-w]
    loop *= (np.median(env) / np.maximum(env, np.median(env) * .3)) ** .6
    loop *= loud / np.sqrt((loop ** 2).mean())
    loop = np.tanh(loop * 1.2) / 1.2
    m = int(MARGIN * SR)
    total += save(name, np.concatenate([loop[-m:], loop, loop[:m]]))
    info[name] = {'files': [name + '.mp3'], 'loop': [MARGIN, MARGIN + length]}
    print(f'{name}: loop {length}s, join step {abs(loop[0] - loop[-1]):.3f}')
json.dump(info, open(os.path.join(OUT, 'sfx.json'), 'w'), indent=1)
print('total bytes', total)
