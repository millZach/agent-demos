"""The sounds of the long film: 107.367 s, 46 bars. Built from cues2.py (same table format, read the head of cues.py). Every sound that belongs to a picture moves with ../src/film.py (new_s); what is stretched or new is written out below.
Beats counted from 0: m(48) drop 1, m(68) time, m(78) the bud rises, m(88) the flower is open, gates 92 to 128, the gold 133, m(136) the great eye wide open, m(152) drop 2, m(160) the room opens."""
import math, os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')); import film, cues2 as old
m = old.m; new = film.new_s; pan_note = old.pan_note; STARS = old.STARS; C = []
def add(name, part, f, a, z, t, l, **o): C.append((name, part, f, a, z, t, l, o))
def bed(name, part, f, a, z, t0, t1, l, over=1.2, p=0, pan=0, fin=None, fout=None, **o):
    """a long sound: the same recording laid as often as needed between t0 and t1, every piece crossing over into the next, each a little different in pitch and side"""
    d = lambda q: (z - a) / 2 ** (q / 12); D = d(p + .7); n = 1 if t1 - t0 <= D else math.ceil((t1 - t0 - over) / (D - over)); L = min(D, t1 - t0); step = (t1 - t0 - L) / max(1, n - 1)
    for j in range(n):
        q = p + (0, -.7, .7)[j % 3]; r = 2 ** (q / 12); s = min(a + L * r, z); x = min(over, .45 * L); add(name, part, f, a, s, t0 + j * step, l, p=q, fi=x if j or fin is None else fin, fo=x if j < n - 1 or fout is None else fout, pan=pan if n == 1 or not isinstance(pan, tuple) else pan if j % 2 == 0 else pan[::-1], **o)
# ---- everything that only moves
NEWT = {('wood', 'grow'): (13.72, -3), ('cloth', 17.74): (18.24, 0), ('laughter', 'laughs'): (93.2, 0), ('hand', 72.45): (100.33, 0), ('hand', 72.34): (100.2, 0), ('hand', 72.51): (100.39, 0), ('man', 'man'): (None, -3), ('clapping', 'claps'): (94.0, 0), ('wingstorm', 65.6): (93.43, 0), ('ages', 'baby'): (42.5, 0), ('ages', 'child'): (44.0, 0)}      # (name, recording or time in cues2): new time, dB
GONE = {'air', 'calls', 'gates', 'orchid', 'laststar', 'flower', 'bigwings', 'flock', 'whale', 'eyelid', 'under', 'heart', 'pour'}
for name, part, f, a, z, t, l, o in old.C:
    if name in GONE or (name == 'rush' and t > 60): continue
    o = dict(o); 
    if o.get('ride') and t > 36: o['ride'] = [(new(q), g) for q, g in o['ride']]
    if name == 'river' and t > 60: o['ride'] = [(95.3, -4), (101, 0), (104.5, 1), (106, 6), (107.4, 6)]
    if name == 'dawn': o['ride'] = [(96.6, -8), (99, -3), (102.5, 0), (105, 1), (106.2, 4), (107.4, 4)]
    n = NEWT.get((name, f)) or NEWT.get((name, round(t, 2))) or (None, 0)
    if name == 'rush': a, o = .44, {**o, 'fi': .35}      # the air comes up a quarter of a second sooner, still not before 28.03
    C.append((name, part, f, a, z, n[0] or new(t), l + n[1], o))
# the healer's gates: single handpan notes, as pan_note writes them into cues2
def note(name, part, n, t, l, pan=0, ring=2.6): k = len(old.C); pan_note(name, part, n, t, l, pan, ring); C.append(old.C.pop(k))
# ---- the butterfly rises from below beside us (29.20), wings wide open at 29.78, petals stream past until 31
add('bigwings', 'space', 'flap', .35, 1.72, 28.62, -20, p=-9, hp=40, lp=2600, pan=(-.8, .7), fi=.5, fo=.5, room='sky', send=-10); add('bigwings', 'space', 'feathers', .2, 1.9, 28.95, -26, p=-3, hp=200, pan=(-.8, .6), fi=.45, fo=.8, room='sky', send=-8)
for j, k in enumerate((70, 72, 74, 76, 78, 80, 82)): add('bigwings', 'space', 'flap', 1.42, 1.72, old.b(k) - .05, -25 - .3 * j, p=-15, hp=35, lp=1800, pan=(-.5, .5) if j % 2 else (.5, -.5), fi=.08, fo=.22, room='sky', send=-9)
for j, (t, pn) in enumerate(((29.0, -.6), (29.3, .5), (29.55, -.2), (29.85, .7), (30.2, -.5), (30.7, .2))): add('petals', 'space', 'leaves' if j % 2 else 'unroll', .3 + .8 * j if j % 2 else .5 + .4 * j, 1.0 + .8 * j if j % 2 else 1.2 + .4 * j, t, -29 - 1.0 * j, hp=500, p=2 - j % 3, pan=(pn, -pn * .3), fi=.18, fo=.4, room='sky', send=-8)
# ---- the last star opens slowly (36.4, full at 38) and we glide through its heart of light until 39.7: A on beat 62, D on 64, A on 66, all ringing on past 68
for t, n, pn, l in ((m(62), 57, -.3, -18), (m(64), 62, .3, -18), (m(66), 69, 0, -17)): note('laststar', 'space', n, t, l, pn, 4.6)      # beat 66: its heart opens, the first blue of the wings
bed('laststar', 'space', 'feathers', .1, 2.8, 36.3, 40.2, -27, p=-3, hp=300, pan=(-.4, .4), room='sky', send=-6); add('flower', 'space', 'unroll', .9, 2.9, 36.4, -26, p=-8, fi=1.2, fo=1.2, room='sky', send=-8); add('laststar', 'space', 'glass', .1, 3.4, 37.6, -39, hp=1500, p=-1, fi=1.2, fo=1.4, pan=(.4, -.4), room='sky', send=-5)
# ---- time: wings that leave a trail, the tree grows in one long movement, our own trail, the tower of flowers
bed('flock', 'time', 'flock', .3, 4.9, 40.3, 45.2, -23, p=-1, pan=(-.8, .8), room='sky', send=-10); add('tree', 'time', 'grow', .3, 3.0, 39.95, -21, p=-2, fi=.7, fo=1.0, room='sky', send=-12)
for t, a, z, l, pn in ((40.25, 1.0, 2.2, -24, -.3), (41.1, 42.9, 44.3, -26, .3)): add('tree', 'time', 'tree_bass', a, z, t, l, pan=pn, hp=95, fi=.12, fo=.5, room='sky', send=-9)
add('tower', 'time', 'unroll', 0, 1.9, 43.4, -26, p=-4, fi=.6, fo=.9, pan=(.3, -.3), room='sky', send=-8); add('whale', 'time', 'whale', .3, 3.8, 45.1, -26, pan=(.6, -.5), fi=.5, fo=1.8, room='sky', send=-5)
# ---- the lotus: a closed bud rises (45.5), then ring after ring of big soft petals, every one loudest where its ring moves fastest, each a little lighter than the one before
add('lotus', 'worlds', 'unroll', .9, 2.9, 45.4, -26, p=-12, fi=.9, fo=2.0, lp=3000, room='sky', send=-8); add('lotus', 'worlds', 'grow', 3.5, 6.2, 45.4, -27, p=-6, fi=1.2, fo=1.6, lp=900, room='sky', send=-10)
RINGS = ((46.59, 47.5, 48.7), (47.33, 48.2, 49.4), (48.05, 48.9, 50.0), (48.71, 49.5, 50.5), (49.36, 50.1, 50.9), (49.92, 50.55, 51.3), (50.63, 51.2, 51.9))      # worlds/bloom.py: loosens, moves fastest, lies open
PIECES = ((2.38, .34, 2.8), (.7, .34, 4.0), (.7, .34, 4.0), (.7, .46, 5.8), (.7, .94, .7), (1.54, 1.3, .7), (1.54, 1.18, .1))      # from tools/fit_rings.py: where in unroll, feathers and cloth_shake the swell peaks with the ring
for j, ((a, top, z), pc) in enumerate(zip(RINGS, PIECES)):
    pn = (-.5, .5, -.3, .35, -.2, .25, -.1)[j]
    for f, s0, p, lp, l, q, snd in (('unroll', pc[0], -9 + 1.2 * j, 2200 + 950 * j, -23.7 + .45 * j, 1, -7), ('feathers', pc[1], -5 + .8 * j, 9000, -28.5 + .45 * j, -1, -5), ('cloth_shake', pc[2], -8, 1800, -31.5, .6, -8)):
        add('lotus', 'worlds', f, s0, s0 + (z + .25 - a) * 2 ** (p / 12), a, l, p=p, lp=lp, hp=120, fi=top - a, fo=z + .25 - top, pan=(pn * q, -pn * q) if q != .6 else pn * q, room='sky', send=snd)
# from 47.9 the first world shines through the petals: its sea, very quiet, nearer with every ring
bed('throughpetals', 'worlds', 'ocean', .3, 3.3, 47.9, 54.0, -28, p=-1, lp=3500, pan=(.3, -.3), ride=[(47.9, -13), (49.5, -9), (51.4, 0), (53.0, 0), (54, -3)], fin=.8, fout=.8, room='sky', send=-6); add('throughpetals', 'worlds', 'call1', 0, 1.6, 49.7, -39, pan=.35, lp=2500, fi=.3, fo=.7, room='sky', send=2)
add('lotus', 'worlds', 'sparkle', 1.2, 1.8, 50.95, -33, hp=900, fi=.1, fo=.4, pan=.3, room='sky', send=-4); add('lotus', 'worlds', 'sparkle', 3.45, 4.1, 51.4, -32, hp=700, fi=.08, fo=.5, pan=-.3, room='sky', send=-4); bed('air', 'worlds', 'feathers', .1, 2.8, 51.0, 54.1, -28, p=-2, hp=200, pan=(-.6, .6))
# ---- seven worlds, six beats each: the new sound enters 300 ms before its beat, the old one lingers 400 ms after it; people in the middle two beats
def world(g, f, a, z, l, **o): bed('air', 'worlds', f, a, z, m(g) - .3, m(g + 6 if g < 128 else 133) + .4, l, fin=.45, fout=.7, **o)
def call(b, f, a, z, l, pn, **o): add('calls', 'worlds', f, a, z, m(b), l, pan=pn, **{**dict(fi=.05, fo=.5, room='sky', send=-6), **o})
world(92, 'ocean', .3, 3.3, -23, pan=(.4, -.4)); call(94, 'call1', 0, 1.6, -23, -.5); call(95.2, 'call1', 0, 1.6, -28, .6, p=-2, send=-3)                       # sea and clouds
world(98, 'reef', .2, 3.3, -25, hp=90, pan=(-.5, .3)); world(98, 'under', 5.0, 8.8, -28, hp=150); call(100, 'child', 1.4, 2.4, -24, .5, p=1); call(101.2, 'child', .5, 1.4, -28, -.5, p=2, send=-3)      # coral town
world(104, 'glass', .1, 3.3, -25, hp=800, pan=(-.3, .4)); call(106, 'call2', .02, 1.6, -24, .45); call(107.2, 'call2', .02, 1.2, -29, -.5, p=3, send=-3)       # glass forest
world(110, 'flock', .8, 4.8, -24, pan=(-.7, .3)); world(110, 'feathers', .2, 2.8, -29, hp=200, pan=(.5, -.5)); call(112.2, 'call3', .4, 1.6, -28, .4, p=2, hp=350)      # feathers
world(116, 'ocean', .5, 3.3, -27, p=3, hp=300, pan=(.6, -.3)); call(118, 'call3', .4, 1.6, -25, -.4, hp=350); add('air', 'worlds', 'unroll', .4, 2.6, m(118), -29, p=-2, fi=.6, fo=.8, pan=(-.4, .4), room='sky', send=-6)      # rice terraces, lanterns
world(122, 'glass', .3, 3.3, -26, hp=600, p=-5, pan=(.4, -.2)); world(122, 'under', 0, 5, -29, hp=80)      # opal cave: drops with a long echo
for b, a, z, l, pn, p in ((123, .42, .62, -31, -.5, 2), (124.5, 1.95, 2.5, -30, .5, -2), (126, 3.45, 4.0, -31, -.2, 0), (127.2, .42, .62, -33, .6, 5)): add('drops', 'worlds', 'water_drops_1', a, z, m(b), l, p=p, pan=pn, fo=.08, room='sky', send=3)
world(128, 'feathers', .2, 2.8, -26, p=2, hp=300, pan=(-.5, .5)); call(129.8, 'child', .5, 1.5, -24, .35, p=1.5); call(130.6, 'call1', 0, 1.6, -27, -.5, p=1); call(131.3, 'child', 1.4, 2.4, -27, -.3, p=0)      # meadow of dandelions
GATES = {92: (62, 67, 71, 74), 98: (61, 64, 69, 73), 104: (60, 65, 69, 72), 110: (60, 64, 67, 72), 116: (62, 67, 71, 74), 122: (62, 65, 70, 74), 128: (60, 64, 67, 72), 133: (62, 66, 69, 74)}      # the chord of the world it leads into
for i, (g, ns) in enumerate(GATES.items()):
    for j, n in enumerate(ns): note('gates', 'worlds', n, m(g + (j - 3) / 4), (-27, -25.5, -24, -21.5)[j], (-.5, -.2, .15, .35)[j] * (1 if i % 2 else -1), 1.2 if j < 3 else 2.4 if g < 133 else 1.6)
    if g == 133: C[-4:] = [c[:7] + ({**c[7], 'send': -16},) for c in C[-4:]]      # its tails are over when the melody stands alone (136)
# ---- gold, the great eye opens (wide at 79.42), through its iris (82 to 84.5), our own face
add('eyelid', 'looking', 'unroll', .9, 2.1, 78.4, -28, p=-7, fi=.6, fo=1.0, room='sky', send=-6); bed('under', 'looking', 'under', 0, 8.8, 77.9, 93.9, -27.5, over=2, hp=40); bed('under', 'looking', 'river', 2, 11.5, 78.2, 92.5, -30, over=2, lp=420)
add('iris', 'looking', 'feathers', .1, 2.8, 81.8, -30, p=-4, hp=250, fi=1.2, fo=1.4, pan=(-.3, .3), room='sky', send=-4)
for k in (143, 146, 149): add('heart', 'looking', 'heart', .15, .62, m(k), -26, hp=28, lp=600, fo=.2); add('heart', 'looking', 'heart', .15, .62, m(k) + .33, -30, p=2, hp=28, lp=600, fo=.2)
# ---- golden light rises over our eyes (89.2), we sink in it, beside the beating heart (90 to 92), an eye of gold opens (92 to 93.4), the room (93.5 to 94.6)
bed('pour', 'home', 'pour', 0, 2.4, 88.5, 92.0, -19.5, over=1.3, p=-7, fin=.5, lp=4200, pan=(-.2, .2)); bed('under', 'home', 'under', .5, 6.5, 89.0, 93.6, -26, over=1.2, p=-3, hp=35, lp=2500)
for k, l in ((90.3, -16), (91.1, -16.5)): add('heart', 'home', 'heart', .15, .62, k, l, p=-3, hp=25, lp=900, fo=.2); add('heart', 'home', 'heart', .15, .62, k + .35, l - 4, p=-1, hp=25, lp=900, fo=.2)
add('rush', 'home', 'rush', .25, 3.4, 92.0, -21, p=-6, fi=1.1, fo=1.8, lp=6000, room='sky', send=-12)
