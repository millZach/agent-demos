"""Models people of every age and the animals from smooth-blended limbs, and saves them as meshes. Runs on the farm's processor:
  python tools/farm.py --who time -- py/bin/python time/bake_bodies.py [people|animals]
Writes assets/time/people.npz and animals.npz: name_v (points), name_f (triangles), name_c (region: 0 skin 1 hair 2 shirt 3 trousers 4 thread 5 eye/mouth 6 light fur 7 dark), one set per name.
Bodies face +y, z up, feet at 0."""
import sys, os, math, time
import numpy as np
from skimage import measure

OUT = "/root/work/wideopen/assets/time"; os.makedirs(OUT, exist_ok=True)


def rot(ax, d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


class Body:
    """A list of round cones and ellipsoids, blended smoothly."""
    def __init__(s): s.p = []
    def cone(s, a, b, ra, rb, reg, k=.03): s.p.append(("c", np.array(a, float), np.array(b, float), ra, rb, reg, k))
    def ball(s, c, r, R, reg, k=.03): s.p.append(("e", np.array(c, float), np.array(r, float), np.array(R, float), 0, reg, k))
    def cut(s, c, r, R, k=.02): s.p.append(("x", np.array(c, float), np.array(r, float), np.array(R, float), 0, -1, k))

    def field(s, res):
        lo = np.full(3, 9.); hi = -lo
        for t, a, b, c, d, reg, k in s.p:
            if t == "c": m = max(c, d); lo = np.minimum(lo, np.minimum(a, b) - m); hi = np.maximum(hi, np.maximum(a, b) + m)
            elif t == "e": lo = np.minimum(lo, a - b.max()); hi = np.maximum(hi, a + b.max())
        lo -= 3 * res; hi += 3 * res; n = np.ceil((hi - lo) / res).astype(int) + 1; F = np.full(n, 1.0, np.float32)
        for t, a, b, c, d, reg, k in s.p:
            if t == "c": m = max(c, d) + .09; l, h = np.minimum(a, b) - m, np.maximum(a, b) + m
            else: m = b.max() + .09; l, h = a - m, a + m
            i0 = np.clip(((l - lo) / res).astype(int), 0, n); i1 = np.clip(((h - lo) / res).astype(int) + 2, 0, n); sl = tuple(slice(p, q) for p, q in zip(i0, i1))
            g = [lo[j] + res * np.arange(i0[j], i1[j]) for j in range(3)]; P = np.stack(np.meshgrid(*g, indexing="ij"), -1).astype(np.float32); D = s.dist((t, a, b, c, d), P); f = F[sl]
            if t == "x": h_ = np.maximum(k - np.abs(-D - f), 0) / k; F[sl] = np.maximum(f, -D) + h_ * h_ * k * .25
            else: h_ = np.maximum(k - np.abs(D - f), 0) / k; F[sl] = np.minimum(f, D) - h_ * h_ * k * .25
        return F, lo

    @staticmethod
    def dist(q, P):
        t, a, b, c, d = q
        if t == "c":
            ba = b - a; l2 = ba @ ba + 1e-9; u = np.clip(((P - a) @ ba) / l2, 0, 1); return np.linalg.norm(P - a - u[..., None] * ba, axis=-1) - (c + (d - c) * u)
        L = (P - a) @ c; k0 = np.linalg.norm(L / b, axis=-1); k1 = np.linalg.norm(L / (b * b), axis=-1) + 1e-9; return k0 * (k0 - 1) / k1

    def mesh(s, res):
        F, lo = s.field(res); v, f, _, _ = measure.marching_cubes(F, 0.0, spacing=(res,) * 3); v = v + lo; f = f[:, ::-1]; best = np.full(len(v), 9., np.float32); c = np.zeros(len(v), np.int8)
        for t, a, b, cc, d, reg, k in s.p:
            if t == "x": continue
            D = s.dist((t, a, b, cc, d), v); m = D < best; best[m] = D[m]; c[m] = reg
        return v.astype(np.float32), f.astype(np.int32), c


AG = [0, 1, 2, 4, 8, 13, 18, 35, 55, 70, 85]
HT = [.5, .76, .88, 1.05, 1.30, 1.57, 1.72, 1.74, 1.72, 1.68, 1.62]


def human(age, ph, look=0.0, joy=0.0, seed=0, robe=False):
    """ph: place in the stride, 0 to 1. look: head turn in degrees (plus = to its left). joy: how high the arms swing, 0 to 1."""
    H = np.interp(age, AG, HT); hr = np.interp(age, [0, 1, 4, 10, 18, 85], [.078, .084, .091, .098, .106, .104]); leg = np.interp(age, [0, 1, 4, 10, 18, 85], [.33, .37, .42, .46, .48, .475]) * H
    fat = np.interp(age, [0, 1, 4, 9, 14, 20, 35, 55, 75, 88], [1.45, 1.4, 1.15, .95, .90, 1.0, 1.06, 1.14, 1.04, .98]) * H / 1.72; run = np.interp(age, [0, 1.5, 3, 5, 9, 14, 20, 40, 60, 85], [.3, .35, .7, 1., 1., .8, .6, .5, .4, .25]); r = np.random.default_rng(seed)
    lean = np.interp(age, [0, 2, 6, 20, 50, 70, 88], [4, 6, 13, 6, 4, 9, 16]); w = 2 * math.pi * ph; B = Body(); F = np.array([0, 1., 0]); U = np.array([0, 0, 1.]); X = np.array([1., 0, 0])
    tw = 9 * math.sin(w) * (.5 + run); hip = np.array([0, 0, leg * (.985 - .035 * run) + .018 * H * run * math.cos(2 * w)]); Rp = rot("z", tw) @ rot("x", -lean); Rc = rot("z", -tw * .8) @ rot("x", -lean - np.interp(age, [60, 88], [0, 12])); torso = H - leg - 2.05 * hr - .035 * H
    ch = hip + Rp @ np.array([0, 0, torso * .52]); nk = ch + Rc @ np.array([0, 0, torso * .52]); sh = .118 * H * np.interp(age, [0, 5, 18], [.92, .90, 1.]); hw = .052 * H
    # trunk in its shirt
    B.ball(hip + Rp @ [0, -.004 * H, .02 * H], [.098 * fat * 1.72, .073 * fat * 1.72, .085 * H], Rp, 3, .05); B.ball(hip + Rp @ [0, .0, torso * .30], [.088 * fat * 1.72, .066 * fat * 1.72, torso * .30], Rp, 2, .06)
    B.ball(ch + Rc @ [0, .004 * H, torso * .16], [.098 * fat * 1.72, .069 * fat * 1.72, torso * .34], Rc, 2, .06); B.cone(ch + Rc @ [-sh * .62, 0, torso * .40], ch + Rc @ [sh * .62, 0, torso * .40], .040 * H, .040 * H, 2, .05)
    if robe: B.cone(hip + Rp @ [0, 0, -.02 * H], [0, -.01, leg * .34], .092 * H, .135 * H, 3, .06)
    # neck and head
    Rh = rot("z", look) @ rot("x", 7 * joy + 2 - lean * .3); hc = nk + Rc @ [0, .012 * H, .030 * H] + Rh @ [0, .10 * hr, 1.02 * hr]; B.cone(nk + Rc @ [0, -.006 * H, -.02 * H], hc + Rh @ [0, -.25 * hr, -.45 * hr], .031 * H * (.8 + .2 * fat), .029 * H, 0, .025); E = lambda x, y, z: hc + Rh @ (np.array([x, y, z]) * hr)
    baby = np.interp(age, [0, 6, 16], [1, .5, 0]); old = np.interp(age, [45, 85], [0, 1])
    B.ball(E(0, -.10, .18), [.80 * hr, .97 * hr, .86 * hr], Rh, 0, .03); B.ball(E(0, .26, -.36), [.60 * hr, .60 * hr, .66 * hr], Rh, 0, .04); B.ball(E(0, .60, -.80 + .08 * baby), [.24 * hr, .22 * hr, .20 * hr], Rh, 0, .035)  # skull, jaw, chin
    for e in (-1, 1):
        B.ball(E(e * .40, .52, -.28), [.25 * hr, .22 * hr, .22 * hr * (1 + .15 * joy)], Rh, 0, .03); B.ball(E(e * .80, -.02, -.10), [.07 * hr, .17 * hr, .27 * hr], Rh, 0, .008)
        B.cut(E(e * .33, .98, .05), [.17 * hr, .16 * hr, .11 * hr], Rh, .02); B.ball(E(e * .32, .74, .045), [.12 * hr, .11 * hr, .085 * hr], Rh, 5, .004)
    B.cone(E(0, .82, .10), E(0, 1.02 - .1 * baby, -.22), .055 * hr, .115 * hr, 0, .018); B.cut(E(0, .93, -.56), [.30 * hr, .16 * hr, (.05 + .08 * joy) * hr], Rh, .012); B.ball(E(0, .76, -.55), [.24 * hr, .08 * hr, .07 * hr], Rh, 8, .004)
    # hair: dark curls that grow, then thin and whiten
    hl = np.interp(age, [0, 1, 3, 8, 14, 30, 60, 85], [.0, .05, .3, .55, .8, .9, .75, .55]); sway = rot("x", -14 * run * math.cos(2 * w))
    B.ball(E(0, -.20, .30), [.88 * hr, .98 * hr, .85 * hr], Rh, 1, .02); B.cut(E(0, .95, -.12), [.62 * hr, .62 * hr, .78 * hr], Rh, .02); n = int(10 + 34 * hl)
    for i in range(n):
        a = r.uniform(-2.35, 2.35); z = r.uniform(-.95 * hl - .1, .85); q = np.array([math.sin(a) * .92, -math.cos(a) * .98 - .12, z]); q[:2] *= 1 - .25 * max(0, z) ** 2
        if abs(a) > 2.0 and z < .35: continue
        B.ball(hc + Rh @ (sway @ (q * hr)), np.array([.19, .19, .22]) * hr * r.uniform(.75, 1.2), Rh, 1, .02)
    # legs
    for e in (-1, 1):
        p = w + (0 if e > 0 else math.pi); sw = (24 + 26 * run) * math.sin(p) + 6 * run; kn = 8 + (30 + 62 * run) * max(0, math.sin(p + 1.15)) ** 1.5 + (14 if age < 2 else 0); toe = 14 * math.sin(p + .3) - 4; Rt = Rp @ rot("x", sw); Rk = Rt @ rot("x", -kn); th, sn = leg * .50, leg * .455
        a = hip + Rp @ [e * hw, 0, -.01 * H]; k = a + Rt @ [0, 0, -th]; f = k + Rk @ [0, 0, -sn]; g = fat * 1.72 / H if H else 1; B.cone(a, k, .050 * H * g ** .8, .035 * H * g ** .5, 3, .025); B.cone(k, k + (f - k) * .5, .034 * H * g ** .5, .031 * H * g ** .5, 3, .02)
        B.cone(k + (f - k) * .5, f + (k - f) * .12, .032 * H * g ** .5, .026 * H, 3, .012); B.cone(f + (k - f) * .16, f, .017 * H, .0165 * H, 0, .01); Rf = Rk @ rot("x", toe); B.cone(f + Rf @ [0, -.018 * H, -.012 * H], f + Rf @ [0, .075 * H, -.026 * H], .018 * H, .0165 * H, 0, .015); B.cone(f + Rf @ [e * .008 * H, .07 * H, -.026 * H], f + Rf @ [e * .010 * H, .098 * H, -.028 * H], .016 * H, .010 * H, 0, .015)
    # arms
    for e in (-1, 1):
        p = w + (math.pi if e > 0 else 0); fw = (16 + 30 * run) * math.sin(p) + 6; ab = 12 + 34 * joy * (.6 + .4 * math.sin(p + 1 + seed)) + (52 if age < 2 else 0) * (1 - .3 * math.sin(p)); el = 18 + 62 * run * (.6 + .4 * math.sin(p)) + (30 if age < 2 else 0)
        if joy > .8 and e == (1 if seed % 2 else -1): ab, fw, el = 118 + 18 * math.sin(p), 20, 28
        Ra = Rc @ rot("y", -e * ab) @ rot("x", fw); Rl = Ra @ rot("z", -e * 14) @ rot("x", el); ua, fa = .165 * H, .142 * H; g = (fat * 1.72 / H) ** .6; a = ch + Rc @ [e * sh, 0, torso * .385]; k = a + Ra @ [0, 0, -ua]; f = k + Rl @ [0, 0, -fa]
        B.cone(a, k, .034 * H * g, .026 * H * g, 2, .03); B.cone(k, k + (f - k) * .34, .0275 * H * g, .026 * H * g, 2, .012); B.cone(k + (f - k) * .3, f, .0215 * H * g, .0150 * H * g, 0, .008)
        if e > 0 and age > 14 and not robe: B.cone(f + (k - f) * .055, f + (k - f) * .10, .0162 * H * g, .0166 * H * g, 4, .002)
        o = f + Rl @ [0, .003 * H, -.030 * H]; B.ball(o, [.012 * H, .023 * H, .031 * H], Rl, 0, .012)
        for j in range(4):
            y = (j - 1.5) * .0125 * H; c = 16 + 7 * j; q = f + Rl @ [0, y, -.052 * H]; m = q + Rl @ rot("x", (j - 1.5) * 5) @ rot("y", e * c * .5) @ [0, 0, -.026 * H]; t = m + Rl @ rot("x", (j - 1.5) * 6) @ rot("y", e * c) @ [0, 0, -.022 * H]; B.cone(q, m, .0062 * H, .0056 * H, 0, .004); B.cone(m, t, .0056 * H, .0046 * H, 0, .003)
        q = f + Rl @ [0, .017 * H, -.018 * H]; m = q + Rl @ [-e * .008 * H, .020 * H, -.022 * H]; B.cone(q, m, .0075 * H, .0064 * H, 0, .008); B.cone(m, m + Rl @ [-e * .002 * H, .008 * H, -.020 * H], .0062 * H, .0050 * H, 0, .003)
    return B, H


def jaguar(ph):
    """A gallop. About 1.5 m nose to rump."""
    B = Body(); w = 2 * math.pi * ph; st = math.sin(w); z = .62 + .07 * math.cos(w + .4); bend = 16 * st
    hp = np.array([0, -.42 - .07 * st, z + .01]); mid = np.array([0, 0, z + .03 - .06 * st]); sh = np.array([0, .44 + .07 * st, z]); I = np.eye(3)
    B.cone(hp, mid, .155, .145, 0, .09); B.cone(mid, sh, .15, .175, 0, .09); B.ball((mid + sh) / 2 - [0, 0, .05], [.13, .30, .15], I, 6, .09); B.ball(hp + [0, -.02, .0], [.145, .19, .165], I, 0, .08)
    nk = sh + [0, .27, .13 - .02 * st]; B.cone(sh + [0, .06, .05], nk, .135, .105, 0, .07); hd = nk + [0, .10, .03]; B.ball(hd, [.098, .118, .092], I, 0, .05); B.cone(hd + [0, .06, -.02], hd + [0, .165, -.045], .064, .048, 0, .03); B.ball(hd + [0, .15, -.075], [.044, .062, .026], I, 6, .02); B.ball(hd + [0, .212, -.030], [.022, .014, .014], I, 7, .006)
    for e in (-1, 1): B.ball(hd + [e * .070, -.035, .088], [.030, .014, .032], rot("y", e * 20), 7, .012); B.ball(hd + [e * .047, .095, .024], [.013, .012, .011], I, 5, .003)
    for e in (-1, 1):
        d = .06 * e
        a = sh + [e * .085, 0, -.05]; q = 58 * math.sin(w + d + .2) + 6; k = a + rot("x", q) @ [0, 0, -.25]; bd = 26 + 62 * max(0, math.cos(w + d + .3)); f = k + rot("x", q - 18 - bd * .55 + 16) @ [0, 0, -.23]; B.cone(a, k, .082, .052, 0, .05); B.cone(k, f, .050, .034, 0, .03); B.cone(f, f + rot("x", q * .6 + 30) @ [0, .03, -.075], .036, .042, 6, .03)
        a = hp + [e * .085, -.02, -.04]; q = -52 * math.sin(w + d - .1) + 4; k = a + rot("x", q + 24) @ [0, 0, -.25]; f = k + rot("x", q - 44) @ [0, 0, -.22]; t = f + rot("x", q + 12) @ [0, 0, -.15]; B.cone(a, k, .100, .058, 0, .05); B.cone(k, f, .052, .031, 0, .03); B.cone(f, t, .030, .029, 0, .02); B.cone(t, t + rot("x", q * .5) @ [0, .055, -.02], .034, .036, 6, .02)
    p = hp + [0, -.16, .06]; an = -20 + 22 * math.cos(w)
    for j in range(7): q = p + rot("x", an) @ [0, -.115, .0]; B.cone(p, q, .036 - .002 * j, .034 - .002 * j, 7 if j > 4 else 0, .02); p = q; an += 13 * math.cos(w - .55 * j)
    return B


def whale(ph):
    """A humpback, 10 m long, tail beating."""
    B = Body(); w = 2 * math.pi * ph; y = np.linspace(4.9, -4.6, 15); u = (4.9 - y) / 9.5; z = .55 * u ** 2.2 * np.sin(w - 2.6 * u); r = np.interp(u, [0, .06, .18, .34, .5, .7, .86, 1], [.30, .62, .98, 1.12, 1.02, .62, .30, .17]); P = np.stack([0 * y, y, z], 1); I = np.eye(3)
    for i in range(14): B.cone(P[i], P[i + 1], r[i], r[i + 1], 0, .35)
    B.ball([0, 3.1, z[2] - .42], [.72, 1.9, .60], I, 6, .35); B.ball([0, 1.6, -.36], [.80, 2.2, .72], I, 6, .35); B.cone([0, -1.55, z[9] + .55], [0, -1.95, z[9] + .95], .24, .05, 0, .3)
    t = P[-1]; a = math.degrees(math.atan2(z[-1] - z[-2], y[-2] - y[-1])) + 26 * math.cos(w - 2.9)
    for e in (-1, 1):
        R = rot("x", -a * .8); q = t.copy()
        for j in range(6): d = np.array([e * .36, -.10 - .055 * j, .02]); n = q + R @ d; B.ball((q + n) / 2, [.26, .40 - .055 * j, .075], R @ rot("z", -e * 22), 0, .10); q = n
        s = np.array([e * .82, 2.25, -.35]); q = s; fl = 24 * math.sin(w + .5)
        for j in range(8): R2 = rot("y", e * (28 + fl + 3 * j)) ; d = R2 @ [e * .42, -.15 - .035 * j, 0]; n = q + d; B.ball((q + n) / 2, [.32, .36 - .026 * j, .085], R2 @ rot("z", -e * 18), 6 if j > 1 else 0, .10); q = n
    return B


def save(name, items):
    d = {}
    for k, (v, f, c) in items.items(): d[k + "_v"], d[k + "_f"], d[k + "_c"] = v, f, c
    np.savez(f"{OUT}/.{name}.npz", **d); os.replace(f"{OUT}/.{name}.npz", f"{OUT}/{name}.npz"); print(name, len(items), "meshes,", sum(len(x[0]) for x in items.values()), "points", flush=True)


if __name__ == "__main__":
    what = sys.argv[1:] or ["animals", "strand", "us"]; t0 = time.time()
    if "animals" in what:
        it = {}
        for i in range(12): it[f"jaguar{i:02d}"] = jaguar(i / 12).mesh(.024); it[f"whale{i:02d}"] = whale(i / 12).mesh(.15)
        save("animals", it); print(f"{time.time() - t0:.0f} s", flush=True)
    if "strand" in what:         # small people for the vine: 14 ages x 6 places in the stride
        it = {}
        for a, age in enumerate([1.2, 3, 5, 8, 12, 16, 21, 28, 36, 45, 55, 65, 75, 84]):
            for i in range(6): b, H = human(age, i / 6, look=(-1) ** i * 25, joy=(.3, .9, .5, 1, .4, .8)[i], seed=a * 7 + i, robe=(a * 3 + i) % 5 == 0); it[f"p{a:02d}_{i}"] = b.mesh(H / 72)
        save("strand", it); print(f"{time.time() - t0:.0f} s", flush=True)
    if "us" in what:             # stand-ins for our own trail: 48 ages
        it = {}
        for i in range(48):
            age = 1 + 83 * (i / 47) ** 1.25; b, H = human(age, (i * .083 * 1.0) % 1, look=38, joy=.45 + .4 * math.sin(i * .5), seed=1); it[f"u{i:03d}"] = b.mesh(H / 110)
        save("us", it); print(f"{time.time() - t0:.0f} s", flush=True)
