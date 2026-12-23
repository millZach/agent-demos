"""The approved Clockwork mix with the new opening and closing laid in: seaside, road, launch, fall, shell."""
import subprocess, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
F = 48000
def read(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(F), '-'], stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64).copy()
db = lambda v: 10 ** (v / 20)
rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
base = read('clockwork.wav')[:60 * F]
for a, b in ((0, 2), (2, 2.6), (2.6, 3.2), (3.2, 4.1), (4.1, 5.2), (5.2, 6), (55.1, 56), (56, 58.6), (59.5, 60)):
    s = base[int(a * F):int(b * F)]
    print('master %.1f-%.1f  rms %.1f  peak %.1f' % (a, b, rms(s), 20 * np.log10(abs(s).max() + 1e-9)))
fx = {n: read('new/%s.mp3' % n) for n in ('seaside', 'bell', 'suck', 'rattle', 'launch', 'fallwind', 'shell')}
bus = np.zeros_like(base)
def put(name, at, level, dur=None, off=0.0, fi=0.02, fo=0.1, lp=None, pan=(0.0, 0.0), rise=None):
    x = fx[name][int(off * F):]
    if dur: x = x[:int(dur * F)]
    x = x * db(level - rms(x))
    if lp: x = sosfilt(butter(2, lp, fs=F, output='sos'), x, axis=0)
    n = len(x); t = np.arange(n) / F
    g = np.minimum(1, t / fi) * np.minimum(1, (n / F - t) / fo)
    if rise: g *= np.interp(t, [0, n / F], [db(rise), 1.0])
    p = np.interp(t, [0, n / F], pan)
    x = x * g[:, None] * np.stack([np.sqrt((1 - p) / 2) * 1.414, np.sqrt((1 + p) / 2) * 1.414], 1)
    a = int(round(at * F)); m = min(n, len(bus) - a)
    bus[a:a + m] += x[:m]
put('seaside', 0.0, -27, dur=2.12, fi=0.012, fo=0.12)
put('seaside', 59.5, -27, dur=0.5, off=2.4, fi=0.08, fo=0.012)
put('bell', 0.62, -25, pan=(-0.1, 0.1))
put('suck', 2.02, -19, dur=0.62, fo=0.12, pan=(0.0, -0.45))
put('rattle', 2.08, -21, dur=0.56, off=0.2, fi=0.10, fo=0.04, pan=(-0.2, 0.2))
put('launch', 2.55, -20, fo=0.5)
put('fallwind', 2.75, -23, dur=2.45, fi=0.35, fo=0.03, rise=-9)
put('shell', 3.24, -19, dur=1.25, fo=0.35)
put('rattle', 55.12, -24, dur=0.92, off=0.2, fi=0.08, fo=0.05, lp=5000)
put('launch', 55.93, -24, fo=0.6, lp=4500)
put('fallwind', 56.1, -29, dur=2.9, fi=0.6, fo=0.8, lp=3000)
mix = base + bus
peak = abs(mix).max(axis=1)
lim = db(-1.5)
k = int(0.005 * F)
from scipy.ndimage import maximum_filter1d, uniform_filter1d
need = np.minimum(1, lim / np.maximum(maximum_filter1d(peak, 2 * k + 1), 1e-9))
gain = uniform_filter1d(np.minimum.reduceat(need, np.arange(0, len(need), 1)), k)
mix *= gain[:, None]
print('limited by at most %.1f dB, peak now %.2f dB' % (20 * np.log10(gain.min()), 20 * np.log10(abs(mix).max())))
wavfile.write('v3.wav', F, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
for a, b in ((0, 2), (2, 2.6), (2.6, 3.2), (3.2, 4.1), (4.1, 5.2), (55.1, 56), (56, 58.6)):
    s = mix[int(a * F):int(b * F)]
    print('mix    %.1f-%.1f  rms %.1f' % (a, b, rms(s)))
