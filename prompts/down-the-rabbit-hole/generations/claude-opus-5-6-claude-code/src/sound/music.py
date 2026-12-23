"""An original piece. Long lines that only ever fall by step, each new voice entering above the last, so the harmony sinks without end; a plucked figure tied to the pendulums, which runs down with them and stops one note short; the missing note comes, very quietly, at the bottom."""
from core import *

B = Bus('music'); D = 73.0      # D2, just intonation above it
R = {'D': 1, 'E': 9 / 8, 'F#': 5 / 4, 'G': 4 / 3, 'G#': 45 / 32, 'A': 3 / 2, 'B': 5 / 3, 'C#': 15 / 8}
def hz(n): return D * R[n[:-1]] * 2 ** (int(n[-1]) - 2)


def bowed(r, f, t0, t1, a, b, g, press=0.5, pan=0.0, width=.5, players=4, send=-3.0, to=None):
    """gut strings, several players: harmonics of a slipping bow, each player a little late, a little sharp, never still"""
    n = int((t1 - t0 + b) * SR); t = np.arange(n) / SR
    for q in range(players):
        late = r.uniform(0, .09); vib = smnoise(r, n, .35) * 3.2 + smnoise(r, n, .045) * 1.3; dep = r.uniform(1.5, 4.5) * smooth01((t - .9) / 1.2); vib = vib + dep * np.sin(2 * np.pi * np.cumsum(5.0 + .35 * smnoise(r, n, .5)) / SR + r.uniform(0, 6)) + r.normal(0, 3.5)
        ff = f * 2 ** (vib / 1200) if to is None else f * (to / f) ** smooth01((t - .3) / (t1 - t0)) * 2 ** (vib / 1200); ph = 2 * np.pi * np.cumsum(ff) / SR + r.uniform(0, 6.28)
        bow = np.clip(1 + .13 * smnoise(r, n, .22) + .05 * smnoise(r, n, .03), .3, 2); env = smooth01((t - late) / a) * (1 - smooth01((t - (t1 - t0)) / b)) * bow; K = int(min(26, 9000 / f)); z = np.exp(1j * ph); acc = np.zeros(n, complex); br = np.clip(press * (.45 + .75 * env), .05, 1.2)
        # brightness follows the bow: two spectra mixed by pressure; a wooden body between
        kk = np.arange(1, K + 1); fr = kk * f; body = 1 + .9 * np.exp(-((np.log2(fr / 270)) / .28) ** 2) + .7 * np.exp(-((np.log2(fr / 480)) / .25) ** 2) + .5 * np.exp(-((np.log2(fr / 1500)) / .5) ** 2); hole = np.array([r.uniform(.45, 1.2) for _ in kk]) * (1 - .45 * (np.abs(np.sin(np.pi * kk * .11)) < .2)); sh = body * hole * 1.12 * (fr / 230) ** 1.2 / (1 + (fr / 230) ** 2.4) ** .5 * np.exp(1j * r.uniform(0, 6.28, K))
        for c in (sh / kk ** 1.9, sh / kk ** 1.05 * np.exp(-fr / 4200)):
            s = np.zeros(n, complex)
            for k in range(K - 1, -1, -1): s = (s + c[k]) * z
            acc = acc + s * ((1 - br) if c is not None and acc is not None and not acc.any() else br)
        y = acc.real * env; hair = bp(noise(r, n), 260, 5200, 1) * env ** 1.5 * .034 * (1 + .6 * np.sin(ph)); y = y + hair
        p = pan + width * ((q + .5) / players - .5) * 2 * .5; L, Rr = np.sqrt(.5 * (1 - p)), np.sqrt(.5 * (1 + p)); B.add(fade(np.c_[y * L, y * Rr], .002, .01) * .12, t0, g, send)


def rim(r, f, t0, t1, a, b, g, pan=0.0, send=-2.0, beat=1.3, fric=.012):
    """a wet finger on the rim of a glass"""
    n = int((t1 - t0 + b) * SR); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f * 2 ** ((smnoise(r, n, .6) * 1.2) / 1200)) / SR; tr = 2 * np.pi * np.cumsum(beat * (1 + .12 * smnoise(r, n, .8))) / SR; e = smooth01(t / a) * (1 - smooth01((t - (t1 - t0)) / b)) * (1 + .1 * smnoise(r, n, .3))
    y = (np.sin(ph) * (1 + .22 * np.sin(tr)) + .10 * np.sin(2.0 * ph + 1) * (1 + .4 * np.sin(tr + 1)) + .035 * np.sin(2.32 * ph) + .02 * np.sin(3.0 * ph + 2)) * e; y2 = (np.sin(ph * 1.0007 + .7) * (1 + .22 * np.sin(tr + 1.6)) + .10 * np.sin(2.0 * ph + 1.4)) * e; h = bp(noise(r, n), f * .8, min(f * 3, 9000), 2) * e * fric * (1 + .5 * np.sin(tr))
    L, Rr = np.sqrt(.5 * (1 - pan)), np.sqrt(.5 * (1 + pan)); B.add(np.c_[(.75 * y + .25 * y2 + h) * L, (.25 * y + .75 * y2 + h) * Rr] * .25, t0, g, send)


@njit(cache=True)
def _ks(ex, N, frac, damp, bright):
    n = len(ex); y = np.zeros(n); lp = 0.0; ap = 0.0; pv = 0.0; c = (1 - frac) / (1 + frac)
    for i in range(n):
        d = y[i - N] if i >= N else 0.0; lp = bright * d + (1 - bright) * lp; a = c * lp + pv - c * ap; pv = lp; ap = a; y[i] = ex[i] + damp * a
    return y


def pluck(r, f, t, g, pan=0.0, send=-6.0, bright=.55, dur=2.2, t60=1.5):
    """gut string plucked with the flesh of the finger"""
    n = int(dur * SR); ds = (1 - bright) / bright; P = SR / f - ds; N = int(P - .2); fr = P - N; m = int(SR / f); ex = np.zeros(n); q = bp(noise(r, m + 200), None, 1400 + 2.2 * f, 1)[100:100 + m]; q = q * np.hanning(m) ** .4; pos = max(1, int(m * r.uniform(.16, .24))); ex[:m] = q; ex[pos:pos + m] -= .9 * q
    y = _ks(ex, N, fr, 10 ** (-3 / (f * t60)), bright); y = y + .5 * bp(y, 180, 420, 1); fl = puff(r, .05, 200, 1800, .002, .008) * .6; y[:len(fl)] += fl * np.abs(y).max() * .25; y = fade(pk(y, 0), .001, .4)
    L, Rr = np.sqrt(.5 * (1 - pan)), np.sqrt(.5 * (1 + pan)); B.add(np.c_[y * L, y * Rr], t - .001, g, send)


# ---------------------------------------------------------------- the opening: 11.6 to 22.2
r = rng('music', 1)
bowed(r, hz('D2'), 11.75, 17.3, 1.7, 1.2, -10, .32, 0, .5, 4); bowed(r, hz('A2'), 11.95, 17.2, 1.5, 1.4, -13, .35, -.2, .4, 3)
rim(r, hz('A4'), 11.9, 14.4, 1.3, 1.6, -19, .3); rim(r, hz('E5'), 12.5, 15.2, 1.2, 1.6, -22, -.4, beat=.9)
# falling lines (note, start, end): each one only goes down
LINES = [(-.45, -16, [('C#5', 12.7, 14.05), ('B4', 14.05, 15.35), ('A4', 15.35, 16.55), ('G#4', 16.55, 17.45), ('F#4', 17.45, 18.7), ('E4', 18.7, 19.75), ('D4', 19.75, 20.6), ('C#4', 20.6, 21.3), ('B3', 21.3, 22.1)]),
         (.4, -17, [('F#5', 14.0, 15.7), ('E5', 15.7, 16.9), ('D5', 16.9, 17.5), ('C#5', 17.5, 18.9), ('B4', 18.9, 19.9), ('A4', 19.9, 20.7), ('G#4', 20.7, 21.35), ('F#4', 21.35, 22.2)]),
         (0, -18, [('E3', 13.2, 14.9), ('D3', 14.9, 16.6), ('C#3', 16.6, 17.45), ('B2', 17.45, 19.8), ('A2', 19.8, 21.0), ('G2', 21.0, 22.3)]),
         (.1, -17.5, [('A5', 16.9, 18.2), ('G#5', 18.2, 19.2), ('F#5', 19.2, 20.1), ('E5', 20.1, 20.8), ('D5', 20.8, 21.4), ('C#5', 21.4, 22.2)])]
for pan, g, L in LINES:
    for k, (n, a, b) in enumerate(L):
        sw = float(np.interp((a + b) / 2, [12.5, 15, 17.4, 18.6, 19.6, 21, 22.2], [-3, -1, 2, 5.5, 4.5, 1, -7])); s = min(.55, .45 * (b - a)); bowed(r, hz(n), a - .08, b, s if k else 1.0, s * 1.15, g + 3.5 + sw, .35 + .05 * max(0, sw), pan, .3, 3)
bowed(r, hz('G1'), 17.35, 20.2, 1.1, 1.4, -7, .42, 0, .5, 4); bowed(r, hz('D2'), 17.35, 20.4, 1.0, 1.4, -9.5, .42, .2, .5, 4); bowed(r, hz('D3'), 17.6, 20.0, 1.0, 1.2, -13, .4, -.3, .4, 3)
for n, t, p in (('B5', 17.9, .5), ('E6', 18.35, -.5), ('C#6', 18.8, .1)): rim(r, hz(n), t, 19.9, .9, 1.5, -25, p, beat=r.uniform(.8, 1.7))
bowed(r, hz('A1'), 20.1, 21.9, .8, 1.0, -10, .4, 0, .5, 4)

# ---------------------------------------------------------------- the clockwork: 22.4 to 29.7, on the beat of the pendulums
G = np.maximum(np.interp(FT, [0, 24.0, 28.5, 30.2, 40], [1, 1, .22, 0, 0]), 0); PH = np.concatenate([[0], np.cumsum(np.sqrt(G)[:-1])]) / FPS; at = lambda q: float(np.interp(q, PH[:1813], FT[:1813])); p0 = PH[int(22.5 * FPS)]
FIG = ['A4', 'E4', 'C#5', 'F#4', 'B4', 'E4', 'A4', 'D4', 'G#4', 'E4', 'F#4', 'C#4', 'E4', 'B3', 'D4', 'A3', 'C#4', 'G3', 'B3', 'F#3', 'A3', 'E3', 'C#4']; q = p0; k = 0; notes = []
while k < len(FIG):
    t = at(q)
    if t > 29.75: break
    notes.append((t, FIG[k])); q += .25; k += 1
for k, (t, n) in enumerate(notes):
    if k == len(notes) - 1: n = 'C#4'
    g = np.interp(t, [22.4, 23.2, 26, 28.5, 29.7], [-19, -13, -13, -14, -15.5]) + r.normal(0, .8) + (1.2 if k % 4 == 0 else 0); pluck(r, hz(n) * 2 ** (r.normal(0, 3) / 1200), t + r.normal(0, .004), g, .35 * (-1) ** k * r.uniform(.4, 1), -7, .5 - .1 * k / len(notes), 2.6, 1.6)
    if k % 8 == 0 and t < 28.6: pluck(r, hz(['D2', 'A1', 'G1', 'E2'][(k // 8) % 4]), t, g - 1, 0, -8, .45, 3, 2.4)
bowed(r, hz('D2'), 22.0, 26.5, 1.5, 2.6, -17, .22, 0, .4, 3); bowed(r, hz('G#3'), 24.4, 28.4, 1.6, 1.6, -24, .2, .3, .3, 2); bowed(r, hz('E3'), 25.6, 29.2, 1.6, 1.0, -25, .18, -.3, .3, 2)
print('last notes', [(round(a, 2), b) for a, b in notes[-5:]], len(notes))

# ---------------------------------------------------------------- weightless: one glass, hardly there. it stops when weight returns
rim(r, hz('E6'), 30.75, 32.99, 1.3, .008, -35, .15, None, beat=.7, fric=.004)
# ---------------------------------------------------------------- the bottom: the note that was missing
bowed(r, hz('D3'), 36.5, 37.8, 1.2, 1.3, -27, .16, -.15, .3, 2, -4); bowed(r, hz('A2'), 36.6, 37.7, 1.2, 1.3, -29, .16, .15, .3, 2, -4); rim(r, hz('D5'), 36.8, 37.7, .9, 1.4, -34, .1, -3, beat=.8)
B.save()
