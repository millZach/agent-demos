"""Puts everything together on a circle of 57.6 s (all filters and the rooms go round the circle, so there is no seam).  python mix.py A B C   -> out/A.wav, music_A.wav, phone/A.mp3, sounds.wav
Rooms are real halls (recorded impulse responses). The hall grows with the picture: near and dry in the foam, widest at the galaxy."""
import os
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ.setdefault(k, '2')
import sys, json, subprocess, pathlib, numpy as np
from scipy import fft
from scipy.signal import butter, sosfilt, sosfreqz, bilinear_zpk
from scipy.ndimage import maximum_filter1d, uniform_filter1d, minimum_filter1d
from scores import ALL, PLACES
from player import INST
H = pathlib.Path(__file__).resolve().parent; S = H / 'in/stems'; O = H / 'out'; SR = 48000; N = 2764800; BEAT = .6; TB = np.arange(N) / SR / BEAT; F = fft.rfftfreq(N, 1 / SR)
# ---------------------------------------------------------------- balance: dB for each part, and how loud each place shall be (LUFS of the music alone)
GAIN = dict(A={}, B={}, C={}); TRIM = {}
PLACE = dict(A=[-21, -21, -29, -23, -20.5, -20.5, -19, -17.5, -16.5, -14.5, -11.8, -18, -21.5], B=[-20, -20, -27, -23, -20, -20, -18.5, -17.5, -16.5, -14.5, -11.8, -18, -21.5], C=[-21, -21.5, -29, -22.5, -20, -20.5, -18, -17, -16.5, -14.5, -11.6, -17.5, -21])
if (H / 'balance.json').exists(): _b = json.loads((H / 'balance.json').read_text()); GAIN.update(_b['gain']); PLACE.update(_b.get('place', {}))
WET = [(0, .30), (8, .30), (13, .42), (15, .75), (20, .60), (26, .50), (33, .42), (36, .26), (41, .26), (44, .42), (50, .52), (58, .62), (64, .72), (72, .85), (80, .90), (87, .70), (90, .42), (96, .30)]        # the room, as a part of the direct sound
WIDE = [(0, 0), (42, .10), (50, .30), (58, .45), (64, .60), (72, .90), (80, 1.), (87, .7), (91, .10), (96, 0)]                                                                                          # how much of it is the large hall
curve = lambda k: np.interp(TB, [a for a, _ in k], [b for _, b in k]).astype('f4')
def smooth(x, sec): return uniform_filter1d(uniform_filter1d(x, int(sec * SR), mode='wrap'), int(sec * SR), mode='wrap')
def ring(x, resp):
    """filter round the circle: x (N, 2), resp = complex response at F"""
    return np.stack([fft.irfft(fft.rfft(x[:, c], workers=2) * (resp if resp.ndim == 1 else resp[:, c]), N, workers=2) for c in (0, 1)], 1).astype('f4')
def resp(*sos): r = np.ones(len(F), 'c8'); [r.__imul__(sosfreqz(s, F, fs=SR)[1].astype('c8')) for s in sos]; return r
def shelf(f, db, q=.7071, high=True):
    A = 10 ** (db / 40); w = 2 * np.pi * f / SR; a = np.sin(w) / 2 / q; c = np.cos(w); s = 1 if high else -1; r = 2 * np.sqrt(A) * a
    b = [A * ((A + 1) + s * (A - 1) * c + r), -2 * s * A * ((A - 1) + s * (A + 1) * c), A * ((A + 1) + s * (A - 1) * c - r)]; d = [(A + 1) - s * (A - 1) * c + r, 2 * s * ((A - 1) - s * (A + 1) * c), (A + 1) - s * (A - 1) * c - r]; return np.array([[*b, *d]]) / d[0]
def bell(f, db, q): A = 10 ** (db / 40); w = 2 * np.pi * f / SR; a = np.sin(w) / 2 / q; return np.array([[1 + a * A, -2 * np.cos(w), 1 - a * A, 1 + a / A, -2 * np.cos(w), 1 - a / A]]) / (1 + a / A)
KW = resp(shelf(1681.97, 3.99984, .7071752), butter(2, 38.13547, 'high', fs=SR, output='sos'))                                                     # the ear's weighting of BS.1770
def kpow(x, parts=96): return (ring(x, KW).astype(float) ** 2).sum(1).reshape(parts, -1).mean(1)                                                     # power in every beat
lufs = lambda p: -.691 + 10 * np.log10(np.asarray(p) + 1e-12)
def integrated(p576):
    """like an EBU R128 meter: blocks of .4 s every .1 s round the circle, quiet ones left out"""
    b = (p576 + np.roll(p576, -1) + np.roll(p576, -2) + np.roll(p576, -3)) / 4; b = b[lufs(b) > -70]; return float(lufs(b[lufs(b) > lufs(b.mean()) - 10].mean()))
def hall(i, sec, low=110, top=9000, start=.004, cut=None):
    """a recorded room without its direct sound, made to end before the noise of the recording"""
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(H / f'in/fs/{i}.mp3'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, 'f4').reshape(-1, 2).astype(float); a = int(np.abs(x).max(1).argmax()); x = x[a + int(start * SR):a + int((start + sec) * SR)].copy(); n = len(x); x[:96] *= np.linspace(0, 1, 96)[:, None]
    x *= (np.cos(np.clip((np.arange(n) / n - .55) / .45, 0, 1) * np.pi / 2) ** 2)[:, None]; y = np.zeros((N, 2), 'f4'); y[:n] = x / np.sqrt((x ** 2).sum(0).mean()); y = ring(y, resp(butter(2, low, 'high', fs=SR, output='sos'), butter(1, top, 'low', fs=SR, output='sos'))); return np.stack([fft.rfft(y[:, c], workers=2) for c in (0, 1)], 1)
cross = lambda x, k=.25: x * (1 - k) + x[:, ::-1] * k
def middle(x):
    """everything under 170 Hz in the middle: deep tones that differ left and right would cancel out on a small speaker. Above that the music gets wider with the picture"""
    m = x.mean(1); s = fft.irfft(fft.rfft((x[:, 0] - x[:, 1]) / 2, workers=2) * resp(butter(2, 170, 'high', fs=SR, output='sos')) , N, workers=2) * curve([(0, .92), (26, .95), (42, 1.1), (64, 1.32), (72, 1.42), (80, 1.42), (87, 1.05), (96, .92)]); return np.stack([m + s, m - s], 1).astype('f4')
WHERE = []
def limit(x, top=-1.5):
    """no peak over `top` dB, also between the samples; looks ahead and goes round the circle"""
    P = np.zeros(N, 'f4')
    for c in (0, 1): u = np.abs(fft.irfft(fft.rfft(x[:, c], workers=2), 4 * N, workers=2) * 4); P = np.maximum(P, u.reshape(N, 4).max(1)); del u
    g = np.minimum(1, 10 ** (top / 20) / np.maximum(maximum_filter1d(P, 3), 1e-9)); g = minimum_filter1d(g, 2 * 240 + 1, mode='wrap'); g = uniform_filter1d(uniform_filter1d(g, 241, mode='wrap'), 241, mode='wrap'); m = minimum_filter1d(g, 4801, mode='wrap'); g = np.minimum(g, uniform_filter1d(m, 4801, mode='wrap') * 1.0 + 0); WHERE.clear(); WHERE.extend((i * .1, 20 * np.log10(v)) for i, v in enumerate(g.reshape(576, -1).min(1)) if v < .84); return x * g[:, None], float(20 * np.log10(g.min())), float((g < .98).mean() * 57.6)
def wav(p, x):
    q = np.round(np.clip(x.astype(float) + (np.random.default_rng(1).random(x.shape) - np.random.default_rng(2).random(x.shape)) / 2 ** 23, -1, 1 - 2 ** -23) * 2 ** 23).astype('<i4'); b = (q << 8).astype('<i4').tobytes(); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', str(p)], input=b, check=True)
SOFT = resp(bell(2900, -4.2, .7), shelf(6500, -2.))                       # violins and violas a little rounder, as from a seat in the hall
SING = resp(bell(520, 6.5, .55), bell(1300, 4, .7))            # double basses alone: their upper partials, so that the tune is there on a small speaker too
WEB = curve([(0, 0), (79, 0), (79.8, 1), (86.5, 1), (88.5, 0), (96, 0)])[:, None]          # only while they sing: later their overtones would rub against the glass
bounds = [b for b, _ in PLACES] + [96]; short = [n[:7] for _, n in PLACES]
def per_place(p): return [float(lufs(np.mean(p[a:b]))) for a, b in zip(bounds[:-1], bounds[1:])]
def music(k, rooms):
    P, _ = ALL[k](); W, D = curve(WET), curve(WIDE); dry = np.zeros((N, 2), 'f4'); s1 = np.zeros((N, 2), 'f4'); s2 = np.zeros((N, 2), 'f4'); T = {}
    for n, p in P.items():
        x = np.load(S / f"{k}_{n.replace(' ', '_')}.npy") * np.float32(10 ** (GAIN[k].get(n, 0) / 20)); x = ring(x, SOFT) if p.inst in ('vn1', 'vn2', 'va') else x + (ring(x, SING) - x) * WEB if n == 'basses alone' else x; x = cross(x, .32) if p.inst in ('cb', 'vc2') else x;                    # deep things stand nearer to the middle
        T[n] = kpow(x); far = np.float32(.55 + INST[p.inst]['far']); dry += x; x = cross(x) * (W * far)[:, None]; s1 += x * (1 - D * .75)[:, None]; s2 += x * D[:, None]
    raw = dry + ring(s1, rooms[0]) + ring(s2, rooms[1]); now = per_place(kpow(raw)); want = PLACE[k]; c = [(a + b) / 2 for a, b in zip(bounds[:-1], bounds[1:])]; g = np.interp(TB, [c[-1] - 96] + c + [c[0] + 96], [want[-1] - now[-1]] + [w - q for w, q in zip(want, now)] + [want[0] - now[0]]); return dry, s1, s2, T, now, 10 ** (smooth(g, 1.2) / 20), g
def table(T, extra=()):
    print('   part               ' + ' '.join(f'{s:>7s}' for s in short))
    for n, p in list(T.items()) + list(extra): print(f'   {n:18s} ' + ' '.join(f'{v:7.1f}' if v > -60 else '      .' for v in per_place(p)))
def effects(rooms):
    near, far = np.load(S / 'sounds_near.npy'), np.load(S / 'sounds_far.npy'); b = curve([(0, .10), (7, .10), (14, .16), (26, .16), (31, .10), (42, .10), (86, .1), (96, .1)]); r = near + far * .6 + ring(cross(near) * b[:, None] + cross(far) * .35, rooms[2]) + ring(cross(far) * .8, rooms[3]); a, z = int(25.2 * SR), int(25.56 * SR); g = np.ones(N, 'f4'); g[a:z] = np.cos(np.linspace(0, np.pi / 2, z - a)); g[z:int(52.6 * SR)] = 0; return r * g[:, None]
if __name__ == '__main__':
    K = [a for a in sys.argv[1:] if a in ALL] or list('ABC'); only = 'table' in sys.argv; rooms = [hall(853195, 2.4) * resp(bell(277, -11, 14))[:, None], hall(537651, 4.2, 70, 7500), hall(853196, .7, 160, 10000), hall(648945, 3., 60, 8000)]; fx = effects(rooms); FX = kpow(fx); wav(O / 'sounds.wav', limit(fx * np.float32(10 ** (2.2 / 20)))[0]) if not only else 0; (O / 'phone').mkdir(exist_ok=True)
    for k in K:
        dry, s1, s2, T, now, g, gdb = music(k, rooms); (O / f'look/T_{k}.json').write_text(json.dumps({n: [float(v) for v in p] for n, p in T.items()})); g = g[:, None].astype('f4'); m = dry * g + ring(s1 * g, rooms[0]) + ring(s2 * g, rooms[1]); m = middle(m); print(f'\n== {k}   loudness of every part in every place (LUFS, before the conductor)'); table(T, [('together + room', kpow(m)), ('sounds', FX)]); print('   conductor, dB      ' + ' '.join(f'{v - q:7.1f}' for v, q in zip(PLACE[k], now)))
        if only: continue
        full = m + fx; L = integrated(kpow(full, 576)); u = 10 ** ((-15 - L) / 20); y, dip, sec = limit(full * np.float32(u)); print('   limiter works at: ' + ' '.join(f'{t:.1f}s {v:.1f}' for t, v in WHERE)); y2, *_ = limit(m * np.float32(u)); wav(O / f'{k}.wav', y); wav(O / f'music_{k}.wav', y2); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(O / f'{k}.wav'), '-c:a', 'libmp3lame', '-b:a', '256k', str(O / f'phone/{k}.mp3')], check=True); print(f'   whole piece {L:.1f} -> {integrated(kpow(y, 576)):.1f} LUFS, limiter at most {dip:.1f} dB, {sec:.1f} s in all')
