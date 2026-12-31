"""mix.py out.wav [stems]     the sound of the film, 40.5 s, a circle: everything that runs past the end comes out at the start.
Runs on the laptop or on the home server with numpy and scipy. Sounds: sound/*.wav (Astra, round 1), sound/round2/*.wav if there."""
import os
import sys
import wave

import numpy as np
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
SND = os.path.join(HERE, "..", "..", "sound")
R, END = 48000, 40.5
N = int(R * END)
EDGE = {"kitchen": 3.75, "moth": 9.75, "reef": 14.25}
LID = {"kitchen": 8.25, "moth": 12.75, "reef": 17.25}
sys.path.insert(0, HERE)
from measure import load                                                      # noqa: E402

db = lambda x: 10 ** (x / 20)
_c = {}


def snd(name):
    if name not in _c:
        for d in ("round3", "round2", ""):
            p = os.path.join(SND, d, name + ".wav")
            if os.path.exists(p):
                a, r = load(p)
                a = np.repeat(a, 2, 1) if a.shape[1] == 1 else a
                _c[name] = a.astype(np.float64) - a.mean(0)
                break
        else:
            raise FileNotFoundError(name)
    return _c[name]


def smooth(a, b, t):
    q = np.clip((t - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


def filt(a, lo=0, hi=0, tilt=0, order=4):
    """soft band limits by the spectrum, no phase shift"""
    n = len(a)
    F = np.fft.rfft(a, axis=0)
    f = np.fft.rfftfreq(n, 1 / R) + 1e-6
    g = np.ones(len(f))
    if lo:
        g *= 1 / np.sqrt(1 + (lo / f) ** (2 * order))
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    if tilt:
        g *= (np.clip(f, 40, 16000) / 1000) ** (tilt / 6.02)
    return np.fft.irfft(F * g[:, None], n, axis=0)


class Bus:
    def __init__(self):
        self.a = np.zeros((N, 2))

    def put(self, a, at, gain=1.0):
        i = int(round(at * R)) % N
        while len(a):
            k = min(len(a), N - i)
            self.a[i:i + k] += a[:k] * gain
            a, i = a[k:], 0

    def hit(self, name, at, peak, lead=.1, lo=0, hi=0, pan=0.0, speed=1.0, cut=None, fade=.03, skip=0.0, width=1.0):
        """an event: `lead` seconds of the file come before the moment it belongs to; peak in dBFS"""
        a = snd(name)[int(skip * R):]
        if speed != 1:
            a = resample_poly(a, 1000, int(1000 * speed), axis=0)
            lead = lead / speed
        if cut:
            a = a[:int(cut * R)]
        a = a.copy()
        if lo or hi:
            a = filt(np.pad(a, ((2400, 2400), (0, 0))), lo, hi)[2400:-2400]
        k = int(fade * R)
        a[:240] *= np.linspace(0, 1, 240)[:, None]
        a[-k:] *= np.linspace(1, 0, k)[:, None] ** 2
        a *= db(peak) / max(np.abs(a).max(), 1e-9)
        m = a.mean(1, keepdims=True)
        a = m + (a - m) * width
        p = np.linspace(*pan, len(a))[:, None] if isinstance(pan, tuple) else pan                # (from, to): it drives past
        a = a * np.concatenate([np.minimum(1, 1 - p), np.minimum(1, 1 + p)], 1) if isinstance(pan, tuple) else a * np.array([min(1, 1 - pan), min(1, 1 + pan)])
        self.put(a, at - lead)

    def drive(self, name, at, near, v, peak, before=3.0, after=4.0, side=1, lo=0, hi=0, skip=0.0):
        """something drives past in a straight line: nearest at second `at`, `near` metres away, v m/s, from left to right (side=1). Loudness, place and pitch follow the distance (tools/cues_city.py has the numbers)"""
        n = int((before + after) * R)
        x = v * (np.arange(n) / R - before)
        d = np.sqrt(x ** 2 + near ** 2)
        pos = np.cumsum(1 / (1 + v * x / d / 343)) + skip * R
        a, k = snd(name), int(.3 * R)
        a = a[int(.12 * R):-int(.1 * R)]                                     # without the silence at its ends
        w = np.linspace(0, 1, k)[:, None]
        while len(a) < pos[-1] + 2:                                          # longer: its end goes over into its beginning
            b = snd(name)[int(.12 * R):-int(.1 * R)]
            a = np.concatenate([a[:-k], a[-k:] * np.cos(w * np.pi / 2) + b[:k] * np.sin(w * np.pi / 2), b[k:]])
        i = pos.astype(int)
        f = (pos - i)[:, None]
        a = a[i] * (1 - f) + a[i + 1] * f
        if lo or hi:
            a = filt(np.pad(a, ((4800, 4800), (0, 0)), mode="reflect"), lo, hi)[4800:-4800]
        a = a.mean(1, keepdims=True) * .75 + a * .25
        e = np.sqrt(np.convolve(a.mean(1) ** 2, np.ones(R // 5) / (R // 5), "same") + 1e-9)     # the file's own swelling out, ours in
        a = a / np.maximum(e, e.max() * .1)[:, None]
        a *= ((near / d) ** 1.25)[:, None]
        a[:R // 2] *= np.linspace(0, 1, R // 2)[:, None] ** 2
        a[-R:] *= np.linspace(1, 0, R)[:, None] ** 2
        q = side * x / d * .8
        a = a * np.stack([np.minimum(1, 1 - q), np.minimum(1, 1 + q)], 1)
        self.put(a * db(peak) / np.abs(a).max(), at - before)

    def bed(self, name, t0, t1, rms, fin=.6, fout=.6, lo=0, hi=0, skip=0.0, tilt=0):
        """a steady sound from t0 to t1 (may pass the end of the film), looped if too short; rms in dBFS"""
        a = snd(name)[int(skip * R):]
        n = int((t1 - t0) * R)
        x = int(.8 * R)
        while len(a) < n:                                                    # join its end to its beginning
            b = snd(name)[int(skip * R):]
            k = np.linspace(0, 1, x)[:, None]
            a = np.concatenate([a[:-x], a[-x:] * np.cos(k * np.pi / 2) + b[:x] * np.sin(k * np.pi / 2), b[x:]])
        a = a[:n].copy()
        if lo or hi or tilt:
            a = filt(np.pad(a, ((4800, 4800), (0, 0)), mode="reflect"), lo, hi, tilt)[4800:-4800]
        a *= db(rms) / np.sqrt(np.mean(a ** 2) + 1e-12)
        t = np.arange(n) / R
        a *= (np.sin(np.clip(t / fin, 0, 1) * np.pi / 2) * np.sin(np.clip((n / R - t) / fout, 0, 1) * np.pi / 2))[:, None]
        self.put(a, t0)


T = np.arange(N) / R


def speaker(a):
    """the small speaker of a laptop: one voice, no bass, a bit nasal"""
    m = np.repeat(a.mean(1, keepdims=True), 2, 1)
    F = np.fft.rfft(m[:, 0])
    f = np.fft.rfftfreq(N, 1 / R) + 1e-6
    g = 1 / np.sqrt(1 + (420 / f) ** 6) / np.sqrt(1 + (f / 5200) ** 6)
    g *= 1 + .45 * np.exp(-(np.log2(f / 1500) / .55) ** 2)
    m = np.fft.irfft(F * g, N)[:, None]
    m = np.tanh(m * 2.2) / 2.2
    return np.repeat(m, 2, 1) * db(-4)


def world(bus, nxt, wrap=False):
    """full while we are in it; from the edge of its picture on it shrinks into the speaker of the next laptop; the lid cuts it off"""
    t = np.where(T < 20, T + END, T) if wrap else T
    e, l = EDGE[nxt] + (END if wrap else 0), LID[nxt] + (END if wrap else 0)
    k = smooth(e - .1, e + .58, t)[:, None]
    s = speaker(bus.a)
    off = (1 - smooth(l - .11, l + .015, t))[:, None]
    dull = filt(s, hi=900, order=2)                                          # in the last tenth of a second the closing lid covers it
    c = smooth(l - .34, l - .06, t)[:, None]
    return bus.a * np.cos(k * np.pi / 2) + (s * (1 - c) + dull * c) * np.sin(k * np.pi / 2) * off


def have(n):
    return any(os.path.exists(os.path.join(SND, d, n + ".wav")) for d in ("round3", "round2", ""))


def build():
    b = {}
    # ------------------------------------------------ music, a circle of 40.5 s
    m = Bus()
    a = snd("music_a")
    x = int(.45 * R)
    k = np.linspace(0, 1, x)[:, None]
    q = a[:N].copy()
    q[:x] = q[:x] * np.sin(k * np.pi / 2) ** .5 + a[N:N + x] * np.cos(k * np.pi / 2)
    lift = np.interp(T, [0, 9, 13.5, 18, 22.5, 28, 33, 33.8, 40.5], [2.0, 2.0, .8, .8, .3, -.4, -.8, 3.0, 2.0])
    m.a = q * db(lift)[:, None]
    b["music"] = m.a
    # ------------------------------------------------ the square: from 35.6 over the end to the lid at 8.25
    c = Bus()
    c.bed("city_wide_b", 35.7, END + 8.4, -26, fin=2.6, fout=.1)
    c.bed("city_wide", 35.7, END + 8.4, -29, fin=2.6, fout=.1)
    if have("crowd_close"):
        c.bed("crowd_close", 37.0, END + 8.4, -26, fin=2.0, fout=.1)
        c.bed("tires_wet", 36.0, END + 8.4, -27, fin=2.0, fout=.1)
        c.hit("horn_2", 38.6, -21, pan=-.5)
        c.hit("horn_3", 1.9, -23, pan=.4)
    c.drive("cab_by", END - .96, 14.3, 8.5, -12)                                  # the cab of the first frame
    c.drive("tires_wet" if have("tires_wet") else "cab_by_b", END - .96, 14.3, 8.5, -13, hi=9000)
    c.drive("tires_wet" if have("tires_wet") else "cab_by_b", .58, 20.6, 8.2, -15, skip=1.7, hi=7000)      # the dark car behind it
    c.hit("pigeons_up", .15, -12, lead=.90, pan=-.35)
    c.hit("bike", 2.0, -17, lead=.65, pan=(-.45, .6))
    c.hit("cart_b", 2.7, -24, pan=.5)
    b["city"] = world(c, "kitchen", True)
    # ------------------------------------------------ the kitchen
    h = Bus()
    if have("rain_window"):
        h.bed("rain_window", 3.8, 12.9, -35, fin=1.6, fout=.1)
        h.bed("fridge", 3.8, 12.9, -41, fin=1.6, fout=.1)
    else:
        h.bed("kitchen_room_b", 3.8, 12.9, -37, fin=1.6, fout=.1, hi=7000)
    if have("keys_word"):
        h.hit("keys_word", 3.92, -13, lead=.18, speed=1.6, cut=1.15)
    else:
        h.hit("keys_human", 3.95, -19, lead=.5, cut=1.75)
    h.hit("click_human_b", 6.75, -10, lead=.104, hi=9000)
    h.hit("lid_human", 8.25, -9, lead=.105)
    h.hit("mug_b", 8.75, -26, lead=.61)
    if have("yawn"):
        h.hit("chair", 8.95, -20)
        h.hit("sleeves", 8.7, -25)
        h.hit("yawn", 8.68, -16, lead=.10)
    else:
        h.hit("stretch_human", 8.9, -19, lead=.264)
        h.hit("stretch_human_b", 8.75, -26, lead=.32)
    h.hit("cat_leaves" if have("cat_leaves") else "cat_jump_b", 9.62, -17, lead=.27 if have("cat_leaves") else .525, pan=.3)      # she leaves the sill at 9.60 to 9.63 (clip of 12-29), the file is loudest at .28
    h.hit("pot_breaks_b", 10.35, -10, lead=.105, pan=.3)
    b["kitchen"] = world(h, "moth")
    # ------------------------------------------------ the moth
    o = Bus()
    o.bed("moth_room_b", 9.8, 17.4, -37, fin=1.6, fout=.1, hi=6000)
    o.hit("keys_moth_b", 9.9, -19, lead=.176, cut=1.25)
    o.hit("click_moth", 11.25, -7, lead=.105)
    o.hit("lid_moth", 12.75, -9, lead=.108, hi=3500)
    if have("wing_folds"):
        o.hit("wing_folds", 13.24, -14, lead=.12, hi=4500, speed=1.32)          # picture: they start at 13.25, move most at 13.4 to 13.7, stand at 14.0; the file is loudest at 1.18 s
        o.hit("wing_dry", 13.22, -17)
    else:
        o.hit("wings_open_b", 13.35, -15, lead=1.03, hi=900, speed=.85)
    o.hit("caterpillar_b", 11.55, -25, lead=.208, pan=.6, cut=2.05)
    b["moth"] = world(o, "reef")
    # ------------------------------------------------ the reef, later behind glass
    e = Bus()
    e.bed("reef_room_b", 14.3, 20.2, -34, fin=1.4, fout=1.4, hi=5000)
    if have("shrimps"):
        e.bed("shrimps", 14.65, 20.2, -39, fin=1.4, fout=1.4, hi=3200)
    e.hit("keys_reef", 14.4, -22, lead=.05, skip=2.25, cut=1.15)
    e.hit("click_reef_b", 15.75, -9, lead=.109)
    e.hit("lid_reef", 17.25, -11, lead=.108)
    if have("shell_clap"):
        e.hit("shell_clap", 17.25, -14, lead=.168, hi=3200)
    e.hit("stretch_reef", 17.6, -17, lead=.425)
    if have("fish_rush"):
        e.hit("fish_rush", 18.15, -13)
        e.hit("fish_bank", 18.28, -16, lead=.32, hi=1600)
    else:
        e.hit("fish", 18.2, -16, lead=.16)
    k = smooth(18.7, 19.5, T)[:, None]
    b["reef"] = e.a * (1 - k) + filt(e.a, hi=500, order=2) * k * db(-3)
    # ------------------------------------------------ the wall of rooms
    w = Bus()
    w.bed("wall_b", 18.75, 23.6, -30, fin=1.8, fout=1.4)
    w.bed("wall", 18.75, 23.6, -33, fin=1.8, fout=1.4)
    tocks = ["tock_" + n for n in "wood slate shell brass bone clay ice leather paper glass iron leaf".split()]
    if have(tocks[0]):
        r = np.random.default_rng(4)
        for i, n in enumerate(tocks):
            w.hit(n, 20.25 + r.uniform(-.005, .008), -14, pan=r.uniform(-.8, .8))
    else:
        w.hit("clicks_twelve_b", 20.25, -10, lead=.105)
    w.hit("lids_hail_b", 21.75, -17, lead=.66, cut=3.0, fade=1.1)
    lids = ["lid_" + n for n in "slate wood clay ice tin leather bone glass".split()]
    if have(lids[0]):
        r = np.random.default_rng(5)
        for i in range(46):                                                  # first singly, then denser, like hail
            t = 21.75 + 1.35 * (i / 45) ** .55 if i else 21.75
            w.hit(lids[i % 8] if i else "lid_wood", t + r.uniform(-.01, .01), -12 - 9 * (i / 45), pan=r.uniform(-.9, .9), speed=r.uniform(.8, 1.35), hi=9000 - 4500 * i / 45)
    w.bed("lids_rain_b", 22.95, 27.2, -36, fin=.9, fout=2.4, hi=2800)
    b["wall"] = w.a
    # ------------------------------------------------ chip, weather, space
    s = Bus()
    s.bed("chip_hum_b", 23.0, 28.6, -31, fin=1.6, fout=2.2)
    s.bed("wind_wide" if have("wind_wide") else "wind_high", 26.2, 30.6, -33, fin=1.3, fout=1.6)
    s.bed("space_b", 29.2, 34.2, -45, fin=1.2, fout=1.0)
    for i in range(6):
        s.hit("tick_b", 29.25 + .75 * i, -12, hi=7000)
    s.hit("crystal", 32.35, -27, lead=.74, cut=1.6, fade=.6)
    b["space"] = s.a
    # ------------------------------------------------ the pixel, the sign
    p = Bus()
    p.bed("pixel_hum_b", 33.45, 36.9, -31, fin=.5, fout=1.8, skip=.2, lo=70, hi=5000)
    p.bed("sign_far_b", 35.4, 38.8, -33, fin=1.2, fout=1.4)
    b["pixel"] = p.a
    return b


def kweight(a):
    """loudness weighting of BS.1770, good enough by spectrum"""
    F = np.fft.rfft(a, axis=0)
    f = np.fft.rfftfreq(len(a), 1 / R) + 1e-6
    hp = f ** 2 / np.sqrt((f ** 2 - 38.1 ** 2) ** 2 + (f * 38.1 / .5) ** 2)
    sh = 1 + (db(4) - 1) / (1 + (1650 / f) ** 2)
    return np.fft.irfft(F * (hp * sh)[:, None], len(a), axis=0)


def loudness(a):
    k = kweight(a)
    n = int(.4 * R)
    z = np.array([np.sum(np.mean(k[i:i + n] ** 2, 0)) for i in range(0, len(k) - n, n // 4)])
    l = -.691 + 10 * np.log10(z + 1e-12)
    z = z[l > -70]
    l = -.691 + 10 * np.log10(z)
    z = z[l > -.691 + 10 * np.log10(z.mean()) - 10]
    return -.691 + 10 * np.log10(z.mean())


def limit(a, top=db(-1.5)):
    """soft ceiling: short gain dips around peaks"""
    p = np.abs(a).max(1)
    need = np.minimum(1, top / np.maximum(p, 1e-9))
    w = int(.004 * R)
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    g = minimum_filter1d(need, 2 * w + 1, mode="wrap")
    g = uniform_filter1d(g, w, mode="wrap")
    return a * g[:, None], g


def save(p, a):
    w = wave.open(p, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(R)
    d = np.random.default_rng(1).triangular(-1, 0, 1, a.shape) / 32768
    w.writeframes((np.clip(a + d, -1, 1) * 32767).astype("<i2").tobytes())
    w.close()


if __name__ == "__main__":
    out = sys.argv[1]
    b = build()
    mix = sum(b.values())
    g = db(-16 - loudness(mix))
    mix, red = limit(mix * g)
    save(out, mix)
    if "stems" in sys.argv:
        for n, a in b.items():
            save(out.replace(".wav", f"_{n}.wav"), np.clip(a * g, -1, 1))
    print(f"loudness {loudness(mix):.1f} LUFS, gain {20 * np.log10(g):+.1f} dB, peak {20 * np.log10(np.abs(mix).max()):.1f} dBFS, limiter works {100 * np.mean(red < .98):.2f} % of the time, deepest {20 * np.log10(red.min()):.1f} dB")
    print("second   " + " ".join(f"{t:5.1f}" for t in np.arange(0, 40.5, 1.5)))
    for n, a in list(b.items()) + [("ALL", mix / g)]:
        r = [20 * np.log10(np.sqrt(np.mean((a * g)[int(t * R):int((t + 1.5) * R)] ** 2)) + 1e-9) for t in np.arange(0, 40.5, 1.5)]
        print(f"{n:8s} " + " ".join(f"{max(x, -99):5.0f}" for x in r))
    j = np.abs(mix[0] - mix[-1]).max()
    print("step at the seam", round(float(j), 4), "largest step inside", round(float(np.abs(np.diff(mix, axis=0)).max()), 3))
