"""Everything together. py/bin/python sound/mix.py A [B C]  -> out/A.wav, out/piano_A.wav, out/design.wav, out/stems_A/"""
import json, re, shutil
from util import *
import piano, strings
LAND, SNAP = 46.3, 45.0; STEMS = "nostems" not in sys.argv


def rd(n): return sf.read(WORK / f"{n}.wav", always_2d=True)[0][:N]


def lufs(p):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; s = e[e.rindex("Summary"):]; g = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf)", s)[1]); return g("I"), g("LRA"), g("Peak")


def rush(x):
    """45.0 to 46.3: grains of everything heard so far, each played backwards, taken along the camera's own way back through the film; from slow to very fast to soft landing."""
    out = np.zeros((N, 2)); rng = np.random.default_rng(4); t = SNAP + .0; e = np.sqrt(np.convolve((x ** 2).mean(1)[::48], np.ones(400) / 400, "same")); lay = int(.011 * SR)
    while t < LAND + .02:
        src = zoom.back(min(t, LAND)); u = (t - SNAP) / (LAND - SNAP); d = .17 - .06 * u; n = int(d * SR); sp = 1.0 + .0 * u
        a = int(np.clip(src + rng.normal(0, .05), .1, 44.6) * SR); g = x[a:a + n][::-1]
        if len(g) == n:
            lv = e[min(a // 48, len(e) - 1)] + db(-46); g = g * (db(-21) / lv) ** .62; put(out, g * (np.hanning(n) ** .8)[:, None], t - d / 2)
        t += lay / SR
    u = np.clip((TT - SNAP) / (LAND - SNAP), 0, 1); swell = np.where((TT >= SNAP - .05) & (TT < LAND), np.sin(u * np.pi / 2) ** 2.2 * (.12 + .88 * u ** 1.5), 0); k = int(LAND * SR); q = int(.085 * SR); swell[k - q:k] *= np.cos(np.linspace(0, np.pi / 2, q)) ** 2; return out * swell[:, None]


def before(land, h):
    """The landing heard backwards before it happens: its own echo in a large space, reversed, growing into the hit."""
    k = int(LAND * SR); w = conv(np.pad(land[k:k + SR], ((0, 2 * SR), (0, 0))), h)[:int(1.25 * SR)][::-1]; z = np.zeros((N, 2)); w = w * (np.linspace(0, 1, len(w)) ** 2)[:, None]; w[-1900:] *= np.cos(np.linspace(0, np.pi / 2, 1900))[:, None]; z[k - len(w):k] = w; return z


def limit(x, top=-1.6):
    """Slow-handed peak control that looks ahead 5 ms; works on the oversampled peak."""
    from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d
    e = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)[:len(x) * 4].reshape(-1, 4).max(1); g = np.minimum(1, db(top) / np.maximum(e, 1e-9)); g = minimum_filter1d(g, 481); r = np.empty_like(g); c = 1.0; q = np.exp(-1 / (.18 * SR))
    for i, v in enumerate(g.tolist()): c = v if v < c else v + (c - v) * q; r[i] = c
    return x * uniform_filter1d(r, 241)[:, None], (20 * np.log10(r.min()), int(np.argmin(r)) / SR, float((r < .97).mean() * 50))


def hold(x, over, ratio=2.0):
    """A mixing engineer's hand on the fader: the strongest strokes a little back, soft and slow, the quiet ones untouched. `over`: dB (rms, 30 ms)."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    q = 48; n = len(x) // q; e = np.sqrt((x[:n * q] ** 2).mean(1).reshape(n, q).mean(1)); e = 20 * np.log10(maximum_filter1d(gaussian_filter1d(e, 8), 40) + 1e-9); d = e - over; k = 5.0; d = np.where(d < -k, 0, np.where(d > k, d, (d + k) ** 2 / (4 * k))); g = gaussian_filter1d(-d * (1 - 1 / ratio), 45); return x * db(np.interp(np.arange(len(x)), (np.arange(n) + .5) * q, g))[:, None]


def sampled(key):
    """The written pieces A, B, C: played on the sampled grand and put in their rooms."""
    dry, notes, lift = piano.render(key); dry = piano.tone(dry).astype(float); (WORK / f"notes_{key}.json").write_text(json.dumps(dict(notes=notes, lift=lift)))
    a, b, k = int(44.4 * SR), int(45.0 * SR), int(LAND * SR) - 96; dry[a:b] *= (np.linspace(1, 0, b - a) ** 2)[:, None]; dry[b:k] = 0
    dry = dry[:N]; room, hall = even(ir(853196, .0025)), even(ir(853195, .012)); far = curve((0, -26), (12, -24), (23, -17), (28, -13), (32.2, -8), (36, -5), (41, -6), (43.4, -13), (45, -20), (46.3, -26), (50, -26))
    near = curve((0, 0), (28, 0), (33, -2.5), (38, -5), (41.8, -6.5), (43.4, -11), (44.6, -14), (45, -10), (46.2, 0), (46.4, 0)); wet = conv(filt(dry, 90, None), hall)
    p = dry * near[:, None] + conv(dry, room) * db(-9) + wet * far[:, None]; p[int(45.25 * SR):k] = 0
    p = p * curve((0, -2), (4, -4), (9, -3.2), (14, -1.6), (18.5, -.8), (23.3, .8), (27.5, 1.0), (29.5, -1), (33, -2.5), (42, -2), (45, 0), (46.3, .5), (47.5, -.5), (50, -.5))[:, None]
    p = hold(p, float(np.percentile(20 * np.log10(np.sqrt((p[13 * SR:28 * SR] ** 2).mean(1).reshape(-1, 480).mean(1)) + 1e-9), 45)), 2.2)
    return p, strings.render(key) * db(-17)


def struck(src, at):
    """The exact moment a note begins near second `at`."""
    a = int((at - .07) * SR); y = filt(np.array(src[a:a + int(.14 * SR)], float), 200, None).mean(1); e = np.log10(np.convolve(y ** 2, np.ones(96) / 96, "same") + 1e-9); d = e[240:] - e[:-240]; i = int(np.argmax(d)); lim = e[i] + .15 * d[i]; j = i + int(np.argmax(e[i:i + 480] > lim)); return (a + j) / SR


def ring(x, sec, seed):
    """The last half second of a note rings on: its own sound, phases let loose, dying away. For the gaps between two cuts."""
    m = min(int(.5 * SR), (len(x) - 960) // 4 * 3 // 4 * 4); w = np.hanning(m)[:, None]; y = x[-m - 960:-960]; A = np.abs(np.fft.rfft(y * w, axis=0)); r = np.random.default_rng(seed); n = int(sec * SR); o = np.zeros((n + 2 * m, 2))
    for a in range(0, n + m, m // 4): o[a:a + m] += np.fft.irfft(A * np.exp(1j * (r.uniform(0, 2 * np.pi, (len(A), 1)) + r.normal(0, .5, A.shape))), m, axis=0) * w
    o = o[m:m + n]; o = norm(o, rms(y)); return o * db(np.linspace(0, -7 * sec, n))[:, None] * (np.cos(np.linspace(0, np.pi / 2, n)) ** 1.2)[:, None]


def take(key):
    """A recorded performance, laid on the film: takes.py says which moments go where."""
    from takes import TAKES
    T = TAKES[key]; src = np.load(HERE / T["file"], mmap_mode="r"); p = np.zeros((N + 8 * SR, 2)); far = np.zeros_like(p)
    for i, c in enumerate(T["cuts"]):
        a, b, hit, film, fi, fo, g, send = c[:8]; h = struck(src, hit); t = film - (h - a); print(f"   cut {i}: note at {h:.3f} s falls on {film:.2f}"); raw = np.array(src[int(a * SR):int(b * SR)], float); x = ease(raw, fi, fo); put(p, x, t, g); put(far, x, t, g + send)
        if len(c) > 8: z = ease(ring(raw, c[8], i), min(fo, .3), .1); put(p, z, t + (b - a) - fo, g); put(far, z, t + (b - a) - fo, g + send)
    p, far = p[:N], filt(far, 80, None)[:N]; k = int(45 * SR); w = int(.8 * SR); q = np.ones(N); q[k - w:k] = np.linspace(1, 0, w) ** 2; q[k:int(LAND * SR) - 240] = 0; far *= q[:, None]; p = p + conv(far, even(ir(853195, .012))); p = filt(p, 30, None, 1); q[int(LAND * SR) - 240:int(LAND * SR)] = np.linspace(0, 1, 240); p *= q[:, None]
    p *= db(-21 - rms(p[13 * SR:28 * SR])) * curve(*T.get("ride", [(0, 0), (50, 0)]))[:, None]; return hold(p, T.get("hold", -21), T.get("ratio", 2.0)), np.zeros((N, 2))


def main(key):
    p, st = sampled(key) if key in "ABC" else take(key)
    st *= curve((0, 0), (32, 0), (33.5, -60), (34, -100))[:, None]; pl, ht, tn, rm, ld = rd("places"), rd("heart"), rd(f"tone_{key}"), rd("room"), rd("land") * db(-3.2)
    p *= db(-21 - rms(p[13 * SR:28 * SR])); down = p + st + pl + tn + ht + rm; down[int(45 * SR):] = 0
    sn = rush(down); sn = sn * db(-19 - rms(sn[int(46.0 * SR):int(46.28 * SR)])); big = ir(648945, .0); sn += before(ld, big) * .16
    end = np.where(TT > 49.3, np.cos(np.clip((TT - 49.3) / .7, 0, 1) * np.pi / 2) ** 1.2, 1)[:, None]; stem = dict(piano=p, strings=st, places=pl, tone=tn, heart=ht, room=rm, snap=sn, landing=ld); stem = {k: v * end for k, v in stem.items()}
    x = sum(stem.values()); t = OUT / f"{key}.wav"; g = 0.0
    for _ in range(3):
        y, red = limit(x * db(g)); sf.write(t, y.astype("float32"), SR, subtype="PCM_24"); I, lra, pk = lufs(t); g += -16 - I
        if abs(I + 16) < .15: break
    red = [round(float(q), 2) for q in red]; print(key, "I", I, "LRA", lra, "peak", pk, "gain", round(g, 1), "limiter", red, flush=True)
    sf.write(OUT / f"piano_{key}.wav", limit(stem["piano"] * db(g))[0], SR, subtype="PCM_24"); d = OUT / f"stems_{key}"; d.mkdir(exist_ok=True)
    for k, v in stem.items():
        if STEMS: sf.write(d / f"{k}.flac", np.clip(v * db(g), -1, 1), SR, subtype="PCM_24")
    if key == "A":
        q = sum(v for k, v in stem.items() if k not in ("piano", "strings", "snap", "tone")) + rd("tone_X") * end; only = pl + rd("tone_X") + ht + rm; only[45 * SR:] = 0; s2 = rush(only); s2 = s2 * db(-20 - rms(s2[int(46.0 * SR):int(46.28 * SR)])) + before(ld, big) * .16; sf.write(OUT / "design.wav", limit((q + s2) * db(g))[0], SR, subtype="PCM_24")


if __name__ == "__main__":
    for k in [a for a in sys.argv[1:] if len(a) == 1] or "ABC": main(k)
