"""the sound of the film from the recorded pieces (Astra): mix.py OUT.wav      times in film seconds; distances of the riders come from course.py"""
import numpy as np, wave, sys, subprocess, re
from scipy.signal import butter, sosfilt, sosfiltfilt
sys.path.insert(0, "/root/collie/work"); import os; os.environ["FPS"] = "48"; import course10 as C, feet
SR = 48000; DUR = 45.0; N = int(DUR * SR); S = "/root/collie/sound/"; t = np.arange(N) / SR; OUT = sys.argv[1]
def rd(n):
    w = wave.open(S + n + ".wav"); return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float64) / 32768
def rate(x, r):                                   # r < 1: slower and deeper
    n = int(len(x) / r); q = np.arange(n) * r; return np.stack([np.interp(q, np.arange(len(x)), x[:, k]) for k in (0, 1)], -1)
def filt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, "high", fs=SR, output="sos"), x, axis=0)
    if hi: x = sosfilt(butter(o, hi, "low", fs=SR, output="sos"), x, axis=0)
    return x
def loop(x, n, xf=.35, off=0.0):                  # endless, with soft joins
    k = int(xf * SR); L = len(x); out = np.zeros((n + L, 2)); p = -int(off * SR) % (L - k) * -1; w = np.sqrt(np.linspace(0, 1, k))[:, None]
    while p < n:
        y = x.copy(); y[:k] *= w; y[-k:] *= w[::-1]; a, b = max(p, 0), min(p + L, n + L); out[a:b] += y[a - p:b - p]; p += L - k
    return out[:n]
def env(*pts): return 10 ** (np.interp(t, [p[0] for p in pts], [p[1] for p in pts]) / 20)      # (second, dB)
def pan(x, p):                                    # -1 left .. 1 right
    p = np.asarray(p, float); a = (p + 1) * np.pi / 4; m = x.mean(1); w = .55; return np.stack([(x[:, 0] * (1 - w) + m * w) * np.cos(a) * 1.414, (x[:, 1] * (1 - w) + m * w) * np.sin(a) * 1.414], -1)
M = np.zeros((N, 2))
def away(x, d, wet=-15.0):
    """a voice d metres down a forest road: softer, fewer highs, and the trees answer"""
    r_ = np.random.default_rng(3); n = int(.55 * SR); ir = np.zeros((n, 2)); k = (r_.uniform(.022, .42, 90) * SR).astype(int)
    for c_ in (0, 1): np.add.at(ir[:, c_], np.clip(k + r_.integers(-140, 140, 90), 0, n - 1), r_.normal(0, 1, 90) * np.exp(-k / SR / .12))
    ir = filt(ir, 250, 2600); ir /= np.sqrt((ir ** 2).sum(0)).max(); x = filt(x, 180, float(np.clip(9500 - 260 * d, 2500, 9500))); y = np.zeros((len(x) + n, 2)); y[:len(x)] = x; from scipy.signal import fftconvolve; y += np.stack([fftconvolve(x[:, c_], ir[:, c_])[:len(y)] if len(x) + n - 1 >= len(y) else np.pad(fftconvolve(x[:, c_], ir[:, c_]), (0, len(y) - len(x) - n + 1)) for c_ in (0, 1)], 1) * 10 ** (wet / 20); return y
def bed(name, e, off=0.0, r=1.0, lo=None, hi=None, p=None, xf=.35):
    x = rd(name); x = rate(x, r) if r != 1 else x; y = filt(loop(x, N, xf, off), lo, hi) * e[:, None]; y = pan(y, p) if p is not None else y; M[:] += y
def hit(name, at, db, r=1.0, p=None, lo=None, hi=None, a=0.0, b=None, fi=.004, fo=.06, far_=0):
    x = rd(name)[int(a * SR):int(b * SR) if b else None]; x = rate(x, r) if r != 1 else x.copy(); x = filt(x, lo, hi); k = max(int(fi * SR), 1); x[:k] *= np.linspace(0, 1, k)[:, None]; k = int(fo * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]; x = away(x, far_) if far_ else x; x = pan(x, p) if p is not None else x; i = int(at * SR); j = max(0, -i); n = min(len(x), N - i); M[max(i, 0):i + n] += x[j:n] * 10 ** (db / 20)
PF, PN, TL = (float(v) for v in (sys.argv[2] if len(sys.argv) > 2 else ".10,.10,.30").split(","))          # where the first sound sits inside the new recordings
O = -90                                           # silence
# ---------------------------------------------------------------- distances
q = np.linspace(0, DUR, 2000); tau = C.world(q); d1 = np.interp(t, q, C.s_r1(tau) - C.s_dog(tau)); d2 = np.interp(t, q, C.s_r2(tau) - C.s_dog(tau))
near = np.minimum(np.abs(d1), np.abs(d2) + .0)
gb = 10 ** (-20 * np.log10(np.clip(np.hypot(near, 1.2), 1.2, 60) / 2.6) / 20)
# ---------------------------------------------------------------- beds
run = ((0, -3), (16.85, -3), (17.15, O), (25.30, O), (25.42, -3), (39.0, -3), (39.15, O), (45, O))
bed("forest", env((0, -15), (17.0, -15), (17.4, -21), (24.0, -21), (24.5, -15), (39.4, -15), (40.4, -9), (45, -9)))
bed("ears_wind", env((0, -17), (4, -14), (16.9, -12), (17.3, O), (24.30, O), (24.52, -9), (25.1, -14), (33, -14), (35, -11), (39.0, -10), (39.4, O), (45, O)), lo=90)
bed("pant_run_a", env((0, -9), (16.7, -8), (17.0, O), (45, O)))
bed("pant_run_b", env((0, O), (24.92, O), (25.25, -9), (33, -9), (38.9, -7), (39.1, O), (45, O)))
M[:] += feet.lay(C, DUR, [(0, 11.42, "gallop_dirt", -8), (12.45, 16.56, "gallop_dirt", -8), (16.56, 17.05, "wood_hits", -6), (25.05, 27.65, "gallop_dirt", -7), (27.65, 33.15, "gallop_ferns", -8), (33.15, 38.98, "gallop_gravel", -9)])
bed("gallop_dirt", env((0, -21), (11.35, -21), (11.5, O), (12.35, O), (12.5, -21), (16.45, -21), (16.6, O), (24.95, O), (25.05, -21), (27.45, -21), (27.75, O), (45, O)))          # only the wet texture under the single hits
far = env((0, -6), (16.6, -6), (17.0, O), (24.45, O), (24.8, -6), (28.0, -9), (29.0, O), (31.0, O), (31.6, -8), (33.4, -8), (33.7, O), (45, O))
bed("bikes_ahead", far * gb, p=np.interp(t, [0, 28, 31, 33, 45], [.05, .05, -.6, -.7, -.7]))
bed("bike_beside", env((0, O), (33.0, O), (33.5, -6), (34.6, -4), (35.2, 0), (36.3, 0), (37.0, -6), (37.9, -14), (38.6, O), (45, O)), p=np.full(N, -.72))
# ---------------------------------------------------------------- the trail
hit("bend_mud_1", 4.25, -9, p=.1); hit("bend_mud_2", 6.95, -8, p=.15)
hit("puddle_bike_1", 10.62, -7, p=-.2); hit("puddle_bike_2", 10.80, -3, p=.1); hit("puddle_paws", 11.42, 0); hit("drops_after", 12.55, -14, b=2.6)
hit("bike_planks_far", 15.43 - PF, -11, p=-.12); hit("bike_planks_near", 15.99 - PN, -8, p=.10); hit("bike_landing", 17.0, -20, p=-.1, hi=3000); hit("dog_takeoff", 16.93, -9)
# ---------------------------------------------------------------- slow motion
bed("slow_air", env((0, O), (17.0, O), (17.5, -9), (20.5, -11), (24.2, -8), (24.6, O), (45, O)), hi=1800)
hit("bike_takeoff", 17.35, -21, r=.42, a=.9, hi=2500, fi=.3, fo=.8); hit("bandana", 18.0, -13, r=.62, hi=5000, fi=.1, fo=.5); hit("slow_breath", 18.7, -17, r=.9, b=1.9, fi=.08, fo=.4); hit("drops_after", 19.6, -17, r=.45, hi=4500, fo=.6); hit("slow_breath", 21.9, -16, r=.86, b=1.9, fi=.08, fo=.4)
# ---------------------------------------------------------------- landing, shortcut
hit("dog_landing", 24.82, 0); hit("bend_mud_2", 24.87, -13, a=.9)
hit("ferns_whip_1", 27.70, -4); hit("ferns_whip_2", 28.75, -4, p=.3); hit("under_log", 29.60, -4); hit("ferns_whip_1", 30.55, -5, r=.94, p=-.25); hit("ferns_whip_2", 31.75, -5, r=1.06, p=-.3); hit("burst_out", 32.95, -2)
# ---------------------------------------------------------------- truck
hit("truck_leap", 39.235 - TL, 0); hit("claws_metal", 39.72, -7)
bed("pant_happy", env((0, O), (39.75, O), (40.1, -9), (41.6, -11), (41.85, -16), (43.0, -16), (43.3, -10), (45, -9)), off=0)          # quieter while she calls
up = np.interp(t, C.t, np.linalg.norm(np.array(C.R1["p"]) - np.array(C.eye), axis=1)); bed("bikes_ahead", env((0, O), (40.2, O), (40.9, -3), (45, -1)) * (9.0 / np.clip(up, 6, 60)), off=3.1, p=np.full(N, .06), hi=6500)          # their tyres on the wet gravel, nearer and nearer
hit("tail_drum", 41.05, -14); hit("tail_drum", 43.55, -13, b=1.4, fo=.3)
hit("laugh_both", 40.75, -11, b=1.10, fo=.35, p=.0, far_=22); hit("line_cheater_3", 41.95, -.5, a=.90, p=-.10, fi=.03, far_=15); hit("laugh_both", 43.20, -8, a=2.68, b=4.40, fi=.08, fo=.3, p=.05, far_=12)          # she calls it from down the road
# ---------------------------------------------------------------- one microphone: small, a little compressed, never clipped
M = filt(M, 75); M = M + .35 * filt(M, 1800, 6500); e = np.sqrt(sosfilt(butter(1, 9, "low", fs=SR, output="sos"), (M ** 2).mean(1)).clip(1e-10)); th = 10 ** (-19 / 20); g = np.where(e > th, (e / th) ** (1 / 2.6 - 1), 1.0); M *= g[:, None]
fade = np.interp(t, [0, .06, DUR - .18, DUR], [0, 1, 1, 0]); M *= fade[:, None]
def write(x): w = wave.open(OUT, "w"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
def lufs(): r = subprocess.run(["ffmpeg", "-hide_banner", "-i", OUT, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
write(M / np.abs(M).max() * .9); g = 10 ** ((-15.5 - lufs()) / 20) * .9 / np.abs(M).max(); x = M * g; pk = np.abs(x).max(1); lim = .86
if pk.max() > lim:                                # look-ahead limiter
    k = int(.004 * SR); from scipy.ndimage import maximum_filter1d, uniform_filter1d; m = maximum_filter1d(pk, 2 * k + 1); gg = np.minimum(1, lim / np.maximum(m, 1e-9)); gg = uniform_filter1d(gg, 2 * k + 1); x = x * gg[:, None]
write(x); print(OUT, "loudness %.1f, peak %.2f" % (lufs(), np.abs(x).max())); st = [20 * np.log10(np.sqrt((x[int(a * SR):int((a + 1) * SR)] ** 2).mean()) + 1e-9) for a in range(45)]; print(" ".join("%d:%.0f" % (i, v) for i, v in enumerate(st)))
