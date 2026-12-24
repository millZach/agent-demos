"""Solo cello (Karoryfer x bigcat, CC0), grand piano (Steinway B of the VCSL, CC0) and small string sections (VSCO 2 CE, CC0), played like people. 48 kHz stereo. Only recorded notes."""
import json, numpy as np, soundfile as sf, re, os
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from orch import *
import orch
RNG = np.random.default_rng(54)
def reseed(k): global RNG; RNG = np.random.default_rng(k); orch._R = np.random.default_rng(k + 1)
_J = json.load(open(HERE + '/cello.json')); _F = {}
def wav(f):
    if f not in _F: _F[f] = sf.read(f if f.startswith('/') else HERE + '/' + f, dtype='float32', always_2d=True)[0]
    return _F[f]
def slow(n, hz):
    """a slowly wandering value (a hand that is never quite still), about -1..1"""
    k = max(4, int(n / SR * hz) + 3); return PchipInterpolator(np.linspace(0, n, k), np.clip(RNG.normal(0, .5, k), -1, 1))(np.arange(n))
_last = {}
def pick(m, v, need):
    """the best recorded bow stroke for pitch m and loudness v: near pitch, right dynamic, long enough, not the one just used"""
    want = np.interp(v, [0, .3, .5, .72, 1], [0, .4, 1.2, 2.2, 3]); best = None
    for s in _J['sus']:
        d = 'p mp mf f'.split().index(s['b'].split('_')[1]); L = (s['last'] - s['i1']) / s['sr']; c = abs(s['g'] + 12 - m) * .9 + abs(d - want) * 1.3 + max(0, need - L + .25) * 2 + (1.2 if _last.get('f') == s['f'] else 0) + (.5 if s['vib'] > .15 else 0) + RNG.random() * .25
        if best is None or c < best[0]: best = (c, s)
    _last['f'] = best[1]['f']; return best[1]
def stroke(m, d, v, fresh=True, vib=1.0, glide=0.0, out=0.0, at=.07):
    """one bow stroke of d seconds. fresh: starts from the string; else it goes on under the same bow. glide/out: semitones it comes from / leaves to. Returns mono, seconds before the beat"""
    lead = at if fresh else .035; tail = .075; n = int((d + lead + tail) * SR); s = pick(m, v, d + .1); x = wav(s['f'])[:, 0]; t = np.arange(n) / SR - lead
    depth = vib * np.clip((t - .16) / .45, 0, 1) * np.interp(d, [.35, .6, 1.2], [0, .6, 1]) * (.25 + .08 * v) * (1 + .3 * slow(n, 1.5)); rate = 5.3 + .5 * v + .35 * slow(n, 1.2); ph = 2 * np.pi * np.cumsum(rate) / SR
    c = depth * np.sin(ph) + .028 * slow(n, 2.5) + float(RNG.normal(0, .018))
    if glide: c += glide * np.clip(1 - (t + lead) / .11, 0, 1) ** 1.6
    if out: c += out * np.clip((t - d + .06) / .13, 0, 1) ** 1.6
    q = 2 ** ((m - 12 - s['p'] + c) / 12) * s['sr'] / SR; start = s['i1'] + (-lead if fresh else .16) * s['sr']; pos = max(2, start) + np.cumsum(q); end = s['last'] - 4
    if pos[-1] > end: back = (pos - end).clip(0); pos = np.where(pos > end, end - back, pos).clip(2)                       # very long notes: the bow turns
    i = pos.astype(int).clip(1, len(x) - 3); f = (pos - i).astype(np.float32); a, b, e, g = x[i - 1], x[i], x[i + 1], x[i + 2]; y = b + .5 * f * (e - a + f * (2 * a - 5 * b + 4 * e - g + f * (3 * (b - e) + g - a)))
    r = np.sqrt(gaussian_filter1d(y.astype(float) ** 2, .06 * SR, truncate=3)) + s['rms'] * .15; y = y * (.05 / r) ** .75 * (.05 / s['rms']) ** .25                                                          # evens out the recording, the player shapes the note
    y = y * (1 + .05 * depth / .2 * np.sin(ph + .9)); w = int((lead + (.05 if fresh else .03)) * SR); y[:w] *= np.sin(np.linspace(0, np.pi / 2, w)) ** (2 if fresh else 1); w = int(tail * 1.6 * SR); y[-w:] *= np.cos(np.linspace(0, np.pi / 2, w)); return y.astype(np.float32), lead
def parse(txt):
    """'A3/1.5' note/beats, '-/1' rest, '_' before a note: slurred, '~': slurred with a slide, '@.6' loudness from here (bends towards the next one given)"""
    out = []; b = 0.
    for w in txt.split():
        k = re.fullmatch(r"([_~]?)([A-G][#b]?\d|-)/([\d.]+)(?:@([\d.]+))?", w); d = float(k[3]); out.append(dict(b=b, d=d, m=None if k[2] == '-' else midi(k[2]), slur=k[1], v=float(k[4]) if k[4] else None)); b += d
    kb = [(n['b'], n['v']) for n in out if n['v'] is not None] or [(0, .5)]
    for n in out: n['v0'] = float(np.interp(n['b'], *zip(*kb))); n['v1'] = float(np.interp(n['b'] + n['d'], *zip(*kb)))
    return out
def cello(mx, T, beat, txt, g=1.0, pan_=.06, wet=.34, vib=1.0, tr=0, seat=0.0):
    """a melody for the solo cello, starting at `beat`; T turns beats into seconds"""
    N = parse(txt); P = [n for n in N if n['m'] is not None]; total = N[-1]['b'] + N[-1]['d']
    for i, n in enumerate(P):
        a, b = T(beat + n['b']), T(beat + n['b'] + n['d']); nx = P[i + 1] if i + 1 < len(P) else None; pv = P[i - 1] if i else None; m = n['m'] + tr; joined = bool(n['slur']) and pv and abs(pv['b'] + pv['d'] - n['b']) < 1e-6; on = nx and abs(n['b'] + n['d'] - nx['b']) < 1e-6
        a += float(RNG.normal(.004, .009)) if i else 0; d = max(.12, b - a - (0 if on and nx['slur'] else .02 if on else .05)); v0, v1 = n['v0'], n['v1']; vm = (v0 + v1) / 2
        gl = np.clip((pv['m'] - n['m']) * .5, -2.5, 2.5) if n['slur'] == '~' and joined else np.sign(pv['m'] - n['m']) * .12 if joined else 0; ou = np.clip((nx['m'] - n['m']) * .4, -2, 2) if on and nx['slur'] == '~' else 0
        y, lead = stroke(m, d, vm, not joined, vib, gl, ou, at=float(np.interp(v0, [0, .3, .7], [.22, .13, .07]))); k = np.linspace(0, 1, len(y)); lv = v0 + (v1 - v0) * k + (.045 * np.sin(np.pi * k ** .8) if d > .5 else 0) - (.05 * k if d < .5 else 0)
        lo = sosfiltfilt(butter(1, 1100, 'low', fs=SR, output='sos'), y); hi = 10 ** ((lv - vm) * 16 / 20); y = (lo + (y - lo) * hi) * 10 ** (-(1 - lv) * 27 / 20) * g * 1.55                                       # louder is also brighter
        mx.put(pan(np.repeat(y[:, None].astype(np.float32), 2, 1), pan_ + .02 * float(RNG.normal())), a - lead, .86, wet)
def solopizz(mx, m, t, v=.5, g=1.0, p=.06, wet=.35, length=2.2):
    m = midi(m) if isinstance(m, str) else m; L = sorted(_J['pizzcato'], key=lambda s: abs(s['g'] + 12 - m) + RNG.random() * .4); s = L[0]; q = 2 ** ((m - 12 - s['p']) / 12) * s['sr'] / SR; y = read(np.repeat(wav(s['f'])[:, :1], 2, 1), max(1, s['i0'] - 20), q, int(length * SR)); y *= (.5 / (np.abs(y).max() + 1e-6) * 10 ** (-(1 - v) * 24 / 20) * g); w = int(.4 * SR); y[-w:] *= np.linspace(1, 0, w)[:, None]; mx.put(pan(y, p), t + float(RNG.normal(0, .006)), .85, wet)
_ST = None
def piano(mx, m, t, d, v=.45, g=1.0, ped=.0, wet=.26):
    """one key of the grand (Steinway B, VCSL, CC0): held d seconds, then the damper falls (ped: seconds the pedal keeps it)"""
    global _ST
    if _ST is None: _ST = json.load(open(HERE + '/steinway.json'))
    m = midi(m) if isinstance(m, str) else m; v = float(np.clip(v + RNG.normal(0, .02), .08, 1)); want = 2 if v < .42 else 3 if v < .74 else 4; s = min(_ST, key=lambda q: abs(q['g'] - m) + 1.2 * abs(q['v'] - want)); x = wav(s['f']); n = int((d + ped + .5) * SR); q = 2 ** ((m - s['g'] - s['c'][1] / 100) / 12) * s['sr'] / SR; y = read(x, max(1, s['i']), q, n); e = np.ones(n); j = int((d + ped) * SR); e[j:] = np.exp(-np.arange(n - j) / SR / .10); y = y * e[:, None].astype(np.float32); y[-400:] *= np.linspace(1, 0, 400)[:, None]; y[:48] *= np.linspace(0, 1, 48)[:, None]
    low = band(y, None, 1400, 1); y = low + (y - low) * np.float32(10 ** ((v - (.3, .58, .88)[want - 2]) * 12 / 20))                    # softer touch, darker tone, also between the recorded loudnesses
    y *= 10 ** (-(1 - v) * 26 / 20) * .34 / (np.abs(y[:SR // 2]).max() + 1e-6) * g; mx.put(y * np.float32([1.02 - (m - 60) * .004, .98 + (m - 60) * .004]), t + float(RNG.normal(0, .007)), .85, wet)
def sec(mx, inst, m, t, d, v, v1=None, g=1.0, att=.12, rel=.32, wet=None):
    """a held note of a section"""
    note(mx, inst, m, t + float(RNG.normal(0, .010)), d, v, v1, g=g, att=att, rel=rel, wet=wet)
def plk(mx, inst, m, t, v, g=1.0, wet=None):
    """a plucked note of a section"""
    note(mx, inst, m, t + float(RNG.normal(0, .011)), 1.4, float(np.clip(v + RNG.normal(0, .035), .05, 1)), g=g, rel=.6, wet=wet)
def room(which='423803', gain=1.0):
    """a real concert hall (impulse response recorded in the Estonia hall, CC0)"""
    x = sf.read(f'{HERE}/raw/{which}.wav', dtype='float32', always_2d=True)[0]; e = np.abs(x).max(1); i = max(0, int(np.argmax(e > e.max() * .25)) - 60); x = x[i:]; n = len(x); x[-n // 4:] *= np.cos(np.linspace(0, np.pi / 2, n // 4 + (n % 4 > 0)))[-n // 4:][:len(x[-n // 4:]), None] ** 2; x = band(x, 90); return (x / np.sqrt((x ** 2).sum(0)).mean() * gain).astype(np.float32)
