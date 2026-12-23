"""Every sound under the music, on film time (seconds). Change numbers here, run mix.py, done.
name: change its time without touching the table with  python mix.py A --shift name=+0.2   (a name moves all rows that carry it; so does a film part: room blue bloom third space time worlds looking home sunrise)
Row: (name, part, file, from, to, film time, loudness, options). loudness = its loudest .4 s in LUFS. options: pan (number or start,end), hp, lp (Hz), p (semitones), fi / fo (fade s), room 'house' | 'sky' + send dB, hit (s: starts hard and dies away), snap (its attack lands on the time), ride [(film time, dB) ...]"""
B = 60 / 137; BAR = 4 * B
b = lambda k: k * B
C = []
def add(name, part, f, a, z, t, l, **o): C.append((name, part, f, a, z, t, l, o))
# ---- the place, evening
add('river', 'room', 'river', 0, 16, 0, -34, loop=27.6, fi=.05, ride=[(0, 0), (14, -2), (21, -8), (27, -14)])
add('insects', 'room', 'insects', 0, 15, 0, -36, loop=27.6, fi=.05, ride=[(0, 0), (12, 0), (21, -8), (27, -16)])
add('birds', 'room', 'dusk_birds', .3, 8.9, 0, -30, fi=.05, fo=1.5); add('birds', 'blue', 'dusk_birds', 1.5, 8.9, 8.2, -37, fi=1, fo=2, pan=.4)
# ---- the dry leaf bundle: on every beat, a lighter answer on the half
SH = [(.13, .42), (.36, .62), (.62, .86), (.95, 1.2)]
for k in list(range(0, 32)) + list(range(144, 152)):
    q = SH[(k * 5) % 4]; far = -4 if 5.0 / B < k < 144 else -5 if k >= 144 else 0
    add('leafbundle', 'room' if k < 16 else 'blue' if k < 32 else 'sunrise', 'shake', q[0], q[1], b(k), -28 + far + (1.5 if k % 4 == 0 else 0), pan=.08, hp=500, fi=.004, hit=.085, p=(0, -1, 1, 0, -2)[k % 5], room='house', send=-14)
    if k % 2 and k < 144: add('leafbundle', 'room' if k < 16 else 'blue', 'shake', q[0] + .05, q[1], b(k + .5), -35 + far, pan=.08, hp=700, fi=.004, hit=.05, p=2)
# ---- we drink
add('cloth', 'room', 'cloth_shake', 4.32, 5.0, .95, -39, lp=2500, fi=.15, fo=.3); add('breath', 'room', 'breath', .55, 1.35, .35, -36, hp=300, fi=.1, fo=.2)
add('sip', 'room', 'animal_drinks', .55, .95, 1.62, -36, hp=300, fi=.03, fo=.15); add('swallow', 'room', 'swallow', .82, 1.25, 1.98, -27, fi=.01, fo=.12); add('swallow', 'room', 'swallow', .82, 1.25, 2.50, -30, p=-1.5, fi=.01, fo=.12)
add('cup', 'room', 'water_drops_1', .42, .62, 2.96, -38, p=5, fo=.1); add('breath', 'room', 'breath', 2.2, 3.7, 3.12, -30, hp=300, fi=.12, fo=.5); add('cloth', 'room', 'cloth_shake', 2.5, 3.2, 2.98, -38, lp=2500, fi=.1, fo=.3)
add('cloth', 'room', 'leather', 1.0, 1.6, 4.0, -42, pan=.6, lp=3000, fi=.1, fo=.2)
# ---- the morpho
add('morpho', 'room', 'flap', .35, 1.75, 5.35, -25, pan=(.95, -.1), hp=130, fi=.35, fo=.06); add('morpho', 'room', 'flap', 1.95, 2.12, 6.72, -31, pan=0, hp=150, fo=.08); add('morpho', 'blue', 'flap', 1.5, 1.72, b(16) - .03, -25, p=-3, hp=90, fo=.12, room='house', send=-10)
for k, l in ((20, -32), (24, -33), (28, -33)): add('morpho', 'blue', 'flap', 1.5, 1.7, b(k), l, p=-2, hp=120, fo=.1)
add('jewels', 'blue', 'glass', .1, 3.4, 9.0, -37, hp=2500, fi=1, fo=1.2, pan=(-.5, .4), room='house', send=-6); add('jewels', 'blue', 'glass', .3, 3.4, 11.4, -35, hp=2500, p=-3, fi=1, fo=1.2, pan=(.6, -.3), room='house', send=-6)
add('breath', 'blue', 'breath', 5.0, 6.1, 7.35, -35, hp=300, fi=.1, fo=.4)
# ---- posts become trees, orchids open
add('wood', 'bloom', 'grow', .1, 7.4, 14.0, -23, fi=.2, fo=1.2, ride=[(14, -3), (18, 0), (21, -2)], room='house', send=-12)
for t, a, z, l, pn in ((14.02, 1.0, 2.2, -23, -.5), (15.9, 3.1, 3.9, -26, .5), (17.6, 6.0, 7.0, -27, -.2), (19.3, 42.9, 44.3, -25, .3)): add('wood', 'bloom', 'tree_bass', a, z, t, l, pan=pn, hp=95, fi=.04, fo=.4, room='house', send=-10)
for t, a, z, pn, p in ((14.5, .9, 2.0, .5, 0), (16.2, 1.7, 2.8, -.5, -2), (18.0, .3, 1.6, .2, 2), (19.8, 2.3, 3.3, -.3, -1)): add('leaves', 'bloom', 'unroll', a, z, t, -26, pan=pn, p=p, fi=.15, fo=.4, room='house', send=-14)
for j, k in enumerate((32, 34, 35, 36, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47)): add('orchids', 'bloom', 'pops', (.14, .92, 2.76)[j % 3], (.14, .92, 2.76)[j % 3] + .16, b(k), -27 + (1.5 if k % 4 == 0 else 0), pan=(-.6, .5, -.2, .7, .1)[j % 5], p=(0, 3, -2, 5, 1, -4)[j % 6], lp=5000, fo=.09, room='house', send=-9, snap=1)
# ---- the wheel of rafters
add('rafters', 'third', 'wheel', .3, 7.6, 20.3, -20, fi=.8, fo=.05, ride=[(20.3, -7), (24, -2), (27.5, 2)], room='house', send=-12); add('rafters', 'third', 'wheel', 1.6, 6.0, 23.6, -23, p=5, fi=1.5, fo=.05, ride=[(23.6, -6), (27.5, 2)], pan=(-.4, .4))
add('morpho', 'third', 'flap', .3, 2.3, 21.95, -22, hp=120, pan=(-.5, 0), fi=1.2, fo=.06, ride=[(21.95, -6), (23.9, 1)]); add('morpho', 'third', 'flap', 1.95, 2.12, 24.06, -27, hp=120, fo=.08)
# ---- the drop: the roof opens
add('rush', 'space', 'rush', 1.02, 3.9, 28.03, -16.5, fi=.006, fo=1.2, room='sky', send=-12)
for k in range(10, 34, 2): add("bigwings", 'space', 'flap', 1.42, 1.72, b(56 + k) - .05, -24, p=-15, hp=35, lp=1800, pan=(-.5, .5) if k % 4 else (.5, -.5), fi=.06, fo=.2, room='sky', send=-10)
NOTES = (74, 78, 81, 83, 86, 81, 86, 90, 93)      # D major, the key of all three versions here
for j, n in enumerate(NOTES):
    k = 71 + j; add('stars', 'space', 'bell', 0, 2.9, b(k), -20, tune=n, pan=(-.7, -.4, -.1, .2, .5, .7, .3, -.2, 0)[j], hp=300, fo=1.2, room='sky', send=-5, snap=1); add('stars', 'space', 'sparkle', (.3, 1.2, 2.0, 3.45, 3.9)[j % 5], (.3, 1.2, 2.0, 3.45, 3.9)[j % 5] + .55, b(k) + .02, -27, pan=(-.7, -.4, -.1, .2, .5, .7, .3, -.2, 0)[j], hp=500, fi=.02, fo=.3, room='sky', send=-8)
add('flower', 'time', 'unroll', .9, 2.9, 34.75, -24, p=-5, fi=.25, fo=.8, room='sky', send=-8)
# ---- time: every life
add('flock', 'time', 'flock', .3, 4.9, 36.4, -22, pan=(-.9, .8), fi=.8, fo=1.2, room='sky', send=-12); add('ages', 'time', 'baby', 0, 2.1, 37.75, -19, pan=-.45, fo=.2, room='sky', send=-10); add('ages', 'time', 'child', .5, 2.3, 38.95, -19, pan=(-.1, .5), fi=.03, fo=.2, room='sky', send=-10)
add('whale', 'time', 'whale', .3, 3.8, 39.9, -23, pan=(.6, -.5), fi=.3, fo=1.2, room='sky', send=-6)
# ---- worlds: one a bar, then one a beat
add('orchid', 'worlds', 'unroll', .9, 2.9, 41.85, -22, p=-7, fi=.2, fo=.8, room='sky', send=-8); add('air', 'worlds', 'feathers', .1, 1.9, b(96), -27, fi=.3, fo=.6, hp=200, pan=(-.6, .6))
add('air', 'worlds', 'ocean', .6, 2.6, b(100), -21, fi=.12, fo=.5, pan=(.4, -.4)); add('calls', 'worlds', 'call1', 0, 1.6, b(101), -21, pan=-.5, fo=.3, room='sky', send=-8)
add('air', 'worlds', 'reef', .2, 2.0, b(104), -24, fi=.12, fo=.4, hp=90, pan=(-.5, .3)); add('air', 'worlds', 'under', 5.2, 6.9, b(104), -26, hp=150, fi=.1, fo=.4); add('calls', 'worlds', 'child', 1.4, 2.4, b(105), -23, pan=.5, p=1, fo=.2, room='sky', send=-6)
add('air', 'worlds', 'glass', .5, 1.3, b(108), -22, hp=800, fi=.03, fo=.3, pan=.3); add('calls', 'worlds', 'call2', .02, .8, b(108.5), -23, pan=.55, fo=.4, room='sky', send=-8)
add('air', 'worlds', 'flock', 2.0, 2.6, b(109), -21, fi=.06, fo=.25, pan=(-.7, .2)); add('air', 'worlds', 'ocean', .9, 1.5, b(110), -21, fi=.05, fo=.25, p=3, pan=(.6, -.2)); add('calls', 'worlds', 'call3', .55, 1.5, b(110), -24, hp=350, pan=-.4, fo=.3, room='sky', send=-7); add('air', 'worlds', 'glass', 1.6, 2.4, b(111), -21, hp=800, p=4, fi=.03, fo=.4, pan=-.3)
# ---- the great eye, the cup from inside
add('under', 'looking', 'under', 0, 8.6, 49.1, -33, hp=40, fi=1, fo=1.2); add('under', 'looking', 'river', 2, 9.4, 49.1, -36, lp=420, fi=1.2, fo=1)
for k in range(29, 32): add('heart', 'looking', 'heart', .15, .62, k * BAR, -26, hp=28, lp=600, fo=.2); add('heart', 'looking', 'heart', .15, .62, k * BAR + .33, -30, p=2, hp=28, lp=600, fo=.2)
add('ripples', 'looking', 'water_drops_1', 1.95, 2.5, 52.9, -33, p=-4, fo=.3, room='sky', send=-4); add('ripples', 'looking', 'water_drops_1', 3.45, 4.0, 54.7, -34, p=-6, pan=.3, fo=.3, room='sky', send=-4)
# ---- drunk, down into ourselves
add('gulp', 'home', 'gulp', 0, .62, 56.62, -15, p=-3, fo=.15, room='sky', send=-14); add('pour', 'home', 'pour', .1, 1.9, 56.78, -16.5, fi=.12, fo=.25, p=-2, pan=(-.2, .2)); add('heart', 'home', 'heart', .15, .62, b(130.5), -17, p=-3, hp=25, lp=900, fo=.2); add('heart', 'home', 'heart', .15, .62, b(131.3), -19, p=-2, hp=25, lp=900, fo=.2); add('rush', 'home', 'rush', .35, 3.4, 57.72, -18, p=-2, fi=.4, fo=1.2)
# ---- out into the room
add('wingstorm', 'home', 'storm', .3, 5.0, 58.35, -19.5, fi=.05, fo=2, pan=(0, .3), room='house', send=-14); add('wingstorm', 'home', 'storm', .8, 5.0, 59.6, -23, p=4, fi=.6, fo=2, pan=(-.7, -.2)); add('wingstorm', 'home', 'flap', .3, 2.3, 60.4, -25, pan=(.9, -.6), fi=.3, fo=.5); add('wingstorm', 'home', 'flap', .3, 2.3, 61.7, -26, p=2, pan=(-.9, .4), fi=.3, fo=.6)
add('laughter', 'home', 'laughs', .35, 7.6, 58.5, -17, fi=.08, fo=1.2, room='house', send=-14); add('clapping', 'home', 'claps', .45, 4.9, 59.05, -20.5, fi=.15, fo=1.2, pan=(-.3, .2), room='house', send=-12)
# ---- sunrise
add('river', 'sunrise', 'river', 3, 15.9, 60.5, -32, fi=3.5, fo=.8, ride=[(60.5, -4), (66, 0), (70, 1)]); add('dawn', 'sunrise', 'dawn', 6.0, 14.6, 61.6, -23, fi=2.5, fo=.9, ride=[(61.6, -8), (64, -3), (67.5, 0), (70, 1)])
add('hand', 'sunrise', 'squeeze', .1, .75, 65.36, -23, fi=.01, fo=.3); add('hand', 'sunrise', 'leather', 3.35, 3.8, 65.42, -31, pan=.3, fi=.03, fo=.2); add('hand', 'sunrise', 'cloth_shake', 6.1, 6.7, 65.25, -34, pan=.5, lp=3000, fi=.1, fo=.3)
add('man', 'sunrise', 'man', .3, 2.05, 65.55, -18, pan=.45, fi=.02, fo=.2, room='house', send=-15); add('morpho', 'sunrise', 'flap', .55, 2.45, 67.12, -23, hp=130, pan=(0, .95), fi=.03, fo=1.3, room='house', send=-14); add('breath', 'sunrise', 'breath', .55, 1.35, 68.3, -35, hp=300, fi=.1, fo=.3)
