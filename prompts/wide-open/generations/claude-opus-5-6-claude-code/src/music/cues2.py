"""The sounds of the slower version: 79.333 s, 34 bars, music at 102.75 BPM. Built from cues.py (same table format, read its head). Everything up to 28.6 s stays where it was; time +2.333 s; the great eye, home and sunrise +7 s; leaves, worlds, stars and gates are new.
The numbers one may want to change are the lists right below."""
import cues as old
MB = 60 / 102.75; m = lambda k: k * MB; b = old.b
STARS = [m(59.5), m(60), m(60.5), m(61), m(61.5)]      # a fingertip opens a star: 34.744 ... 35.912 s, final times from the lead, 18:26
STAR_NOTES = (57, 62, 66, 69, 74)      # A D F# A D, rising: the chord of bars 14 and 15 is D major
GATES = {79: (61, 64, 69, 73), 82: (60, 65, 69, 72), 85: (60, 64, 67, 72), 88: (62, 67, 71, 74), 90: (62, 65, 70, 74), 92: (60, 64, 67, 72), 94: (61, 64, 69, 73), 96: (62, 66, 69, 74)}      # beat of the gate: a quick run in the chord of the world it leads into, its last note lands on the gate
PAN = {48: 'handpan_C3', 50: 'handpan_D3', 52: 'handpan_E3', 53: 'handpan_F3', 55: 'handpan_G3', 57: 'handpan_A3', 60: 'handpan_C4', 62: 'handpan_D4', 64: 'handpan_E4', 65: 'handpan_F4', 67: 'handpan_G4', 69: 'handpan_A4'}
C = []
def add(name, part, f, a, z, t, l, **o): C.append((name, part, f, a, z, t, l, o))
def pan_note(name, part, n, t, l, pan=0, ring=2.6):      # one struck note of a real handpan
    k = min(PAN, key=lambda q: (abs(q - n), -q)); add(name, part, PAN[k], 0, ring * 2 ** ((n - k) / 12), t, l, p=n - k, pan=pan, hp=180, fo=.6 * ring, room='sky', send=-7, snap=1)
SKIP = {'gulp', 'leafbundle', 'stars', 'bigwings', 'orchid', 'air', 'calls'}; LATER = dict(time=7 / 3, looking=7., home=7., sunrise=7.)
MOVED = {      # (name, time in cues.py): (film time, loudness, changed options, piece of the recording)
    ('flower', 34.75): (36.4, -27, dict(fi=.8, fo=.9), (.9, 2.2)), ('laughter', 58.5): (65.6, -17, dict(fi=.6)),
    ('cloth', .95): (.5, -39, {}), ('cup', 2.96): (3.1, -38, {}), ('cloth', 2.98): (3.0, -38, dict(fi=.2, fo=.35), (2.4, 3.2)),                                             # the cup rises, sinks
    ('pour', 56.78): (63.5, -19, dict(p=-5, fi=1., fo=1.1, lp=5000), (0, 2.6)), ('rush', 57.72): (64.3, -21, dict(p=-5, fi=.9, fo=1.6, lp=6000), (.3, 3.4)), ('wingstorm', 58.35): (65.6, -19.5, dict(fi=.8)),      # drunk: slow and liquid
    ('hand', 65.36): (72.45, -24, dict(fi=.03)), ('hand', 65.42): (72.51, -31, {}), ('hand', 65.25): (72.34, -34, {}), ('man', 65.55): (73.2, -19, dict(fi=.03, fo=.15), (.75, 1.55)),      # hand grabbed, his laugh to 74.0
    ('morpho', 67.12): (75.2, -25, dict(fi=.1, snap=0), (1.2, 2.8)), ('dawn', 61.6): (68.6, -23, dict(fo=1.2, ride=[(68.6, -8), (71, -3), (74.5, 0), (77, 1), (79.3, 0)]), (6.0, 17.5)), ('river', 60.5): (67.3, -32, dict(ride=[(67.3, -4), (73, 0), (77, 1), (79.4, 1)]))}
for name, part, f, a, z, t, l, o in old.C:
    if name in SKIP or (name, part) == ('rush', 'space'): continue
    d = LATER.get(part, 0); o = dict(o)
    if d and o.get('ride'): o['ride'] = [(q + d, g) for q, g in o['ride']]
    if (name, round(t, 2)) in MOVED: q = MOVED[name, round(t, 2)]; o.update(q[2]); a, z = q[3] if len(q) > 3 else (a, z); C.append((name, part, f, a, z, q[0], q[1], o)); continue
    C.append((name, part, f, a, z, t + d, l, o))
# ---- the healer hums, low, and hands the tune to the instrument
add('voice', 'room', 'hum', 0, 8.2, m(8), -29, fi=1.2, fo=4.2, pan=-.05, room='house', send=-9)
# ---- the end: she hums again, far away; our hand comes back to the cup, the cup rises
add('voice', 'sunrise', 'hum', 0, 5.7, m(126), -35, fi=1.5, fo=2.5, pan=-.25, lp=1500, room='house', send=-3)
add('hand', 'sunrise', 'cloth_shake', 2.4, 3.3, 76.15, -39, lp=2500, fi=.3, fo=.4); add('hand', 'sunrise', 'leather', 1.0, 1.5, 76.95, -40, lp=3000, fi=.1, fo=.2); add('cup', 'sunrise', 'cloth_shake', 4.3, 5.1, 77.1, -41, lp=2200, fi=.3, fo=.4); add('cup', 'sunrise', 'water_drops_1', 1.95, 2.5, 77.75, -37, p=-2, fo=.3, room='house', send=-8)
# ---- the leaf bundle in her hand: a stroke on every beat, a softer one between
SH = [(.171, .45), (.36, .62), (.62, .86), (.95, 1.2)]
for k in list(range(0, 24)) + list(range(120, 126)):
    part = 'room' if k < 12 else 'blue' if k < 24 else 'sunrise'; far = 0 if k < 9 else -3 if k < 24 else -5; far += -1.5 * max(0, k - 18) if k < 24 else -1.5 * (k - 120); q = SH[(k * 7 + k // 4) % 4]; r = SH[(k * 5 + 1 + k // 3) % 4]
    add('leafbundle', part, 'shake', q[0], q[1], m(k), -28.5 + far + (1.2, -.6, .4, -1)[k % 4], pan=.08, hp=500, fi=.004, hit=.10, p=(0, -1, 1, 0, -2, .5, -1.5)[k % 7], room='house', send=-13); add('leafbundle', part, 'shake', r[0] + (0, .03, .05, .035)[(k * 5 + 1 + k // 3) % 4], r[1], m(k + .5), -36 + far + (0, 1, -1.5)[k % 3], pan=.08, hp=700, fi=.006, hit=.07, p=(2, 1, 2.5)[k % 3], room='house', send=-13)
# ---- the roof opens: air that swells, no blow
add('rush', 'space', 'rush', .25, 3.2, 28.03, -21, p=-5, fi=.6, fo=1.8, room='sky', send=-10, lp=6000)      # strongest at about 29.1, when we are fastest
for j, k in enumerate(range(66, 86, 2)): add('bigwings', 'space', 'flap', 1.42, 1.72, b(k) - .05, -25, p=-15, hp=35, lp=1800, pan=(-.5, .5) if j % 2 else (.5, -.5), fi=.08, fo=.22, room='sky', send=-9)
for j, t in enumerate(STARS):
    p = (-.5, .1, .5, -.2, .3)[j % 5]; pan_note('stars', 'space', STAR_NOTES[j % 5], t, -21, p); s = (.3, 1.2, 2.0, 3.45, 3.9)[j % 5]; add('stars', 'space', 'sparkle', s, s + .55, t + .02, -30, pan=p, hp=500, fi=.05, fo=.35, room='sky', send=-7)
# the last star opens in two swells (36.35, 36.61), wide open at 37.4, and rings on into 'time': A and D belong to both chords
for t, f, p, pn, fi in ((36.35, 'handpan_A3', 0, -.3, .85), (36.35, 'handpan_D4', 0, .1, .95), (36.61, 'handpan_A4', 0, .3, .75), (36.61, 'handpan_A4', 5, -.1, .8)): add('laststar', 'space', f, .12, 3.4, t, -16.5, p=p, pan=pn, hp=150, fi=fi, fo=1.6, room='sky', send=-4)
add('laststar', 'space', 'feathers', .1, 2.4, 36.35, -27, hp=300, fi=.95, fo=1.1, pan=(-.4, .4), room='sky', send=-6)
# a soft swell of light runs out from the house at 29.78, 30.95 and 32.12, every second beat: a soft breath of air each
for j, k in enumerate(range(51, 56, 2)): add('rings', 'space', 'feathers', .2 + .5 * j, 1.35 + .5 * j, m(k) - .06, -29 - .8 * j, hp=250, lp=5000 - 800 * j, fi=.3, fo=.75, pan=(-.3, .3)[j % 2], room='sky', send=-6)
# the gold parts like an eyelid (56.07 to 57.1); our hands rise from the mat (17.74 to 18.76)
add('eyelid', 'looking', 'unroll', .9, 2.0, 56.07, -30, p=-7, fi=.6, fo=.8, room='sky', send=-6); add('cloth', 'bloom', 'cloth_shake', 2.4, 3.4, 17.74, -25, hp=300, lp=5000, fi=.35, fo=.5)
# ---- the worlds: every one breathes in before we are there and lingers after
add('orchid', 'worlds', 'unroll', .9, 2.9, 44.2, -23, p=-7, fi=.4, fo=.9, room='sky', send=-8); add('air', 'worlds', 'feathers', .1, 2.7, 44.5, -28, fi=.6, fo=.9, hp=200, pan=(-.6, .6))
def world(gate, f, a, z, l, **o): add('air', 'worlds', f, a, z, m(gate) - .3, l, fi=.45, fo=.8, **o)
world(79, 'ocean', .3, 2.8, -23, pan=(.4, -.4)); add('calls', 'worlds', 'call1', 0, 1.6, m(80), -23, pan=-.5, fi=.05, fo=.5, room='sky', send=-6)
world(82, 'reef', .2, 2.7, -25, hp=90, pan=(-.5, .3)); world(82, 'under', 5.2, 7.4, -27, hp=150); add('calls', 'worlds', 'child', 1.4, 2.4, m(83), -24, pan=.5, p=1, fi=.04, fo=.4, room='sky', send=-5)
world(85, 'glass', .1, 2.6, -25, hp=800, pan=(-.3, .4)); add('calls', 'worlds', 'call2', .02, 1.2, m(86), -24, pan=.45, fi=.05, fo=.5, room='sky', send=-6)
world(88, 'flock', 1.4, 3.4, -24, pan=(-.7, .3)); world(88, 'feathers', .2, 2.0, -28, hp=200, pan=(.5, -.5))
world(90, 'ocean', .9, 2.8, -26, p=4, hp=300, pan=(.6, -.3)); add('calls', 'worlds', 'call3', .4, 1.6, m(91), -25, hp=350, pan=-.4, fi=.05, fo=.5, room='sky', send=-6)
world(92, 'glass', 1.2, 3.1, -25, hp=600, p=-4, pan=(.4, -.2))
world(94, 'feathers', .4, 2.3, -26, p=2, hp=300, pan=(-.5, .5)); add('calls', 'worlds', 'child', .5, 1.5, m(94.5), -25, pan=.35, p=1.5, fi=.05, fo=.4, room='sky', send=-5)
for g, ns in GATES.items():
    for j, n in enumerate(ns): pan_note('gates', 'worlds', n, m(g + (j - 3) / 4), (-27, -25.5, -24, -21.5)[j], (-.5, -.2, .15, .35)[j] * (1 if g % 2 else -1), 1.2 if j < 3 else 2.4)
