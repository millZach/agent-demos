"""Strings far behind the piano (VSCO 2 Community Edition, CC0): violins, violas, celli, one bass, softest layer. LINES: seconds in, seconds out, note, section, loudness."""
from util import *
import re
from piano import midi
from scipy.ndimage import gaussian_filter1d
D = HERE / "lib/vsco"; GR = dict(v="Violin", a="Viola", c="Cello", b="Solo")
# A: only while the film opens up (white cell to DNA). B: celli and violas from the blood on, a line that answers the sigh. C: none
LINES = dict(A=[(14.3, 16.7, "A3", "a", -5), (14.3, 16.7, "D3", "c", -4), (16.5, 18.9, "B3", "a", -4), (16.5, 18.9, "D3", "c", -4), (18.7, 21.1, "D4", "a", -3), (18.7, 21.1, "F#3", "c", -3), (18.7, 21.1, "B2", "c", -4),
                (20.9, 23.4, "E4", "v", -3), (20.9, 23.4, "G3", "a", -3), (20.9, 23.4, "E3", "c", -3), (23.2, 25.7, "F4", "v", 0), (23.2, 25.7, "D4", "a", 0), (23.2, 25.7, "F3", "c", 0), (23.2, 25.7, "Bb2", "c", -1), (25.45, 28.6, "G4", "v", 1), (25.45, 28.6, "E4", "a", 1), (25.45, 28.6, "G3", "c", 0), (25.45, 28.6, "C3", "c", 0), (28.1, 32.6, "A4", "v", -9)],
             B=[(9.9, 12.1, "Eb3", "c", -5), (11.8, 13.9, "F3", "c", -4), (13.7, 15.8, "Eb3", "c", -4), (15.5, 17.5, "Ab3", "c", -3), (15.5, 17.5, "C4", "a", -5), (17.35, 19.4, "F3", "c", -2), (17.35, 19.4, "Bb3", "a", -5), (19.2, 21.3, "G3", "c", -1), (19.2, 21.3, "Eb4", "a", -2),
                (21.15, 22.35, "Eb3", "c", -1), (21.15, 22.35, "D4", "a", -2), (22.15, 23.4, "F3", "c", 0), (22.15, 23.4, "Cb4", "a", -1), (23.2, 25.2, "G3", "c", 1), (23.2, 25.2, "Eb4", "a", 1), (23.2, 25.2, "Bb4", "v", 0), (23.2, 25.2, "Eb2", "c", 0), (25.0, 26.95, "G3", "c", 0), (25.0, 26.95, "D4", "a", 0), (25.0, 26.95, "Bb4", "v", 0), (25.0, 26.95, "C2", "c", 0),
                (26.75, 28.7, "C4", "a", 0), (26.75, 28.7, "G4", "v", 0), (26.75, 28.7, "Ab2", "c", 0), (28.4, 32.5, "Gb4", "v", -8), (28.4, 32.5, "Eb4", "a", -9)], C=[])


def pitch(x, near):
    """The true pitch of a recording: the harmonic sum near the name's note."""
    m = x.mean(1)[SR // 2:SR // 2 + 2 * SR]; S = np.abs(np.fft.rfft(m * np.hanning(len(m)), 8 * SR)); best = (-1, 0)
    for o in (-12, 0, 12):
        for c in np.arange(-60, 61, 2):
            f = 440 * 2 ** ((near + o - 69 + c / 100) / 12); v = sum(np.log(S[max(0, int(h * f * 8) - 3):int(h * f * 8) + 4].max() + 1e-6) for h in (1, 2, 3, 4, 5)) - (0 if o == 0 else .0)
            if v > best[0] or best[1] == 0: best = (v, near + o + c / 100)
    return best[1]


def index():
    import json
    f = WORK / "vsco.json"
    if f.exists(): return json.loads(f.read_text())
    out = []
    for p in sorted(D.glob("*.wav")):
        if "Solo" in p.name: continue
        n = re.search(r"_([A-G]s?\d)_v1", p.name)[1].replace("s", "#"); x, sr = sf.read(p, always_2d=True); x = resample_poly(x, SR, sr) if sr != SR else x; out.append(dict(f=p.name, g=p.name.split("_")[0], m=pitch(x, midi(n) + 12), n=n))
    f.write_text(json.dumps(out)); return out


def render(key):
    ix = index(); bus = np.zeros((N + 4 * SR, 2)); rng = np.random.default_rng(3)
    for t0, t1, n, g, lv in LINES[key]:
        m = midi(n); s = min((q for q in ix if q["g"] == GR[g]), key=lambda q: abs(q["m"] - m)); x, sr = sf.read(D / s["f"], always_2d=True); x = resample_poly(x, SR, sr) if sr != SR else x
        r = 2 ** ((m - s["m"]) / 12); d = t1 - t0 + .9; k = np.arange(int(min(d, (len(x) / SR - .3) / r) * SR)) * r + .12 * SR; y = np.stack([np.interp(k, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1); y = norm(y, -30 + lv)
        a = int(.9 * SR); a = min(a, len(y) // 2); w = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; y[:a] *= w[:, None]; y[-a:] *= w[::-1, None]; put(bus, y, t0 - .12 + rng.uniform(0, .05))
    x = filt(bus, 60, 2600) if len(LINES[key]) else bus; hall = ir(853195, .004); return wide((x * .35 + conv(x, hall) * 1.0)[:N], 1.1)


if __name__ == "__main__":
    for q in index(): print(q["f"], round(q["m"], 2), end="; ")
    for k in "AB": sf.write(WORK / f"strings_{k}.wav", render(k).astype("float32"), SR, subtype="FLOAT")
