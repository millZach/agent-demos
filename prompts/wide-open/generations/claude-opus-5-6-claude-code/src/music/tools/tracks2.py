"""The slower, instrumental versions, 102.75 BPM, 34 bars, 79.333 s. python tools/tracks2.py D|E|F ...   writes D.wav and beats_D.json
D handpan, E strings, F both. Everything is cut from recorded takes, bar by bar: D1 (handpan) and E1 (kora, harp, bowed strings) made for this film; drums and bass from three takes made for Endless Worlds.
put(): film bar, take, bar in the take, bars. Options: p semitones, l loudness (LUFS), hp / lp Hz, pan_, ride (dB start, dB end), fin / fout beats, delay beats, src bars taken from the take (default = bars), part 'perc' / 'harm', rel seconds the notes ring on past the last bar, bus 't' (notes, breathe with the kick) or 'd' (drums)."""
import json, os, sys, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from dsp import *
BEAT = 60 / 102.75; BAR = 4 * BEAT; N = 3808000; EW = os.path.join(HERE, '..', '..', 'endless-worlds', 'music')
FILE = dict(D1=os.path.join(HERE, 'takes', 'D1.mp3'), E1=os.path.join(HERE, 'takes', 'E1.mp3'), K=os.path.join(EW, 'B.mp3'), G=os.path.join(EW, 'B3.mp3'), H=os.path.join(EW, 'B4.mp3'))
D1 = [.036, .032, .041, .057, .038, .050, .030, .030, .030, -.002, .010, .050, .055, .020, .028, .046, .050, .048, .050, -.009, -.048, -.067, -.083, -.087, -.112, -.146, -.175, -.215]      # where the player really is, against 102.75
def src(k, b):
    if k == 'D1': return b * BAR + float(np.interp(b, np.arange(len(D1)), D1))
    if k == 'E1': return b * 240 / 103 + float(np.interp(b, [0, 19, 24, 27], [.020, .019, .014, .013]))
    return b * 240 / 128 + .020
HOW = dict(t='formant=shifted:pitchq=quality:channels=together', d='formant=shifted:pitchq=quality:channels=together:detector=percussive')
def piece(k, b, n, p, S, part, bus, pad=.9):
    x = split(FILE[k], part) if part else load(FILE[k]); a, z = src(k, b), src(k, b + S); tempo = (z - a) / (n * BAR); i, j = int(round((a - pad) * SR)), int(round((z + pad) * SR)); s = x[max(i, 0):min(j, len(x))]; s = np.pad(s, ((max(0, -i), max(0, j - len(x))), (0, 0))); return bend(s, tempo, p, HOW[bus]), pad / tempo
class Song:
    def __init__(s): s.t = np.zeros((N + 8 * SR, 2)); s.d = np.zeros_like(s.t)
    def add(s, bus, x, o):
        y = getattr(s, bus); i = max(0, -o); m = min(len(x), len(y) - o); y[o + i:o + m] += x[i:m]
    def put(s, at, k, b, n, p=0, l=-20, hp=None, lp=None, pan_=0, ride=None, fin=None, fout=None, delay=0., S=None, part=None, bus='t', rel=None):
        x, z = piece(k, b, n, p, S or n, part, bus, .9 if (rel or 0) < .75 else rel + .4); z = int(round(z * SR)); T = lambda f: (lambda t: f(at + (t - z / SR) / BAR)) if callable(f) else f; x = moving(x, T(hp), T(lp)); L = int(round(n * BAR * SR)); g = 10 ** ((l - lufs(x[z:z + L])) / 20); q = np.arange(len(x)); c = int(.004 * SR); a = int(.012 * SR); R = 0 if rel is None else int(rel * SR)
        e = np.clip((q - z + a) / (a - c), 0, 1) * (np.interp(q, [z + L - a, z + L - c], [1, 0]) if not R else np.interp(q, z + L - a + np.linspace(0, R, 30), np.cos(np.linspace(0, np.pi / 2, 30)) ** 2))
        if fin: e *= np.clip((q - z + a) / (fin * BEAT * SR), 0, 1) ** 1.5
        if fout: e *= np.clip((z + L + R - c - q) / (fout * BEAT * SR), 0, 1) ** 1.5
        if ride: e *= 10 ** (np.interp(q, np.linspace(z, z + L, len(ride)), ride) / 20)
        s.add(bus, pan(x * e[:, None] * g, pan_), int(round((at * BAR + delay * BEAT + (.008 if bus == 'd' else 0)) * SR)) - z)
    def pad(s, at, n, a, z, p=0, l=-24, lp=2500, hp=60, fin=1.5, fout=1.5, ride=None):
        """one held chord: a ringing chord of the strings, drawn out to the length wanted"""
        x = load(FILE['E1'])[int(a * SR):int(z * SR)]; L = n * BAR + .2; e = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(9600) / 9600, 'same') + 1e-9); x = x * (e.max() / np.maximum(e, e.max() / 30))[:, None]      # the ring is held level
        x = bend(x, (z - a) / L, p, 'formant=shifted:pitchq=quality:channels=together:transients=smooth:window=long')[:int(L * SR)]; x = moving(x, hp, lp); q = np.arange(len(x)) / SR / BEAT; w = np.clip(q / fin, 0, 1) * np.clip((n * 4 - q) / fout, 0, 1); w = np.sin(np.pi / 2 * w) ** 2 * (10 ** (np.interp(q, np.linspace(0, n * 4, len(ride)), ride) / 20) if ride else 1); s.add('t', x * (w * 10 ** ((l - lufs(x)) / 20))[:, None], int(round(at * BAR * SR)))
    def echo(s, a, z, beats, g, hp=400, times=2, tail=None, only=None):
        x = s.t[int(a * BAR * SR):int(z * BAR * SR)].copy(); f = int(.01 * SR); x[:f] *= np.linspace(0, 1, f)[:, None]; r = int(.4 * SR); x[-r:] *= np.cos(np.linspace(0, np.pi / 2, r))[:, None] ** 2; x = moving(x, hp, 5000)
        for q in range(times):
            o = int(round((a * 4 + (q + 1) * beats) * BEAT * SR)); y = pan(x, .6 * (-1) ** q) * 10 ** ((g - 4 * q) / 20); m = min(len(y), (int(tail * BAR * SR) if tail else len(s.t)) - o); y = y[:m].copy(); y[-f:] *= np.linspace(1, 0, f)[:, None]; s.add('t', y, o)
climb = lambda a, z, lo, hi: (lambda b: lo * (hi / lo) ** np.clip((b - a) / (z - a), 0, 1))
def groove(s, at, n, v=0., p=0, b=17, hands=0, shaker=0):
    """soft round kick on every beat with the deep rolling bass; frame and hand drums; shakers"""
    s.put(at, 'G', b, n, p=p, l=-13.2 + v, lp=150, bus='d')
    if hands is not None: s.put(at, 'H', at % 3, n, p=2, l=-19.5 + v + hands, hp=170, bus='d')
    if shaker is not None: s.put(at, 'G', b, n, l=-27 + v + shaker, hp=5000, part='perc', bus='d', pan_=.15)
def land(s, at):      # after a groove: one last soft beat that dies away, no hard stop
    s.put(at, 'G', 17, .5, l=-15.5, lp=140, bus='d', fout=1.8); s.put(at, 'H', at % 3, 1, p=2, l=-24, hp=170, bus='d', fout=4)
def under(s):      # what all three share: pulse and bass in the blue, drums in the bloom, the build
    s.put(3, 'G', 17, 3, l=-24, lp=climb(3, 6, 85, 130), bus='d', fin=2)
    s.put(6, 'G', 17, 3, l=-19.5, lp=135, bus='d', ride=(-1, 1)); s.put(6, 'H', 0, 1, p=2, l=-24, hp=150, lp=900, bus='d'); s.put(7, 'H', 1, 2, p=2, l=-22, hp=150, bus='d', ride=(0, 1.5)); s.put(8, 'G', 18, 1, l=-29, hp=5000, part='perc', bus='d', pan_=.15)
    s.put(9, 'G', 18, 2, l=-19, lp=135, hp=climb(9, 11, 28, 110), bus='d'); s.put(9, 'H', 3, 2, p=2, l=-20.5, hp=climb(9, 11, 150, 260), bus='d', ride=(0, 1.5)); s.put(9, 'G', 19, 2.75, l=-28, hp=5000, part='perc', bus='d', pan_=.15, ride=(-1, 3)); s.put(11, 'H', 4, .75, S=1.5, p=2, l=-18, hp=260, bus='d', ride=(-3, 2))
def strings(s, at, b, n, l, rel=.6, **o): s.put(at, 'E1', b, n, l=l, rel=rel, **o)
# the bars of the film: 0 evening, 3 blue, 6 bloom, 9 build, 12 first drop (4 bars), 16 echo (3), 19 worlds (5), 24 alone (3), 27 second drop (3), 30 sunrise (4)
# the worlds: (film bar, bars, semitones from D). A new key at every gate, never more than five semitones from what was played: G, A, F, C, G, B flat, C, A and home to D
WORLDS = ((19, .75, 5), (19.75, .75, -5), (20.5, .75, 3), (21.25, .75, -2), (22, .5, 5), (22.5, .5, -4), (23, .5, -2), (23.5, .5, -5))
HP = lambda k: k - 3 if k > -3 else k + 9      # the same key on the handpan, by the shorter way
def pulse(s):      # drums of bars 12 to 18: wide first, shakers and more hands from 14, only kick and shaker at 16, everything at 17, only the kick at 18
    groove(s, 12, 2, shaker=None); groove(s, 14, 2, .2, b=19, hands=1.5, shaker=1.5); groove(s, 16, 1, .3, b=20, hands=None, shaker=1); groove(s, 17, 1, .3, b=21, hands=1.5, shaker=1.5); groove(s, 18, 1, 0, b=22, hands=None, shaker=None)
def ground(s):      # drums run through the worlds unbroken, only the bass changes key at the gates
    for q, (a, n, k) in enumerate(WORLDS):
        s.put(a, 'G', 18 + q % 3 + a % 1, n, p=k, l=-12.9, lp=150, bus='d')
    s.put(19, 'H', 1, 5, p=2, l=-18.8, hp=170, bus='d', ride=(-4, 1, 2)); s.put(20.5, 'G', 18.5, 3.5, l=-25.5, hp=5000, part='perc', bus='d', pan_=.15, ride=(-5, 1, 2))
PARTS = (0, 3, 6, 9, 12, 16, 19, 24, 27, 30, 34)
RIDE = ((0, 3), (3, 3), (6, 2), (9, .8), (12, 0), (23.9, 0), (24.1, 3), (26, 3), (27, 0), (29.9, 0), (30.2, 3), (34, 3))      # bars, dB: the quiet parts are lifted so that they carry on small loudspeakers
P = -3      # the handpan is tuned to D minor over F; three semitones lower the same notes are D major with a sixth and a seventh
def tune(s, at, l, **o): s.put(at, 'E1', 21, 1, l=l, rel=.6, **o); s.put(at + 1, 'E1', 19, 3, l=l, rel=.8, **o)      # four bars: home first, then the three bars of the tune
def alone(s, l):      # one warm chord for 24 to 27, and a gentle rise in its last bar
    land(s, 24); land(s, 30); s.pad(24, 3, 63.1, 65.4, -5, l, 1600, fin=1, ride=(0, 0, 3)); strings(s, 26, 19, 1, l + 1.5, hp=300, ride=(-16, -4, 3))
def D(s):
    v2 = lambda at, b, n, l, pn, d=.5, **o: s.put(at, 'D1', b, n, l=l, hp=o.pop('hp', 125), delay=d, pan_=pn, rel=.8, **o)      # the second handpan, in the gaps of the first
    s.put(.625, 'D1', 23, 2.375, l=-27, hp=125, ride=(0, 3), rel=1.); under(s)
    s.put(3, 'D1', 0, 3, p=P, l=-20, lp=climb(3, 6, 2500, 9000), ride=(-1.5, 1)); v2(5, 24, 1, -21, -.45)                                                              # 3 pattern, 5 a second handpan answers
    s.put(6, 'D1', 3, 2, p=P, l=-17.5, hp=70); s.put(7, 'D1', 3, 1, p=P + 12, l=-23, hp=500, pan_=.4, rel=.6, fin=1); s.pad(6, 3, 63.1, 65.4, -5, -27, 1500, fin=4)       # 6 hands, 7 an octave above
    s.put(8, 'D1', 5, 1, p=P, l=-21, hp=200, lp=3000); s.put(8, 'D1', 25, 1, l=-18.5, hp=125, rel=.8); strings(s, 8, 21, 1, -24, hp=200, lp=2600, fin=1)                    # 8 fewer notes: slow ones in front, a long string
    s.put(9, 'D1', 6, 2.75, p=P, l=-16.5, hp=climb(9, 11.75, 80, 330), ride=(-1, 1.5)); s.put(10, 'D1', 6, 1.75, p=P, l=-19, hp=330, delay=.25, pan_=-.4, ride=(-8, 3)); s.put(10.5, 'D1', 7.5, 1.25, p=P + 12, l=-23, hp=600, delay=.5, pan_=.4, ride=(-8, 4)); strings(s, 9, 16, 2.75, -20, hp=250, ride=(-14, 0, 5))
    pulse(s)
    s.put(12, 'D1', 10, 2, p=P, l=-15.5, hp=130); s.put(14, 'D1', 12, 2, p=P, l=-18, hp=130); s.put(16, 'D1', 14, 2, p=P, l=-20, hp=300, rel=.5); s.put(12, 'D1', 27, 1.5, p=P, l=-19, hp=160, fout=3); s.put(12, 'D1', 21, 1, p=P, l=-16, hp=190, rel=.5); s.put(13, 'D1', 19, 3, p=P, l=-15, hp=190, rel=.5); tune(s, 12, -20, hp=200, lp=3600)      # 12 the drop, wide
    s.put(14, 'D1', 20, 2, p=P + 12, l=-18.5, hp=600, pan_=.3, rel=.5); s.put(14, 'D1', 12, 2, p=P, l=-17.5, hp=300, delay=.75, pan_=-.5, rel=.4); strings(s, 14, 26, 2, -18.5, hp=250, fin=2, rel=.8)      # 14 octave, second handpan, longer strings, more hands
    s.put(16, 'D1', 19, 2, p=P, l=-15, hp=190, rel=.5); s.put(16.5, 'D1', 19, 1.5, p=P, l=-16.5, hp=300, pan_=-.6, rel=.5); s.put(17, 'D1', 19, 1, p=P + 12, l=-18.5, hp=600, pan_=.6, rel=.5); strings(s, 16, 19, 3, -19.5, hp=200, lp=3600)      # 16 the tune follows itself
    s.put(18, 'D1', 21, 1, p=P, l=-15, hp=150, rel=.6); v2(18, 24, 1, -17.5, .5); s.echo(16, 18.75, 1.5, -10, 500, 2, 19)      # 18 a breath: only the tune and its answer
    ground(s)
    for q, (a, n, k) in enumerate(WORLDS):
        h = HP(k); s.put(a, 'D1', 11 + q, n, p=h, l=-15.5, hp=150, rel=.35); s.put(a, 'D1', (19, 20, 21, 19, 21, 20, 19, 21)[q], n, p=h, l=-15.5, hp=220, rel=.6); strings(s, a, 21, n, -18.5 + .25 * q, p=k, hp=250, lp=5000, ride=(-1, 1), rel=.8)
        if q > 1: s.put(a, 'D1', 11 + q, n, p=h, l=-18.5, hp=350, delay=.75, pan_=(-.5, .5)[q % 2], rel=.3)
        if q > 3: strings(s, a, 26, n, -18, p=k, hp=300, pan_=.3, rel=.5)
    s.echo(23, 24, 1.5, -10, 500, 3); alone(s, -25); s.put(24, 'D1', 22, 3, l=-21.5, hp=125, rel=.8); s.put(26, 'D1', 8, 1, p=P, l=-24, hp=climb(26, 27, 900, 250), ride=(-18, -6, 2))
    groove(s, 27, 3, 1.5, hands=1, shaker=2); s.put(27, 'D1', 12, 3, p=P, l=-14, hp=130, rel=.6); s.put(27, 'D1', 19, 3, p=P, l=-14, hp=190, rel=.6); s.put(27, 'D1', 19, 3, p=P + 12, l=-20.5, hp=700, pan_=.25, rel=.6); s.put(27.5, 'D1', 19, 2.5, p=P + 12, l=-23, hp=800, pan_=-.6, rel=.6); strings(s, 27, 24, 3, -16.5, hp=180, rel=1.); strings(s, 27, 19, 3, -19, hp=220, lp=6000, rel=1.); s.put(27, 'D1', 27, 1.5, p=P, l=-17, hp=160, fout=3)
    s.echo(29, 30, 1.5, -10, 500, 4); s.pad(30, 4, 63.1, 65.4, -5, -26, 1400, fin=1, fout=7); s.put(30, 'D1', 23, 3, l=-21.5, hp=125, ride=(0, 0, -2), rel=2.2); s.put(30, 'E1', 21, 2, l=-29, hp=150, lp=1800, fin=2, fout=4)
def E(s):
    strings(s, 1, 21, 2, -26, hp=130, lp=1800, fin=1, ride=(-1, 1), rel=.8); under(s)
    s.put(3, 'E1', 0, 3, l=-20, lp=climb(3, 6, 2500, 9000), ride=(-1.5, 1), rel=.4); s.put(6, 'E1', 6, 2, l=-17.5, rel=.3); s.put(8, 'E1', 14, 1, l=-17.5, rel=.3); s.put(7, 'E1', 14, 2, p=12, l=-27, hp=700, pan_=.4, rel=.4, fin=2); strings(s, 6, 19, 3, -23, hp=150, lp=1400, fin=3)
    s.put(9, 'E1', 15, 2.75, l=-16.5, hp=climb(9, 11.75, 80, 330), ride=(-1, 1.5)); s.put(10, 'E1', 17, 1.75, l=-19, hp=330, delay=.25, pan_=-.4, ride=(-8, 3)); strings(s, 9, 19, 2.75, -19, hp=220, ride=(-11, 0, 5)); strings(s, 10, 19, 1.75, -22, p=12, hp=500, ride=(-12, 4), pan_=.3)
    pulse(s)
    for a, b, n in ((12, 14, 2), (14, 12, 2), (16, 3, 2), (18, 14, 1)): s.put(a, 'E1', b, n, l=-16.5, hp=130, rel=.3)
    tune(s, 12, -14, hp=170); tune(s, 12, -21, p=12, hp=500, pan_=.25); strings(s, 13, 24, 3, -20, hp=300)
    strings(s, 16, 19, 3, -13.7, hp=170); strings(s, 16.5, 19, 2.5, -18.5, hp=300, pan_=-.6); strings(s, 17, 19, 2, -20.5, p=12, hp=600, pan_=.6); s.echo(16, 18.5, 1.5, -10, 500, 2, 19)
    ground(s)
    for q, (a, n, k) in enumerate(WORLDS):
        s.put(a, 'E1', 14 + q % 2, n, p=k, l=-15.7, hp=150, rel=.35); strings(s, a, 21, n, -14, p=k, hp=220, ride=(-1, 1), rel=.8)
        if q > 1: strings(s, a, 26, n, -18, p=k, hp=250, pan_=(-.3, .3)[q % 2], rel=.5)
        if q > 3: s.put(a, 'E1', 14 + q % 2, n, p=k, l=-22, hp=500, delay=.75, pan_=(-.5, .5)[q % 2], rel=.3)
    s.echo(23, 24, 1.5, -10, 500, 3); alone(s, -25); strings(s, 24, 19, 3, -21, p=-12, hp=90, lp=2600, fin=1); s.put(26, 'E1', 12, 1, l=-23, hp=climb(26, 27, 900, 250), ride=(-18, -6, 2))
    groove(s, 27, 3, 1.5, hands=1, shaker=2); s.put(27, 'E1', 12, 2, l=-15.5, hp=130, rel=.3); s.put(29, 'E1', 14, 1, l=-15.5, hp=130, rel=.5); strings(s, 27, 24, 3, -14, hp=150, rel=1.); strings(s, 27, 19, 3, -13.5, hp=170, rel=1.); strings(s, 27, 19, 3, -18.5, p=12, hp=450, pan_=.25, rel=1.); strings(s, 27.5, 19, 2.5, -21, p=12, hp=700, pan_=-.6, rel=1.)
    s.echo(29, 30, 1.5, -10, 500, 4); s.pad(30, 4, 63.1, 65.4, -5, -26, 1400, fin=1, fout=7); strings(s, 30, 20, 3, -20.5, hp=100, lp=3000, fin=1, ride=(0, 0, 6), rel=2.2)
def F(s):
    s.put(.625, 'D1', 23, 2.375, l=-27, hp=125, ride=(0, 3), rel=1.); under(s)
    s.put(3, 'D1', 0, 3, p=P, l=-20, lp=climb(3, 6, 2500, 9000), ride=(-1.5, 1)); s.put(5, 'E1', 0, 1, l=-26, hp=250, ride=(-10, 0), pan_=.35); s.put(6, 'D1', 3, 3, p=P, l=-18.5, hp=70); s.put(6, 'E1', 6, 2, l=-21, hp=250, pan_=.35, rel=.3); s.put(8, 'E1', 14, 1, l=-21, hp=250, pan_=.35, rel=.3); strings(s, 6, 19, 3, -23, hp=150, lp=1400, fin=3)
    s.put(9, 'D1', 6, 2.75, p=P, l=-17, hp=climb(9, 11.75, 80, 330), ride=(-1, 1.5)); s.put(10, 'D1', 6, 1.75, p=P, l=-19.5, hp=330, delay=.25, pan_=-.4, ride=(-8, 3)); strings(s, 9, 19, 2.75, -18.5, hp=220, ride=(-11, 0, 5)); s.put(9, 'E1', 16, 2.75, l=-20, hp=300, pan_=.35)
    pulse(s); s.put(12, 'D1', 10, 7, p=P, l=-15.5, hp=130, rel=.5); s.put(12, 'D1', 27, 1.5, p=P, l=-20, hp=160, fout=3)
    tune(s, 12, -14.5, hp=180); tune(s, 12, -22, p=12, hp=500, pan_=.25); s.put(14, 'E1', 12, 2, l=-22, hp=350, pan_=.35, rel=.4)
    strings(s, 16, 19, 3, -14.2, hp=180); s.put(16, 'D1', 19, 3, p=P, l=-17.5, hp=220, rel=.5); strings(s, 16.5, 19, 2.5, -19, hp=300, pan_=-.6); s.put(17, 'D1', 19, 2, p=P + 12, l=-22, hp=600, pan_=.6, rel=.5); s.echo(16, 18.5, 1.5, -10, 500, 2, 19)
    ground(s)
    for q, (a, n, k) in enumerate(WORLDS):
        h = HP(k); s.put(a, 'D1', 11 + q, n, p=h, l=-15.5, hp=150, rel=.35); s.put(a, 'D1', (19, 20, 21, 19, 21, 20, 19, 21)[q], n, p=h, l=-17, hp=220, rel=.6); strings(s, a, 21, n, -14.5, p=k, hp=220, ride=(-1, 1), rel=.8)
        if q > 1: strings(s, a, 26, n, -19.5, p=k, hp=250, pan_=(-.3, .3)[q % 2], rel=.5)
        if q > 3: s.put(a, 'D1', 11 + q, n, p=h, l=-22, hp=400, delay=.75, pan_=(-.5, .5)[q % 2], rel=.3)
    s.echo(23, 24, 1.5, -10, 500, 3); alone(s, -25.5); s.put(24, 'D1', 22, 3, l=-22, hp=125, rel=.8); strings(s, 25, 20, 2, -25, p=-12, hp=90, lp=2200, fin=3); s.put(26, 'D1', 8, 1, p=P, l=-24, hp=climb(26, 27, 900, 250), ride=(-18, -6, 2))
    groove(s, 27, 3, 1.5, hands=1, shaker=2); s.put(27, 'D1', 12, 3, p=P, l=-15, hp=130, rel=.6); s.put(27, 'D1', 19, 3, p=P + 12, l=-21, hp=700, pan_=-.3, rel=.6); strings(s, 27, 24, 3, -14.5, hp=160, rel=1.); strings(s, 27, 19, 3, -14, hp=180, rel=1.); strings(s, 27, 19, 3, -19, p=12, hp=450, pan_=.25, rel=1.); s.put(27, 'D1', 27, 1.5, p=P, l=-17.5, hp=160, fout=3)
    s.echo(29, 30, 1.5, -10, 500, 4); s.pad(30, 4, 63.1, 65.4, -5, -26, 1400, fin=1, fout=7); strings(s, 30, 20, 2, -24, hp=120, lp=2200, fin=1, fout=3); s.put(30, 'D1', 23, 3, l=-21.5, hp=125, ride=(0, 0, -2), rel=2.2); s.put(30, 'E1', 21, 2, l=-29, hp=150, lp=1800, fin=2, fout=4)
def breathe(x, depth=3.):      # in both drops the notes lean back a little on every kick
    t = np.arange(len(x)) / SR; b = t / BEAT; q = b % 1; on = ((b > 48) & (b < 96)) | ((b > 108) & (b < 120)); return x * 10 ** (-depth * on * np.exp(-q / .16) * np.clip(q / .02, 0, 1) / 20)[:, None]
def facts(v, x):
    n = N // 4760; e = lambda y: np.convolve(np.pad((y ** 2).mean(1).reshape(4760, n).mean(1), 1, 'edge'), [.25, .5, .25], 'valid'); q = {k: 10 * np.log10(e(z) + 1e-9) for k, z in (('all', x), ('low', moving(x, lp=140)), ('mid', moving(x, 250, 3500)), ('high', moving(x, hp=5000)))}; r = lambda a: [round(u, 4) for u in a]
    json.dump(dict(version=v, bpm=102.75, beat=BEAT, bar=BAR, fps=60, beats=r([k * BEAT for k in range(136)]), bars=r([k * BAR for k in range(34)]), drops=r([12 * BAR, 27 * BAR]), silence=r([47 * BEAT, 48 * BEAT]), sections={'single notes': 0, 'pattern and pulse': 3, 'drums': 6, 'build': 9, 'drop 1': 12, 'echo': 16, 'new colours': 19, 'lead alone': 24, 'drop 2': 27, 'sunrise': 30}, note='sections in bars, everything else in seconds. env_*: one value per film frame (60 a second), 0 = 50 dB under the loudest frame, 1 = the loudest', **{'env_' + k: [round(float(u), 3) for u in np.clip((z - z.max() + 50) / 50, 0, 1)] for k, z in q.items()}), open(os.path.join(HERE, f'beats_{v}.json'), 'w'))
if __name__ == '__main__':
    for v in sys.argv[1:]:
        s = Song(); globals()[v](s); x = moving((breathe(s.t) + s.d)[:N], hp=26, order=2); x *= 10 ** (np.interp(np.arange(N) / SR / BAR, *zip(*RIDE)) / 20)[:, None]; i, j, f = int(47 * BEAT * SR), int(48 * BEAT * SR) - int(.012 * SR), int(.016 * SR); x[i - f:i] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None]; x[i:j] = 0; f = int(1.6 * SR); x[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None]; x[:240] *= np.linspace(0, 1, 240)[:, None]
        y, g, deep, part = master(x); save(os.path.join(HERE, f'{v}.wav'), y); facts(v, y); print(f'{v}: {len(y) / SR:.3f} s, {lufs(y):.2f} LUFS, true peak {truepeak(y):.2f} dB, gain {g:+.1f}, limiter at most {deep:.1f} dB, over 1.5 dB for {100 * part:.1f} % of the time; per part', ' '.join(f'{lufs(y[int(a * BAR * SR):int(min(b * BAR * SR, N))]):.1f}' for a, b in zip(PARTS, PARTS[1:])), flush=True)
