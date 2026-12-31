"""The whole soundtrack of the film from single files: every effect at its film second, with its own level, place between left and right and how far away it sounds; the music under it, which gives way to the big moments.
python tools/mix.py <A|B|C|0> [out=sound/mix] [music=0] [fx=0]     writes <out>/mix_<A|B|C>.wav (48 kHz, 24 bit), prints loudness and what is loudest when. 0: no music
Everything that belongs to a moment of the picture stands in one list, CUES. Times are film seconds; `at` is the moment inside the file that has to meet that second (the knock, the start of the tear)."""
import os, re, subprocess, sys, wave
import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sound'); SR = 48000; LONG = 28.0; N = int(LONG * SR); kv = dict(a.split('=', 1) for a in sys.argv[2:]); WHICH = sys.argv[1] if len(sys.argv) > 1 else 'A'

# file, film second, moment inside the file, level (dB), pan (-1 left .. 1 right), pan at its end, fade in, fade out (s), far (0 near .. 1 far), longest length (s) or None, skip so much of the file's beginning (s)
CUES = [
    ('day_birds', 0., .75, -21, -.25, -.1, .15, 2., .4, 4.6),
    ('birds_startled', 5.34, .2, -7, -.25, -.90, .05, .9, .5, 2.7),          # the tug of the snag scatters the cranes to the left
    ('night_crickets', 5.2, 0., -31, 0., 0., 4.5, 3., .55, 11.5),
    ('silk_slide', 0., 1.4, -7, -.1, .05, .18, 1.5, .12, 8.85),
    ('hem_passes', 2.70, 1.48, -10, -.15, .1, .1, .75, .15, 3.25),
    ('hem_over_rock', 3.4, .47, -10, -.1, 0., .2, .4, .3, 1.98),
    ('catch', 5.25, .31, -6, -.05, -.05, .02, .5, .2, None),
    ('strain', 5.3, 1.25, -7, -.05, -.05, .3, .08, .18, 3.46),
    # the silk tears on at the needle in three jerks (src/tear.py), quietly: the great tear on the summit has to stay the great one
    ('rip_1', 5.94, .10, -10, -.05, 0., .004, .2, .22, None),
    ('rip_2', 6.63, .10, -16, -.05, 0., .004, .2, .22, None),
    ('rip_3', 7.24, .10, -13, -.05, .02, .004, .2, .2, None),
    ('slip', 7.53, .32, -6, -.05, .28, .01, .6, .14, 2.5),
    ('silk_slide', 8.2, 3.2, -10, 0., .1, 1., 2., .25, 8.6, 2.),
    ('hem_in_water', 9.6, .16, -9, -.2, .1, .24, .55, .15, 3.85),
    ('lake_settles', 11.3, .4, -21, .1, -.2, .6, .8, .4, 2.93),
    # Match each roof separately to the three visible contacts.
    ('roofs', 13.6, .525, -13, -.35, -.2, .15, .16, .25, 1.04),
    ('roofs', 14.3, 1.66, -14, -.1, .08, .15, .25, .3, 2.42, 1.06),
    ('roofs', 15.2, 3.32, -12, .15, .35, .14, .24, .28, 3.88, 2.62),
    ('far_dog', 13.1, .25, -30, .5, .5, .05, .8, .9, None),
    ('hook', 14.43, .21, -9, .05, .05, .01, .3, .15, None),
    ('vane_squeak', 14.64, 1.83, -21, .05, .05, .08, .35, .42, 2.5, 1.58),
    ('strain', 14.8, 1.6, -18, .05, .05, .3, .1, .22, 2.45),
    ('vane_spin', 15.72, .29, -21, .05, .1, .02, .22, .4, 1.58),
    ('slip_premix', 15.72, .32, -16, .05, .1, .01, .35, .3, .95),
    ('race_up', 16.4, .3, -6, 0., 0., .5, .7, .12, 3.9),
    ('silk_slide', 16.4, 1.8, -10, 0., -.2, .6, .55, .2, 4.6, 1.2),
    ('summit_wind', 17.2, 0., -29, .1, -.1, 1.6, .6, .3, 3.67),
    ('snag_summit', 19.27, .30, -9, 0., -.1, .01, .4, .24, 1.32),
    ('strain', 19.5, 1.3, -11, 0., 0., .3, .06, .1, 2.66, 1.),
    ('threads', 20.86, 2.97, -6, 0., 0., .35, .02, .05, 2.97, 1.28),
    ('tear', 20.95, .38, -3, 0., -.1, .06, .10, 0., .56, .24),
    ('whip_away', 21.01, .96, -22, -.1, -.55, .05, .2, .3, 1.24, .9),
    ('summit_wind', 21.9, 5., -35, .1, -.1, 1., 1.4, .5, None, 5.),
    ('scrap_rises', 21.9, .26, -17, 0., .1, .12, 1., .4, None),
]
MUSIC = dict(gain=-8., cut=20.86, moon=-9.,
             A=dict(back=21.91, swell=8., late=12.),
             B=dict(back=21.91, swell=7., late=9.),
             C=dict(back=21.91, swell=8., late=14.))


def load(p):
    w = wave.open(p); n, c, s, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate(); b = w.readframes(n); assert sr == SR, p
    if s == 2: a = np.frombuffer(b, '<i2') / 32768.
    elif s == 3: q = np.frombuffer(b, np.uint8).reshape(-1, 3).astype(np.int32); a = (((q[:, 0] | q[:, 1] << 8 | q[:, 2] << 16) ^ 0x800000) - 0x800000) / 8388608.
    else: a = np.frombuffer(b, '<i4') / 2147483648.
    a = a.reshape(-1, c).astype(np.float64); return a if c == 2 else np.repeat(a[:, :1], 2, 1)


def save(p, a):
    q = np.clip(np.round(a * 8388607), -8388608, 8388607).astype(np.int32).ravel(); b = np.empty((len(q), 3), np.uint8); b[:, 0], b[:, 1], b[:, 2] = q & 255, (q >> 8) & 255, (q >> 16) & 255; w = wave.open(p, 'wb'); w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); w.writeframes(b.tobytes()); w.close()


db = lambda v: 10 ** (v / 20); ease = lambda n: .5 - .5 * np.cos(np.pi * (np.arange(n) + .5) / max(n, 1))
_r = np.random.default_rng(3)


def valley(sec=2.6, first=.045):
    """The answer of a wide open valley: no room, only a soft, late, dark tail."""
    n = int(sec * SR); t = np.arange(n) / SR; h = _r.standard_normal((n, 2)) * np.exp(-t / (sec / 5.2))[:, None]; h[:int(first * SR)] = 0; h[int(first * SR):int(first * SR) + int(.09 * SR)] *= ease(int(.09 * SR))[:, None]; h = sosfilt(butter(2, [160, 2600], 'bandpass', fs=SR, output='sos'), h, axis=0); return h / np.sqrt((h ** 2).sum(0))


VALLEY = valley()


def place(bus, wet, name, sec, at, level, pan, pan2, fin, fout, far, longest, skip=0.):
    a = load(f'{HERE}/fx/{name}.wav'); start = sec - at; skip = max(skip, -start)          # nothing can sound before the film begins
    a = a[int(round(skip * SR)):int(longest * SR) if longest else None]; start += skip
    i = int(round(start * SR)); a = a[:max(0, N - i)].copy(); n = len(a)
    if not n: return
    k = min(int(fin * SR), n); a[:k] *= ease(k)[:, None]; k = min(int(fout * SR), n); a[n - k:] *= ease(k)[::-1, None]
    if name in ('snag_summit', 'slip_premix', 'catch'):
        a = low_cut(a, 115)
    if far > 0: a = sosfilt(butter(1, 15000 * (1 - far) ** 1.6 + 1500, 'lowpass', fs=SR, output='sos'), a, axis=0)
    p = np.linspace(pan, pan2, n); l, r = np.cos((p + 1) * np.pi / 4) * 2 ** .5, np.sin((p + 1) * np.pi / 4) * 2 ** .5; width = 1 - .45 * abs(p); m = a.mean(1); s = (a[:, 0] - a[:, 1]) / 2 * width; a = np.stack([m * l + s, m * r - s], 1) * db(level); bus[i:i + n] += a * (1 - .35 * far); wet[i:i + n] += a * (.10 + .75 * far)


def low_cut(a, f=28): return sosfiltfilt(butter(2, f, 'highpass', fs=SR, output='sos'), a, axis=0)


def music(which):
    q = MUSIC[which]; M = np.zeros((N, 2)); a = load(f'{HERE}/music/{which}_main.wav')
    # Preserve the original bow and vibrato through the entire crescendo.
    c = round(MUSIC['cut'] * SR)
    a = a[:c].copy()
    k = int(.025 * SR)
    a[-k:] *= ease(k)[::-1, None]
    t = np.arange(c) / SR
    gain = np.interp(t, [0, 7.35, 7.6, 9.25, 9.75, 19.25, 20.84],
                     [0, 0, -2, -2, 0, 0, q['swell']])
    M[:c] = a * db(gain + MUSIC['gain'])[:, None]
    b = load(f'{HERE}/music/{which}_moon.wav'); i = int(q['back'] * SR); b = b[:N - i].copy(); t_ = np.arange(len(b)) / SR; b *= db(np.interp(t_, [0, 3.3, 4.78, 9], [0, 0, q.get('late', 7.), q.get('late', 7.)]))[:, None]; k = int(.24 * SR); b[len(b) - k:] *= ease(k)[::-1, None]; M[i:i + len(b)] += b * db(MUSIC['moon']); return M          # the last, low note is recorded much more softly than the melody before it


def duck(M, F, most=4.):
    """The music steps back a little while an effect speaks."""
    e = np.sqrt(np.maximum(sosfiltfilt(butter(1, 3., fs=SR, output='sos'), (F ** 2).mean(1)), 1e-12)); k = np.clip((20 * np.log10(e + 1e-9) + 34) / 16, 0, 1); return M * db(-most * k)[:, None]


def main():
    out = kv.get('out', f'{HERE}/mix'); os.makedirs(out, exist_ok=True); F, wet = np.zeros((N, 2)), np.zeros((N, 2))
    if kv.get('fx', '1') != '0':
        for q in CUES: place(F, wet, *q)
        F += np.stack([fftconvolve(wet[:, k], VALLEY[:, k])[:N] for k in (0, 1)], 1) * db(-10)
    M = music(WHICH) if WHICH != '0' and kv.get('music', '1') != '0' else np.zeros((N, 2)); F = low_cut(F, 55)
    # Let the valley tail collapse after the rip, before the scrap lifts.
    F *= db(np.interp(np.arange(N)/SR, [21.05, 21.26, 21.77, 21.91], [0, -28, -28, 0]))[:, None]
    M = duck(M, F, most=2.5)
    a = low_cut(M + F); k = int(.32 * SR); a[N - k:] *= ease(k)[::-1, None]; k = int(.02 * SR); a[:k] *= ease(k)[:, None]
    # loudness: -16 LUFS over the film, no peak above -1 dB
    p = f'{out}/mix_{WHICH}.wav'; save(p, a / max(1., abs(a).max() * 1.05)); g = 1 / max(1., abs(a).max() * 1.05)
    def read(): t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', p, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary:')[1]; return {k_: float(re.search(rf'\b{k_}:\s+(-?[0-9.]+)', t).group(1)) for k_ in ('I', 'LRA', 'Peak')}
    q = read(); up = float(kv.get('lufs', -16)) - q['I']; a = a * g * db(up); top = abs(a).max(); lim = db(-1.6)
    if top > lim:          # only the highest peaks are held down, slowly and evenly on both sides
        e = np.maximum(abs(a).max(1), 1e-9); need = np.minimum(1., lim / e); w = int(.004 * SR); from_ = np.lib.stride_tricks.sliding_window_view(np.pad(need, (w, w), mode='edge'), 2 * w + 1).min(1); g_ = sosfiltfilt(butter(1, 40., fs=SR, output='sos'), from_); a = np.clip(a * np.minimum(g_, from_ + .02)[:, None], -lim, lim)
    # Sample peaks alone miss overshoots in the sharp cloth transients.
    from scipy.signal import resample_poly
    tp = np.max(np.abs(resample_poly(a, 4, 1, axis=0)))
    a *= min(1., db(-1.35) / tp)
    save(p, a)
    q = read()
    if q['Peak'] > -1.2:
        a *= db(-1.35 - q['Peak'])
        save(p, a)
        q = read()
    assert q['Peak'] < -1.
    print(f"{os.path.basename(p)}: {q['I']:.1f} LUFS, range {q['LRA']:.1f}, true peak {q['Peak']:.1f} dB")
    h = int(.5 * SR); r = lambda x: 20 * np.log10(np.sqrt((x[:len(x) // h * h].reshape(-1, h, 2) ** 2).mean((1, 2))) + 1e-7); A_, F_, M_ = r(a), r(F * g * db(up)), r(M * g * db(up)); print('second  all  effects  music'); [print(f'{k * .5:5.1f} {A_[k]:6.0f} {F_[k]:6.0f} {M_[k]:6.0f}  {"#" * max(0, int(A_[k] + 60) // 2)}') for k in range(len(A_))]


if __name__ == '__main__': main()
