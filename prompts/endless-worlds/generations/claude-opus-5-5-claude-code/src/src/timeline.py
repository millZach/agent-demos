"""Beat grid, zoom curve and camera path for the 60 s loop, plus placeholder drums.
Usage: python3 timeline.py <out_dir>   -> timeline.json, beat.wav"""
import json, sys, wave
import numpy as np
from scipy.interpolate import CubicSpline

BPM, FPS, WORLDS, BARS = 128, 30, 8, 4
BEAT = 60 / BPM
WORLD = BEAT * 4 * BARS            # 7.5 s
DUR = WORLD * WORLDS               # 60 s
DROP = 4                           # world index entered on the drop (30 s)

# ---- zoom speed: look around mid-world, plunge into the next one on the downbeat
SUB = 50                           # sub-steps per frame
n = int(round(DUR * FPS * SUB))
t = np.arange(n) / (FPS * SUB)
w = (t // WORLD).astype(int) % WORLDS
v = (t % WORLD) / WORLD
ss = lambda a, b, x: (lambda y: y * y * (3 - 2 * y))(np.clip((x - a) / (b - a), 0, 1))
base = 0.62 + 1.5 * ss(0.74, 1.0, v) + 1.5 * (1 - ss(0.0, 0.16, v))
bar_phase = (t / (BEAT * 4)) % 1
beat_phase = (t / BEAT) % 1
hit = lambda p, k: (1 - np.exp(-p * 30)) * np.exp(-p * k)
speed = base * (1 + 0.55 * hit(bar_phase, 5) + 0.18 * hit(beat_phase, 4))
# the bar before the drop: rush in early, hang for the last beat, then burst through
pre = w == DROP - 1
hang = ss(0.58, 0.70, v) * 1.5 * (1 - ss(0.80, 0.88, v))
speed = np.where(pre, (0.62 + 1.5 * (1 - ss(0, .16, v)) + hang) * (1 - 0.93 * ss(0.84, 0.91, v)), speed)
post = w == DROP
speed = np.where(post, speed + 5.0 * np.exp(-v * 22), speed)
tau = np.zeros(n + 1)
HOLD = 0.835                       # the flame fills the frame here, still closed
B = [0, 1, 2, 3, DROP - 1 + HOLD, 5, 6, 7, 8]
for k in range(WORLDS):            # each world is one unit of zoom, except that the drop holds the flame shut
    m = np.where(w == k)[0]
    s = speed[m]
    tau[m + 1] = B[k] + (B[k + 1] - B[k]) * np.cumsum(s) / s.sum()
tau_f = tau[:-1][::SUB]
speed_f = np.gradient(tau_f, 1 / FPS) * WORLD

# ---- camera direction (degrees): world middles, smooth and periodic
AZ = [-20, 24, -24, 20, -22, 24, -20, 18]
EL = [46, 34, 26, 18, 42, 27, 30, 30]
kt = np.array([(k + 0.5) * WORLD for k in range(WORLDS)] + [DUR + WORLD / 2])
az = CubicSpline(kt, AZ + AZ[:1], bc_type='periodic')
el = CubicSpline(kt, EL + EL[:1], bc_type='periodic')
tf = np.arange(int(DUR * FPS)) / FPS
roll = 4 * np.sin(2 * np.pi * tf / DUR * 4)
for k in range(WORLDS):            # twist while falling through each globe
    d = (tf - k * WORLD + DUR / 2) % DUR - DUR / 2
    if k == DROP:                  # full spin on the drop
        roll = roll + 360 * ss(-0.25, 2.1, d) * (d > -0.25) * (d < DUR / 2)
    else:
        roll = roll + (34 if k % 2 else -34) * np.exp(-(d / 0.75) ** 2)

frames = [dict(t=float(a), tau=float(b), az=float(c), el=float(e), roll=float(r),
               beat=float(np.exp(-((a / BEAT) % 1) * 4)), beats=float(a / BEAT), speed=float(s))
          for a, b, c, e, r, s in zip(tf, tau_f, az(tf), el(tf), roll, speed_f)]
out = sys.argv[1]
json.dump(dict(bpm=BPM, fps=FPS, dur=DUR, world_s=WORLD, frames=frames), open(f'{out}/timeline.json', 'w'))

# ---- placeholder drums: only there to show the timing
SR = 48000
N = int(DUR * SR)
mix = np.zeros(N + SR * 3)
rng = np.random.default_rng(1)
def put(sig, at, g):
    i = int(round(at * SR)); mix[i:i + len(sig)] += g * sig
tt = np.arange(int(.35 * SR)) / SR
kick = np.sin(2 * np.pi * (48 * tt + 9 * (1 - np.exp(-tt * 28)))) * np.exp(-tt * 11)
hat = np.diff(rng.standard_normal(int(.06 * SR)), prepend=0) * np.exp(-np.arange(int(.06 * SR)) / SR * 70)
clap = rng.standard_normal(int(.18 * SR)) * np.exp(-np.arange(int(.18 * SR)) / SR * 26)
tb = np.arange(int(2.4 * SR)) / SR
boom = (np.sin(2 * np.pi * (34 * tb + 10 * (1 - np.exp(-tb * 7)))) + .25 * rng.standard_normal(len(tb)) * np.exp(-tb * 5)) * np.exp(-tb * 1.9)
tr = np.arange(int(BEAT * 4 * SR)) / SR / (BEAT * 4)
rise = np.diff(rng.standard_normal(len(tr)), prepend=0) * tr ** 2.5
for b in range(int(round(DUR / BEAT))):
    at, wi, bi = b * BEAT, b // 16, b % 16
    if not (wi == DROP - 1 and bi >= 12): put(kick, at, .75)
    if bi % 2 == 1 and wi != DROP - 1: put(clap, at, .12)
    put(hat, at + BEAT / 2, .22)
    if wi >= DROP: put(hat, at + BEAT / 4, .12); put(hat, at + BEAT * .75, .12)
    if bi == 0: put(boom, at, 1.0 if wi == DROP else .6)
    if bi == 12: put(rise, at, .30)
mix[:SR * 3] += mix[N:N + SR * 3]  # tails wrap so the loop is clean
mix = np.tanh(mix[:N] * 1.1); mix *= .8 / np.abs(mix).max()
with wave.open(f'{out}/beat.wav', 'wb') as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((mix * 32767).astype('<i2').tobytes())
b = tau_f[::225]
print('frames', len(frames), 'tau at each world start', np.round(b, 4), 'speed range', speed_f[1:-1].min().round(2), speed_f[1:-1].max().round(2))
