"""One life as one movement: the pose of our body for every place i in the row (i may lie between two people). Needs people/ on the path. Used by bake_people.py and bake_veil.py."""
import math
import numpy as np
import figure as fg
from body import Person, solve, matrices, IX
from bake_us_plan import GAP, KEY, AGE, age


def person(a): return Person(a, female=.45, seed=0, nose_w=1.05, lips=1.12, smile=.5, gap=1.6)


# how high the right and the left arm are at the ten people (0 hanging, 1 straight up), and how far ahead of the body the hands reach
HOLD = [(.60, .54, .35), (.34, .46, .10), (.86, .74, .10), (.92, .50, .10), (.48, .62, .25), (.66, .30, .45), (.42, .58, .15), (.64, .46, .20), (.78, .30, .30), (.62, .66, .30)]


def pose(p, i):
    a = age(i); ph = (i / GAP * 1.5 + .04) % 1; q = fg.walk(p, ph); run = float(np.interp(a, [1.4, 3, 4.2, 9, 15, 25, 60], [.1, .8, 1, 1, .6, .35, .1])); A = p.al * .55; L = p.H * p.t["leg"]; u = p.u; an = p.J["footR"][2]
    j = KEY[2]; leap = max(0, math.cos(math.pi / 2 * min(1, abs(i - j) / 9))) ** 1.2; hop = max(0, math.cos(math.pi / 2 * min(1, abs(i - KEY[1]) / 6))) ** 1.2 * .22 + max(0, math.cos(math.pi / 2 * min(1, abs(i - KEY[3]) / 6))) ** 1.2 * .16; h = (leap * .55 + hop) * L; k = min(1, leap * 1.3)
    if leap > 0:
        mix = lambda x, y: tuple(np.array(x) * (1 - k) + np.array(y) * k)
        q["footR"] = mix(q["footR"], (.10 * u, .60 * L, an + .26 * L)); q["footL"] = mix(q["footL"], (-.10 * u, -.62 * L, an + .40 * L)); q["toeR"] = mix(q["toeR"], (.1, .92, .25)); q["soleR"] = mix(q["soleR"], (0, -.25, .92)); q["toeL"] = mix(q["toeL"], (-.1, .35, -.92)); q["soleL"] = mix(q["soleL"], (0, .92, .35)); q["toesL"] = q["toesR"] = 0
    if h > 0:
        for S in "RL": q["foot" + S] = (q["foot" + S][0], q["foot" + S][1], q["foot" + S][2] + h)
        q["hips"] = (q["hips"][0], q["hips"][1], q["hips"][2] + h + .02 * L * k)
    w = i * 2 * math.pi / GAP; sh_z = q["hips"][2] - p.J["hips"][2] - .02 * u; lean = 8 * run * (1 - .5 * leap); q["tilt"] = (q["tilt"][0] + lean, q["tilt"][1] + 6 * math.sin(w * .5 + .6), q["tilt"][2] + 7 * math.sin(w * .5 + 1)); q["spine"] = (q["spine"][0] - 4, q["spine"][1] - 9 * math.sin(w * .5 + .6), q["spine"][2])
    s = i / GAP; n0 = min(int(s), len(HOLD) - 2); f = s - n0
    for S, x, off, c in (("R", 1, 0.0, 0), ("L", -1, 2.3, 1)):
        e = f * f * (3 - 2 * f); m = HOLD[n0][c] * (1 - e) + HOLD[n0 + 1][c] * e; between = math.sin(math.pi * f) ** 2; lift = m * (1 - .8 * between) + between * .8 * (.5 - .5 * math.cos(2 * math.pi * f * (1 if n0 % 2 else 2) + off)); reach = HOLD[n0][2] * (1 - e) + HOLD[n0 + 1][2] * e
        big = float(np.interp(a, [1.4, 3, 6, 70, 88], [.80, .85, 1, .95, .92])); th = math.radians(14 + 145 * lift * big); swing = math.sin(2 * math.pi * ph + (math.pi if x > 0 else 0)) * (.55 * (1 - lift) + .25 * run); v = np.array([x * math.sin(th) * .95, .10 + reach + swing, -math.cos(th)]); v /= np.linalg.norm(v)
        sh = p.J["arm" + S] + np.array([0, .03 * u + lean * .006, sh_z + .025 * u * lift]); bend = .92 - .20 * (1 - lift) * run - .07 * abs(math.sin(w * .5 + off)); q["hand" + S] = tuple(sh + v * A * bend); q["elbow" + S] = (x * (.5 + .4 * lift), -1 + .5 * lift, -.4); fi = v + np.array([x * .15, .15, .25 * lift]); q["fingers" + S] = tuple(fi); q["palm" + S] = (-x * (1 - lift), .5 + .5 * lift, .1); q["curl" + S] = tuple(np.array([.12, .10, .12, .17, .22]) * (1.7 - 1.2 * lift)); q["spread" + S] = lift
    q["shrug"] = (5 + 4 * leap, 5 + 4 * leap); back = float(np.interp(i, KEY, [2, 4, 16, 14, 8, 6, 12, 8, 10, 15])); q["look"] = (-4 + 5 * math.sin(i * .31), back, 6 * math.sin(w * .5 + .4)); return q


def thread(p, W, S):
    """Three turns of red cotton round the right wrist, lying on the skin S."""
    at = lambda b, j: W[IX[b]][:3, :3] @ p.J[j] + W[IX[b]][:3, 3]; w = at("foreR", "handR"); e = at("foreR", "foreR"); d = (w - e) / np.linalg.norm(w - e); u = np.cross(d, [.3, .5, .8]); u /= np.linalg.norm(u); v = np.cross(d, u); n = 150; t = np.arange(n) / n; an = t * 6 * math.pi; off = -.030 * p.u + .010 * p.u * (t - .5) + .0012 * np.sin(an * 1.3); P = []
    for a_, o in zip(an, off):
        r_ = S - w; h = r_ @ d; ok = np.abs(h - o) < .010 * p.u; R = r_[ok] - np.outer(h[ok], d); m = np.linalg.norm(R, axis=1); dr = math.cos(a_) * u + math.sin(a_) * v; near = (R @ dr > .93 * m) & (m < .05 * p.u); P.append(w + d * o + dr * ((np.percentile(m[near], 90) if near.any() else .027 * p.u) + .0014 * p.u))
    P = np.array(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; O = P - w; O -= T * (O * T).sum(1)[:, None]; O /= np.linalg.norm(O, axis=1)[:, None]; B = np.cross(T, O); k = np.linspace(0, 2 * math.pi, 7)[:-1]; tv = (P[:, None] + .0024 * p.u * (np.cos(k)[None, :, None] * O[:, None] + np.sin(k)[None, :, None] * B[:, None])).reshape(-1, 3); a, b = np.meshgrid(np.arange(n - 1), np.arange(6), indexing="ij"); a, b = a.ravel(), b.ravel(); b2 = (b + 1) % 6; return tv, np.stack([a * 6 + b, a * 6 + 6 + b, a * 6 + 6 + b2, a * 6 + b2], 1)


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
