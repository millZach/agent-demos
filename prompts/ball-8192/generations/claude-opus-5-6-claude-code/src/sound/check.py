"""Checks with numbers and pictures: hits against the table, gaps, clicks, clipping; tuning and notes against the chords.   python check.py [A B C]"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *; import cv2
EV = json.load(open(HERE + "/events.json")); E = EV["events"]; ok = True
def first(x, t, a=.03, b=.05):
    """Where the sound really jumps nearest to t: the largest rise of a 1 ms envelope."""
    s = int((t - a) * SR); z = np.abs(x[s:int((t + b) * SR)]).max(1); e = ldb(maximum_filter1d(z, 24) + 1e-6)[::24]; pre = minimum_filter1d(e, 21, origin=10); r = e - pre; k = int(np.argmax(r > max(.6 * r.max(), 4))); return s / SR + k * 24 / SR, r.max()
S = {k: load(f"stems/{k}.wav") for k in ("cracks", "machine", "burst", "landing", "roll", "room")}
import fx; fx.bed = lambda kind, rng, a, b, **k: np.zeros((int((b - a) * SR), 2), "f4"); fx.TR["landing"] = [[t, 0] for t, v in fx.TR["landing"]]      # every kind of event alone, without the textures
def alone(kind, st, n=None):
    fx.E[:] = [e for e in E if e["kind"] == kind]; keep = [e for e in fx.E]
    x = fx.STEMS[st](); L = []
    for e in keep:
        k = int(e["t"] * SR); w = np.abs(x[k - 1200:k + 1200]).max(1); L.append((int(np.argmax(w > .1 * w.max())) - 1200) / 48)
    print(f"{kind:12s} {len(L):3d} events, sound minus table: worst {max(L, key=abs):+.1f} ms" + ("" if max(map(abs, L)) < 10 else "  <-- " + " ".join(f"{q:+.0f}" for q in L)))
KS = (("crack", "cracks"), ("last_tap", "cracks"), ("last_crack", "cracks"), ("gate_drop", "machine"), ("gate_up", "machine"), ("counter", "machine"), ("slats", "machine"), ("arm_jerk", "machine"), ("hair_crack", "burst"), ("bucket", "landing"), ("stool", "landing"), ("glass_lands", "landing"))
if "effects" in sys.argv:
    import multiprocessing as mp; P = [mp.get_context("fork").Process(target=alone, args=q) for q in KS]; [p.start() for p in P]; [p.join() for p in P]
for t in [e["t"] for e in E if e["kind"] == "bolt"][:4]: d, r = first(S["burst"], t, .004, .012); print(f"bolt at {t:.3f}: rise of {r:.0f} dB {d - t:+.4f} s")
tot = sum(S.values()); e = ldb(env(tot, 50)[::2400]); q = [i * .05 for i in range(len(e)) if e[i] < -70 and .1 < i * .05 < 61.6]; print("effects silent (< -70 dB) at:", q[:8] or "nowhere")
for k in ["effects"] + [f"{a}_{b}" for b in ([q for q in sys.argv[1:] if len(q) == 1] or ["A"]) for a in ("music", "mix")]:
    x = load(f"out/{k}.wav"); m = x.mean(1); pk = np.abs(x).max(); flat = int(((np.abs(x[1:]) > .97 * pk) & (x[1:] == x[:-1])).sum()); dc = x.mean(0); l, tp, lra = loudness(f"{HERE}/out/{k}.wav"); j = np.abs(np.diff(x, 2, axis=0)).max(1); loc = maximum_filter1d(env(np.diff(x, 2, axis=0), 8), 960); c = np.nonzero(j > 14 * loc + .004)[0] / SR if k.startswith("music") else []
    print(f"{k:9s} {len(x) / SR:.3f} s, {l:.1f} LUFS, true peak {tp:.1f} dB, flat tops {flat}, offset {np.abs(dc).max():.5f}, first/last sample {np.abs(x[0]).max():.4f}/{np.abs(x[-1]).max():.4f}", f"lone clicks {len(c)} {sorted({round(float(v), 2) for v in c})[:8]}" if k.startswith("music") else "")
    H = 420; W = 1550; w = 4096; hop = len(m) / W; P = np.stack([np.abs(np.fft.rfft(np.pad(m, (w, w))[int(i * hop) + w // 2:int(i * hop) + w // 2 + w] * np.hanning(w))) for i in range(W)], 1); fr = np.geomspace(35, 18000, H); K = np.clip((fr / SR * w).astype(int), 1, w // 2); D_ = ldb(P[K][::-1] / 200); im = cv2.applyColorMap((np.clip((D_ + 85) / 80, 0, 1) * 255).astype("u1"), cv2.COLORMAP_INFERNO)
    lv = ldb(env(x, 60)[np.minimum((np.arange(W) * hop).astype(int), len(x) - 1)]); B = np.zeros((110, W, 3), "u1")
    for i, v in enumerate(lv): B[int(np.clip(-v / 60, 0, 1) * 109):, i] = (150, 200, 120)
    im = np.vstack([im, B])
    for e_ in E:
        if e_["kind"] in ("crack", "last_crack", "last_tap", "pass"): im[(0 if e_["kind"] == "crack" else 380):H, min(W - 1, int(e_["t"] / 62 * W))] = im[(0 if e_["kind"] == "crack" else 380):H, min(W - 1, int(e_["t"] / 62 * W))] // 2 + np.array([90, 90, 90], "u1")
    for s in range(0, 62, 5): cv2.putText(im, str(s), (int(s / 62 * W) + 2, H + 14), 0, .42, (255, 255, 255), 1)
    for f in (50, 100, 200, 500, 1000, 2000, 5000, 10000): cv2.putText(im, str(f), (2, int(H - np.log(f / 35) / np.log(18000 / 35) * H)), 0, .36, (255, 255, 255), 1)
    cv2.putText(im, k, (W - 160, 20), 0, .6, (255, 255, 255), 1); cv2.imwrite(f"{HERE}/tmp/pic_{k}.jpg", im, [1, 82])
NM = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]; nm = lambda n: NM[int(n) % 12] + str(int(n) // 12 - 1); SC = dict(A={2, 4, 5, 7, 9, 10, 0, 1}, B={5, 7, 9, 10, 0, 2, 4}, C={9, 11, 0, 2, 4, 5, 7, 8})
for k in [q for q in sys.argv[1:] if len(q) == 1] or ["A"]:
    L = json.load(open(f"{HERE}/tmp/music_{k}.json")); W = [q for q in L if q[3] > 0]; bad = {f"{nm(q[1])} {q[0]} at {q[2]:.1f}" for q in L if int(q[1]) % 12 not in SC[k]}; cl = []
    for i, a in enumerate(W):
        for b in W[i + 1:]:
            o = min(a[3], b[3]) - max(a[2], b[2]); d = abs(a[1] - b[1])
            if o > .3 and d in (1, 13): cl.append((round(max(a[2], b[2]), 1), nm(a[1]), a[0], nm(b[1]), b[0], round(o, 1)))
    p = [q for q in L if q[0] == "pan"]; D = [e["t"] for e in E if e["kind"] == "crack"][:12]; near = [min((abs(q[2] - t), q[2] - t) for q in p)[1] * 1000 for t in D]
    print(f"piece {k}: {len(L)} notes, {len(p)} on the pan; outside the key: {bad or 'none'}; rubbing half steps held over .3 s: {sorted(set(cl)) or 'none'}; pan note minus crack (ms):", " ".join(f"{q:+.0f}" for q in near), "| last note starts", round(max(q[2] for q in L), 1))
