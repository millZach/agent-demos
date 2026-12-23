"""Every age of us, made with people/figure.py (read only) in our own poses: walking, reaching, dancing. Runs on the processor:
  python tools/farm.py --who time -- py/bin/python time/bake_us.py part parts [n]     writes assets/time/us_<part>.npz
u = 0 first steps ... 1 laughing old age. Arms rise and fall in slow waves along the row, so that the row opens like a fan of arms."""
import sys, math, time, os
sys.path[:0] = ["/root/work/wideopen/people"]
import numpy as np
import figure as fg

sys.path.append("/root/work/wideopen/time")
from bake_us_plan import N, KEY, AGE


def age(i): return float(np.interp(i, KEY, AGE))


HOLD = {0: (.62, .50), 25: (.80, .62), 47: (.45, .85), 66: (.80, .30), 93: (.35, .70), 131: (.88, .80)}      # how high the right and the left arm are on the figures that stand clear


def pose(p, i, seed=0):
    """A walk that becomes a run, a leap (the child), a turn (tm_us.py turns the bodies), a dance."""
    a = p.age; ph = (i * .094 + .06 * math.sin(i * .7)) % 1; q = fg.walk(p, ph); run = float(np.interp(a, [2, 4, 7, 14, 25, 60], [.2, .8, 1, .7, .35, .1])); A = p.al * .55; L = p.H * p.t["leg"]; u = p.u; an = p.J["footR"][2]
    leap = math.sin(math.pi * min(1, max(0, (i - 13) / 24))) ** 1.3; h = leap * .55 * L
    if leap > 0:
        k = min(1, leap * 1.4); mix = lambda x, y: tuple(np.array(x) * (1 - k) + np.array(y) * k)
        q["footR"] = mix(q["footR"], (.09 * u, .62 * L, an + .30 * L)); q["footL"] = mix(q["footL"], (-.09 * u, -.66 * L, an + .42 * L)); q["toeR"] = mix(q["toeR"], (.1, .92, .25)); q["soleR"] = mix(q["soleR"], (0, -.25, .92)); q["toeL"] = mix(q["toeL"], (-.1, .35, -.92)); q["soleL"] = mix(q["soleL"], (0, .92, .35)); q["toesL"] = q["toesR"] = 0
        for S in "RL": q["foot" + S] = (q["foot" + S][0], q["foot" + S][1], q["foot" + S][2] + h)
        q["hips"] = (q["hips"][0], q["hips"][1], q["hips"][2] + h + .02 * L * k)
    sh_z = q["hips"][2] - p.J["hips"][2] - .02 * u; lean = 9 * run * (1 - .5 * leap); w = i * 2 * math.pi / 25.0; q["tilt"] = (q["tilt"][0] + lean, q["tilt"][1] + 5 * math.sin(w * .8), q["tilt"][2] + 7 * math.sin(w * .5 + 1)); q["spine"] = (q["spine"][0] - 3, q["spine"][1] - 7 * math.sin(w * .8), q["spine"][2])
    for S, x, off, c in (("R", 1, 0.0, 0), ("L", -1, 2.3, 1)):
        lift = .5 - .5 * math.cos(w + off + .5 * math.sin(i * .23))
        for j, v in HOLD.items(): g = math.exp(-((i - j) / 3.2) ** 2); lift = lift * (1 - g) + v[c] * g
        big = float(np.interp(a, [1.5, 3, 6, 70, 88], [.72, .85, 1, .95, .92])); th = math.radians(12 + 142 * lift * big); swing = math.sin(2 * math.pi * ph + (math.pi if x > 0 else 0)) * (.55 * (1 - lift)); v = np.array([x * math.sin(th) * .92, .22 + .30 * math.sin(w * 1.7 + off) * lift + swing + .10 * run, -math.cos(th)]); v /= np.linalg.norm(v)
        sh = p.J["arm" + S] + np.array([0, .03 * u + lean * .006, sh_z + .025 * u * lift]); bend = .93 - .16 * (1 - lift) * run - .08 * abs(math.sin(w * 1.3 + off)); q["hand" + S] = tuple(sh + v * A * bend); q["elbow" + S] = (x * (.5 + .4 * lift), -1 + .5 * lift, -.4); f = v + np.array([x * .15, .15, .25 * lift]); q["fingers" + S] = tuple(f); q["palm" + S] = (-x * (1 - lift), .5 + .5 * lift, .1); q["curl" + S] = tuple(np.array([.16, .14, .16, .20, .24]) * (1.6 - 1.1 * lift)); q["spread" + S] = lift
    q["shrug"] = (6, 6); q["look"] = (20 + 8 * math.sin(i * .4), 5 + 5 * math.sin(i * .31), 5 * math.sin(i * .27)); return q


def thread(p, q, V, F, c):
    """Three turns of red cotton round the right wrist, lying on the skin."""
    from body import solve, matrices, IX
    W = matrices(solve(p, q)); at = lambda b, j: W[IX[b]][:3, :3] @ p.J[j] + W[IX[b]][:3, 3]; w = at("foreR", "handR"); e = at("foreR", "foreR"); d = (w - e) / np.linalg.norm(w - e); u = np.cross(d, [.3, .5, .8]); u /= np.linalg.norm(u); v = np.cross(d, u); S = V[c == 0]; n = 108; t = np.arange(n) / n; an = t * 6 * math.pi; off = -.030 * p.u + .009 * p.u * (t - .5) + .0012 * np.sin(an * 1.3); P = []
    for a_, o in zip(an, off):
        r_ = S - w; h = r_ @ d; ok = np.abs(h - o) < .012 * p.u; R = r_[ok] - np.outer(h[ok], d); m = np.linalg.norm(R, axis=1); dr = math.cos(a_) * u + math.sin(a_) * v; near = (R @ dr > .93 * m) & (m < .05 * p.u); P.append(w + d * o + dr * ((np.percentile(m[near], 90) if near.any() else .027 * p.u) + .0012 * p.u))
    P = np.array(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; O = P - w; O -= T * (O * T).sum(1)[:, None]; O /= np.linalg.norm(O, axis=1)[:, None]; B = np.cross(T, O); k = np.linspace(0, 2 * math.pi, 6)[:-1]; tv = (P[:, None] + .0019 * p.u * (np.cos(k)[None, :, None] * O[:, None] + np.sin(k)[None, :, None] * B[:, None])).reshape(-1, 3); a, b = np.meshgrid(np.arange(n - 1), np.arange(5), indexing="ij"); a, b = a.ravel(), b.ravel(); b2 = (b + 1) % 5
    return np.concatenate([V, tv]), np.concatenate([F, np.stack([a * 5 + b, a * 5 + 5 + b, a * 5 + 5 + b2, a * 5 + b2], 1) + len(V)]), np.concatenate([c, np.full(len(tv), 9)])


def vnoise(P, seed=0):
    """Smooth value noise, about -1 to 1, wavelength 1."""
    I = np.floor(P).astype(np.int64); f = P - I; f = f * f * f * (f * (f * 6 - 15) + 10); o = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((I[:, 0] + dx) * 73856093 ^ (I[:, 1] + dy) * 19349663 ^ (I[:, 2] + dz) * 83492791 ^ seed * 2654435761) & 0x7fffffff; h = (h ^ (h >> 13)) * 1274126177 & 0x7fffffff; o = o + ((h ^ (h >> 16)) & 0xffff) / 32767.5 * (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
    return o - 1


def ridge(n): return (1 - np.minimum(1, np.abs(n) * 1.9)) ** 1.6


def cloth(p, V, F, c, i):
    """Loose linen instead of a second skin: the shirt falls away from the chest and waves at the hem, folds hang from the shoulders and run round the arms and knees. The folds travel slowly from figure to figure, like ripples down a river."""
    V = V.copy(); u = p.u; fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N_ = np.zeros_like(V)
    for k in range(F.shape[1]): np.add.at(N_, F[:, k], fn)
    N_ /= np.linalg.norm(N_, axis=1)[:, None] + 1e-12; s_ = c == 2; t_ = c == 3; S = V[s_]; ax = np.median(S[:, :2], 0); hem = np.percentile(S[:, 2], 1); top = np.percentile(S[:, 2], 78); d = S[:, :2] - ax; r = np.linalg.norm(d, axis=1) + 1e-6; th = np.arctan2(d[:, 1], d[:, 0]); body = np.clip((.30 * u - r) / (.07 * u), 0, 1); t = np.clip((top - S[:, 2]) / (top - hem + 1e-6), 0, 1) ** 1.4
    out = .034 * u * t * body * (1 + .75 * np.sin(5 * th + 1.5 + i * .33) + .40 * np.sin(9 * th - i * .47) + .5 * math.sin(i * .5)); S = S + np.concatenate([d / r[:, None] * out[:, None], (.012 * u * t * body * np.sin(3 * th + i * .4))[:, None]], 1); S[:, 1] -= .035 * u * t * body * (1 + math.sin(i * .41))      # the hem trails behind the walk
    q = V[s_] / u; wob = np.stack([vnoise(q * 5 + 7, 3), vnoise(q * 5, 4), 0 * r], 1) * .35; a = ridge(vnoise((q * (13, 13, 3.4) + wob + (0, 0, i * .11)), 1)); b = ridge(vnoise(q * (6, 6, 9) + wob + (i * .09, 0, 0), 2)); V[s_] = S + N_[s_] * ((.013 * a * (.35 + .65 * t) + .008 * b * (1 - .6 * t)) * u - .004 * u)[:, None]
    q = V[t_] / u; a = ridge(vnoise(q * (12, 12, 2.6) + (0, 0, i * .10), 5)); b = ridge(vnoise(q * (5, 5, 10) + (i * .08, 0, 0), 6)); V[t_] += N_[t_] * ((.011 * a + .007 * b) * u - .003 * u)[:, None]; return V


def one(i, points):
    from body import Person
    a = age(i); p = Person(a, female=.45, seed=0, nose_w=1.05, lips=1.12, smile=.5, gap=float(np.interp(a, [1, 60, 85], [1.6, 1.6, 2.4]))); q = pose(p, i); V, F, c = fg.make(p, q, points * (3 if min(abs(i - k) for k in KEY) < 2 else 1)); V = cloth(p, V, F, c, i); return thread(p, q, V, F, c) if a > 15 else (V, F, c)


if __name__ == "__main__":
    k, n = int(sys.argv[1]), int(sys.argv[2]); pts = int(sys.argv[3]) if len(sys.argv) > 3 else 9000; only = [int(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else range(k, N, n); d = {}; t = time.time(); os.makedirs("/root/work/wideopen/assets/time", exist_ok=True)
    for i in only: V, F, c = one(i, pts); d[f"u{i:03d}_v"], d[f"u{i:03d}_f"], d[f"u{i:03d}_c"] = V.astype(np.float32), F.astype(np.int32), c.astype(np.int8)
    np.savez(f"/root/work/wideopen/assets/time/us_{k}{'t' if len(sys.argv) > 4 else ''}.npz", **d); print(k, len(d) // 3, "figures", sum(len(v) for q, v in d.items() if q.endswith("_v")), f"points, {time.time() - t:.0f} s", flush=True)
