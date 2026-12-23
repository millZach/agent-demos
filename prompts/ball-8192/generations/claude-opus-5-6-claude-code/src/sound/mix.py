"""Joins stems and music -> out/mix_A.wav ... , out/music_A.wav, out/effects.wav.   python mix.py A B C"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *; import json
from scipy.signal import resample_poly
EV = json.load(open(HERE + "/events.json")); D = sorted(e["t"] for e in EV["events"] if e["kind"] == "crack"); X = D[-1]; TS = sorted(EV["tracks"]["timescale"]); BACK = TS[2][0]; END = max([e["t"] for e in EV["events"] if e["kind"] == "last_crack"] or [61.2])
GAIN = dict(roll=-7.5, machine=-2, cracks=0, burst=-3.5, landing=-3.5, room=-3.5); MUSIC = -5.0
RIDE = curve([(0, 1.5), (13, 1.5), (16, 2.5), (27, 2.5), (31, 0), (X - .6, .5), (X, 6), (X + .8, 5.5), (X + 2.6, .5), (BACK - .6, 0), (BACK + .35, 5.5), (BACK + 1.9, 5), (BACK + 4.2, 2), (62, 4)])      # the hand on the fader for all effects, dB
def limit(y, top=-1.8, look=.004, rel=.12):
    """Catches the peaks between the samples too, looks ahead, lets go slowly."""
    c = db(top); n = len(y); K = 24; u = np.abs(np.stack([resample_poly(y[:, i], 4, 1) for i in (0, 1)], 1)).max(1).reshape(-1, 4).max(1); u = np.pad(u, (0, -n % K)).reshape(-1, K).max(1); w = max(1, int(look * SR / K)); g = np.minimum(1, c / np.maximum(maximum_filter1d(u, 2 * w + 1), 1e-9)); a = float(np.exp(-K / (rel * SR))); v = 1.; O = []
    for q in g.tolist(): v = min(q, 1 - (1 - v) * a); O.append(v)
    s = uniform_filter1d(minimum_filter1d(np.array(O), 2 * w + 1), w); s = np.interp(np.arange(n), np.arange(len(s)) * K + K / 2, s); return y * s[:, None], s
def master(y, want=-16., tag=""):
    g = 0.; p = f"{HERE}/tmp/_m{os.getpid()}.wav"
    for _ in range(3): z, s = limit(y * db(g)); save(p, z); l, pk, lra = loudness(p); g += want - l
    z, s = limit(y * db(g)); save(p, z); l, pk, lra = loudness(p); os.remove(p); q = ldb(s); print(f"{tag:10s} {l:.1f} LUFS, true peak {pk:.1f} dB, range {lra:.1f}; limiter over 3 dB for {float((q < -3).mean() * DUR):.2f} s, most {q.min():.1f} dB"); return z
if __name__ == "__main__":
    os.makedirs(HERE + "/out", exist_ok=True); S = {k: load(f"stems/{k}.wav")[:N] for k in GAIN}; fx = sum(S[k] * db(GAIN[k]) for k in GAIN) * db(RIDE)[:, None]
    fx *= (1 - np.clip((TT - 61.75) / .25, 0, 1))[:, None]; e = env(fx, 120); duck = db(-np.clip((ldb(np.maximum(e, 1e-6)) + 24) * .35, 0, 7)); duck = uniform_filter1d(minimum_filter1d(duck, int(.15 * SR)), int(.35 * SR))      # the music steps back when the machine is loud
    if "effects" in sys.argv: save(HERE + "/out/effects.wav", master(fx, -16, "effects"))
    for k in [a for a in sys.argv[1:] if len(a) == 1 and a != "-"]:
        m = load(f"stems/music_{k}.wav")[:N]; save(f"{HERE}/out/music_{k}.wav", master(m, -18, f"music {k}")); z = master(fx + m * db(MUSIC) * duck[:, None], -16, f"mix {k}"); save(f"{HERE}/out/mix_{k}.wav", z)
        r = lambda x, a: ldb(rms(x[int(a * SR):int((a + 2) * SR)])); print("second    ", *(f"{a:4d}" for a in range(0, 62, 2))); print("effects   ", *(f"{r(fx, a):4.0f}" for a in range(0, 62, 2))); print("music     ", *(f"{r(m * db(MUSIC) * duck[:, None], a):4.0f}" for a in range(0, 62, 2))); print("mix       ", *(f"{r(z, a):4.0f}" for a in range(0, 62, 2)))
