# Cut the raw ElevenLabs takes into game sounds: trimmed hits and seamless loops, plus sfx.json. usage: python audio/build_sfx.py [out-dir=game/assets/sfx]
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 44100
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'game', 'assets', 'sfx')
os.makedirs(OUT, exist_ok=True)
# hits: take, from, to (seconds). The fade out covers the last third.
HITS = {
    'pop': [('pop_1', 0, .10), ('pop_2', 0, .10), ('pop_3', .02, .17)],
    'land': [('land_1', .01, .36), ('land_3', .005, .20), ('land_2', .045, .34)],
    'land_ply': [('land_ply_1', .015, .19), ('land_ply_2', .02, .36)],
    'grind_on': [('grind_on_1', 0, .42), ('grind_on_2', 0, .36)],
    'catch': [('catch_1', .04, .24)],
    'bail': [('bail_1', .09, .86), ('bail_2', .08, .72)],
    'wheels': [('wheel_spin_1', 0, .85)],
    # a run (prompts in run_sfx.json): a goal is ticked off, the last ten seconds, time is up
    'mark': [('mark_1', 0, .64), ('mark_3', .24, .64)],
}
# loops: take, from, length, crossfade
LOOPS = {
    'roll_wood': ('roll_wood_1', .15, 3.4, .25), 'roll_ply': ('roll_ply_1', .15, 3.4, .25),
    'grind_metal': ('grind_metal_1', .1, 2.5, .25), 'grind_concrete': ('grind_concrete_1', 1.35, 1.3, .2), 'slide': ('slide_board_1', 1.95, .8, .15),
}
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
        x[:44] *= np.linspace(0, 1, 44)
        x *= .8 / np.abs(x).max()
        total += save(f'{name}_{k}', x); files.append(f'{name}_{k}.mp3')
    info[name] = {'files': files}
for name, (src, a, length, fade) in LOOPS.items():
    x = load(src); s, n, f = int(a * SR), int(length * SR), int(fade * SR)
    seg = x[s:s + n + f]
    assert len(seg) == n + f, (name, len(seg), n + f)
    t = np.linspace(0, np.pi / 2, f)
    loop = seg[:n].copy(); loop[:f] = seg[:f] * np.sin(t) + seg[n:] * np.cos(t)
    # even out slow swells, then bring every loop to the same level
    w = int(.12 * SR); env = np.sqrt(np.convolve(np.concatenate([loop[-w:], loop, loop[:w]]) ** 2, np.ones(w) / w, 'same'))[w:-w]
    loop *= (np.median(env) / np.maximum(env, np.median(env) * .3)) ** .6
    loop *= .1 / np.sqrt((loop ** 2).mean())
    loop = np.tanh(loop * 1.2) / 1.2
    m = int(MARGIN * SR)
    total += save(name, np.concatenate([loop[-m:], loop, loop[:m]]))
    info[name] = {'files': [name + '.mp3'], 'loop': [MARGIN, MARGIN + length]}
    print(f'{name}: loop {length}s, join step {abs(loop[0] - loop[-1]):.3f}')
json.dump(info, open(os.path.join(OUT, 'sfx.json'), 'w'), indent=1)
print('total bytes', total)
