"""One head with everything on it, in head space: py/bin/python people/headbuild.py seat [cell]   writes people/cache/fullhead<seat>.npz
keys: v f rest cd lip ang  d_<expression> (moves)  ev ef ea (eyes, right then left)  tv tf tk (teeth, tongue)  piv"""
import sys, time
import numpy as np
import core, face, cast, skin
from body import IX


def teeth(m, p):
    """Two rows of teeth, gums and a tongue, on the arc of the mouth. kind 0 tooth, 1 gum, 2 tongue; low = moves with the jaw."""
    V, F, K, L, n = [], [], [], [], 0; r = np.random.default_rng(p.seed + 12)
    def blob(c, s, ax, kind, low, e=3.2):
        nonlocal n
        a = np.linspace(0, 2 * np.pi, 14, endpoint=False); b = np.linspace(-np.pi / 2 + .05, np.pi / 2 - .05, 8); B, A = np.meshgrid(b, a, indexing="ij"); f = lambda x: np.sign(x) * np.abs(x) ** (2 / e); q = np.stack([f(np.cos(B)) * f(np.cos(A)) * s[0], f(np.cos(B)) * f(np.sin(A)) * s[1], f(np.sin(B)) * s[2]], -1).reshape(-1, 3); q = q @ np.array(ax) + c; i = np.arange(14); V.append(q); F.append(np.concatenate([np.stack([j * 14 + i, j * 14 + (i + 1) % 14, (j + 1) * 14 + (i + 1) % 14, (j + 1) * 14 + i], 1) for j in range(7)]) + n); K.append(np.full(len(q), kind)); L.append(np.full(len(q), low)); n += len(q)
    w = [.0043, .0034, .0038, .0035, .0034, .0048, .0046]; wear = .8 if p.age > 70 else 1
    for low in (0, 1):
        x0 = 0
        for i in range(7):
            hw = w[i] * (.80 if low and i < 2 else .95) * .98; x = x0 + hw; x0 += 2 * hw + .0001
            for s in (1, -1):
                y = m["my"] - .0125 - (x / .024) ** 2 * .0145 - low * .0012; sl = np.arctan2((x / .024 ** 2) * 2 * .0145, 1); ax = np.array([[np.cos(sl), -np.sin(sl) * s, 0], [np.sin(sl) * s, np.cos(sl), 0], [0, 0, 1]]); hz = (.0046 if i in (0, 2) else .0041) * (.92 if low else 1) * wear; z = m["mz"] + (.0030 if not low else -.0062) + r.normal(0, .00025); blob((s * x, y + r.normal(0, .0002), z), (hw, .0030, hz), ax, 0, low); blob((s * x, y - .0008, z + (.0062 if not low else -.0060)), (hw * 1.15, .0036, .0040), ax, 1, low, 2.4)
    blob((0, m["my"] - .030, m["mz"] - .0085), (.0175, .0200, .0050), np.eye(3), 2, 1, 2.2); return np.concatenate(V), np.concatenate(F), np.concatenate(K), np.concatenate(L)


def build(k, h=.0015):
    p = cast.person(k); f = p.face; m = face.marks(f); P, G = p.parts(head=True, fine=True, hands="simple"); b = P[:, 21].astype(int); P = P[(P[:, 19] == 0) & ~np.isin(b, [IX[x] for x in ("hips", "spine")])]; Q = P.copy(); s = p.hs
    lo = np.array([-.098, -.118, -.190]) * s + p.hc; hi = np.array([.098, .140, .142]) * s + p.hc; V, F = core.mesh(P, G, lo, hi, h * s, 2); X = (V - p.hc) / s; ok = (X[:, 2] > -.184); V, F, u = core.keep(V, F, ok); X = X[u]; N = core.normals(V, F); on = X[:, 2] > -.105; cr = np.where(on, face.lines(X, f), 0); old = min(1, max(0, (p.age - 40) / 35))
    if old > 0:                                                                     # rings and slack skin on the neck
        z = X[:, 2]; a = np.arctan2(X[:, 0], X[:, 1] + .02); r = np.random.default_rng(k); nb = 0
        for z0 in (-.118, -.134, -.151, -.166):
            zz = z0 + .006 * np.cos(a * 1.3 + r.normal(0, .3)) + .0015 * np.sin(a * 5 + r.uniform(0, 6)); nb = nb + np.exp(-((z - zz) / .0016) ** 2) * r.uniform(.5, 1) - .4 * np.exp(-((z - zz - .0035) / .0020) ** 2)
        cr = cr - .0011 * old * nb * (X[:, 1] > -.02) * (z < -.106)
    Y = face.shut(X + N * cr[:, None], f, .9 if k != 5 else .6); rest = X.copy(); C, lip, scalp = skin.head(X, p, -cr); out = {}
    for n in ("jaw", "smile", "blink", "brow", "oo"):
        out["d_" + n] = (face.express(Y, f, **{n: 1.}) - Y).astype(np.float32)
    A = lambda Z: face.asym(Z, k, .0011); base = A(Y); out.update(v=base, f=F, rest=rest, cd=C, lip=lip, scalp=scalp); ev = [face.eyeball(m, x) for x in (1, -1)]; e0 = [A(m["eye"][None] * (x, 1, 1))[0] - m["eye"] * (x, 1, 1) for x in (1, -1)]
    out.update(ev=np.stack([q[0] + o for q, o in zip(ev, e0)]), ef=ev[0][1], ea=ev[0][3], ec=np.stack([m["eye"] * (x, 1, 1) + o for x, o in zip((1, -1), e0)])); tv, tf, tk, tl = teeth(m, p); out.update(tv=tv, tf=tf, tk=tk, tl=tl, dt=(face.express(tv + (0, .02, 0), f, jaw=1.) - tv - (0, .02, 0)) * 0 + jawmove(tv) * tl[:, None], hc=p.hc, hs=p.hs); return out


def jawmove(X):
    a = np.radians(17); py, pz = X[:, 1] - .004, X[:, 2] + .004; c, s = np.cos(a), np.sin(a); return np.stack([0 * py, py * c + pz * s - py, -py * s + pz * c - pz], 1)


if __name__ == "__main__":
    k = int(sys.argv[1]); t = time.time(); o = build(k, float(sys.argv[2]) if len(sys.argv) > 2 else .0015); np.savez(f"people/cache/fullhead{k}.npz", **o); print(k, "head", len(o["v"]), "%.1f s" % (time.time() - t), flush=True)
