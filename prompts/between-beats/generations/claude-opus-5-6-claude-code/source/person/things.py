"""Processor work: eye picture, water ripple table, beads, shirt body form.   py/bin/python person/things.py [eye rings beads spray shirt]"""
import sys, time, os
import numpy as np, cv2, ictface, pose, tex
OUT = f"{ictface.HERE}/out"; S = tex.S


def eye():
    """front of the eyeball seen straight on, 2.8 cm wide: colour png, and height"""
    n = 1536; g = (np.arange(n) + .5) / n * 2.8 - 1.4; X, Y = np.meshgrid(g, -g); r = np.hypot(X, Y); a = np.arctan2(Y, X); f = lambda *k: tex.noise(np.stack(k, -1).reshape(-1, 3).astype(np.float32), (1.,) * 3, 4, int(abs(hash_))).reshape(n, n)
    def nz(x, y, z, s, o=4): return tex.noise(np.stack([np.broadcast_to(q, X.shape) for q in (x, y, z)], -1).reshape(-1, 3).astype(np.float32), (1.,) * 3, o, s).reshape(n, n)
    ri = .615; u = r / ri; ca, sa = np.cos(a), np.sin(a)
    fib = nz(ca * 26, sa * 26, u * 1.6, 1) + .7 * nz(ca * 60, sa * 60, u * 3, 2); lac = nz(ca * 7, sa * 7, u * 3.5, 3); col = u + .07 * nz(ca * 5, sa * 5, 0, 4)                                    # fibres, gaps, collarette
    base = np.array([.155, .175, .130]); warm = np.array([.26, .150, .055]); dark = np.array([.030, .032, .028]); C = base[None, None] * (1 + .55 * fib[..., None]) * (1 + .35 * lac[..., None]); w = S(.68, .38, col) * .85; C = C * (1 - w[..., None]) + warm * (1 + .5 * fib[..., None]) * w[..., None]
    C *= (1 - .45 * S(.04, 0, np.abs(col - .46)) * 0)[..., None]; k = np.clip(S(.80, 1.0, u + .05 * lac), 0, 1); C = C * (1 - .86 * k[..., None]) + dark * .86 * k[..., None]; spots = S(.25, .55, nz(X * 9, Y * 9, 3, 6, 2)) * .5; C *= (1 - spots)[..., None]
    pu = S(.265, .245, u + .006 * lac); C = np.clip(C, .004, 1) * (1 - pu[..., None]) + .002 * pu[..., None]
    sc = np.array([.70, .635, .585]) * (1 + .035 * nz(X * 3, Y * 3, 1, 8)[..., None]); far = S(.75, 1.35, np.abs(X)); sc = sc * (1 - far[..., None] * np.array([.03, .22, .26])); wx, wy = X + .10 * nz(X * 4, Y * 4, 2, 9), Y + .10 * nz(X * 4, Y * 4, 5, 10)
    for sd, fr, wd, st in ((11, 3.2, .030, .55), (12, 5.5, .035, .40), (13, 9., .05, .25)):
        v = np.abs(nz(wx * fr * .45, wy * fr, sd, sd, 2)); m = S(wd, 0, v) * S(.62, 1.15, r) * st * S(-.3, .4, nz(X * 2, Y * 2, sd, 20 + sd)); sc = sc * (1 - m[..., None] * np.array([.10, .72, .72]))
    edge = S(ri - .045, ri + .06, r + .012 * nz(ca * 4, sa * 4, 0, 30)); C = C * (1 - edge[..., None]) + sc * edge[..., None]; sr = np.where(C <= .0031308, C * 12.92, 1.055 * np.maximum(C, 1e-6) ** (1 / 2.4) - .055); cv2.imwrite(f"{OUT}/eye.png", (np.clip(sr, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1])
    h = (.5 * fib + .5 * lac) * S(1, .9, u); cv2.imwrite(f"{OUT}/eye_h.png", (np.clip(h * .25 + .5, 0, 1) * 65535).astype(np.uint16))


def rings():
    """height of the water (cm) after the drop has hit: linear water waves, h(r, time), 0..40 cm, 0..4 s"""
    from scipy.special import j0
    k = np.linspace(.05, 16, 1600); dk = k[1] - k[0]; g, sig = 981., 72.; w = np.sqrt(g * k + sig * k ** 3); r = np.linspace(0, 40, 1024); t = np.linspace(0, 4, 960); a = .42; J = j0(np.outer(k, r)); src = np.exp(-(k * a) ** 2 / 4) * k * a * a / 2 * dk
    h = np.empty((len(t), len(r)))
    for i, q in enumerate(t):
        h[i] = -(src * np.exp(-.010 * k * k * q - .10 * q) * (np.cos(w * q) * .35 + np.sin(w * q) * .8)) @ J
    h *= 1.15; h *= 1 + np.minimum(r, 30)[None] / 4 * np.clip(t / .3, 0, 1)[:, None]; print("ring height", [(round(t[i], 2), round(float(abs(h[i]).max()), 3)) for i in (0, 12, 60, 240, 600)]); np.save(f"{OUT}/rings.npy", h.astype(np.float32)); cv2.imwrite(f"{OUT}/rings.png", (np.clip(h / .8 + .5, 0, 1) * 65535).astype(np.uint16)[::-1])


def beads():
    """a few real drops on forehead, temple, cheek: flat domes; one has run down and left a wet trail (trail.npy, read by tex.py). Neutral head coordinates, then placed"""
    import hair
    from scipy.spatial import cKDTree
    g = np.random.default_rng(301); P, F, A = [], [], []; V, T = hair.V, hair.T; V_ = ictface.mix(pose.ids(), pose.REST).astype(float); VN = pose.normals(V_, T); tgt = pose.frame()["w"] @ V[pose.frame()["tri"]]; dn = pose.down(); ng, nr = 48, 18; an = np.arange(ng) / ng * 2 * np.pi; tree = cKDTree(hair._s); nor = hair._n
    q = V[:9409][np.argmin(((V[:9409] - [-5.75, 4.9, 6.2]) ** 2).sum(1))].copy(); path = [q.copy()]; ph = g.random(3) * 6.28               # the way of the drop that ran down
    for k in range(150):
        c = k * .05; m = nor[tree.query(q)[1]]; w = dn + np.array([.30 * np.sin(c * 1.5 + ph[0]) + .16 * np.sin(c * 3.9 + ph[1]) - .10, 0, 0]); w = w - m * (w @ m); q = q + .05 * w / np.linalg.norm(w); i = tree.query(q, k=5)[1]; m = nor[i].mean(0); m /= np.linalg.norm(m); q = q - m * ((q - hair._s[i]) @ m).mean(); path.append(q.copy())
        if q[1] < -2.6: break
    np.save(f"{OUT}/trail.npy", np.array(path)); print("trail", path[0], path[-1], "nearest to the target", np.linalg.norm(np.array(path) - tgt, axis=1).min()); e = path[-1]
    spots = [(-3.6, 7.0, .175), (-2.0, 7.9, .115), (-.5, 7.25, .20), (-5.3, 5.75, .14), (-6.35, 3.0, .175), (-3.1, -3.0, .19), (-2.2, -5.0, .14), (-4.7, -4.1, .16), (1.7, 6.6, .14), (e[0], e[1], .19)]
    big = len(spots); gm = np.random.default_rng(77)                                                                          # very small ones in loose groups between them and on the bridge of the nose
    for (x0, y0, w0, h0), c0 in (((-2.9, 7.45, .75, .45), 9), ((-1.35, 7.0, .55, .50), 7), ((.75, 6.9, .70, .45), 6), ((-.25, 4.3, .28, .55), 5), ((-.1, 3.0, .28, .55), 5)):
        for x1, y1, s1 in zip(gm.normal(x0, w0 * .6, c0), gm.normal(y0, h0 * .6, c0), .020 + .030 * gm.random(c0) ** 1.6):
            if all(np.hypot(x1 - q[0], y1 - q[1]) > 1.5 * (s1 + q[2]) + .03 for q in spots): spots.append((x1, y1, s1))
    for a, (x0, y0, s) in enumerate(spots):
        i, w = pose.hit(V, T, np.array([x0, y0])); c = w @ V_[T[i]]; z = w @ VN[T[i]]; z /= np.linalg.norm(z); d = dn - z * (dn @ z); d /= np.linalg.norm(d) + 1e-9; e = np.cross(z, d); run = a == big - 1; flat = 1. if run else .76; ph = g.random(3) * 6.28; b = len(P); top = np.radians(78 if run else 62 if s > .1 else 68)
        for j in range(nr + 1):
            th = j / nr * top; rr = np.sin(th) / np.sin(top); hh = flat * (np.cos(th) - np.cos(top)) / np.sin(top)
            for u in an:
                wb = 1 + .10 * np.sin(2 * u + ph[0]) + .07 * np.sin(3 * u + ph[1]) + .03 * np.sin(5 * u + ph[2]); x, y = np.cos(u) * rr * s * wb, np.sin(u) * rr * s * wb; y *= (1.10 if y > 0 else (1.35 if run else 1.22)); x *= 1 - (.12 if run else .10) * np.clip(-y / s, 0, 1.9) / 1.9; P.append(c + e * x + d * y + z * (hh * s * (1 + .16 * np.clip(y / s, -1, 1)) - (.0 if run else min(.004, s * .04)) - min(.02, s * .2) * (j == nr)))
        for j in range(nr):
            for u in range(ng): F.append((b + j * ng + u, b + j * ng + (u + 1) % ng, b + (j + 1) * ng + (u + 1) % ng, b + (j + 1) * ng + u))
        F.append(tuple(b + u for u in range(ng))[::-1]); A += [np.linalg.norm(w @ V[T[i]] - tgt)] * ((nr + 1) * ng)
    P = np.array(P); f0 = P[np.array([f for f in F if len(f) == 4])]; b0 = np.array([P[f[0] // (19 * ng) * 19 * ng:][:19 * ng].mean(0) for f in F if len(f) == 4]); print("faces that look out:", ((np.cross(f0[:, 2] - f0[:, 0], f0[:, 3] - f0[:, 1]) * (f0.mean(1) - b0)).sum(1) > 0).mean()); np.savez(f"{OUT}/beads.npz", p=pose.place(P).astype(np.float32), quads=np.array([f for f in F if len(f) == 4], np.int32), caps=np.array([f for f in F if len(f) != 4], np.int32), hd=pose.weight(P).astype(np.float32), far=np.array(A, np.float32), runner=big - 1); print("drops", len(spots), "nearest", min(A))


def spray():
    """where the water sits on the rest of her face: she has just washed it. The dense drops of the close-up (skin/make.py) end 29 mm from the target; from there on the same kind of drops goes on, thinner and in loose groups. Only places and sizes (cm, view space); person/scene.py spray() sets the drops on her skin"""
    from scipy.spatial import cKDTree
    g = np.random.default_rng(512); I = pose.ids(); T = pose.tri(); V0 = ictface.mix(I, {}).astype(float); W = pose.she(); N = pose.normals(W, T); L = V0[tex.LM]; hd = pose.weight(V0); P = W[T]; box = P.reshape(-1, 3); lo, hi = [-5.6, -8.4], [8.6, 9.6]
    old = np.load(f"{OUT}/beads.npz"); q = old["p"].reshape(-1, 19, 48, 3).astype(float); oc = q[:, -1].mean(1); oR = np.linalg.norm(q[:, -1] - oc[:, None], axis=2).mean(1); run = int(old["runner"]); trail = np.load(f"{OUT}/trail.npy"); pl = np.load(f"{os.path.dirname(ictface.HERE)}/skin/out/plan.npz")["beads"] * .1
    hair = {k: cKDTree(np.load(f"{OUT}/hair_{k}.npz")["p"][::4 if k == "head" else 1]) for k in ("brows", "lashes", "side", "strand", "loose", "head")}; room = dict(brows=.10, lashes=.30, side=.16, strand=.05, loose=.06, head=.30); lips = tex.outline(L[48:60], True); eye = [L[36:42].mean(0), L[42:48].mean(0)]
    keep = [(*oc[run], oR[run] * 1.2)]; out = []                                                                          # the drop that ran down stays as it is

    def free(c, R):
        k = np.array(keep); return (np.linalg.norm(k[:, :3] - c, axis=1) > (k[:, 3] + R) * 1.16 + .004).all() and (np.hypot(pl[:, 0] - c[0], pl[:, 1] - c[1]) > (pl[:, 2] + R) * 1.16 + .003).all()

    def fits(x, y, R):
        """the place on her skin, or None where no drop belongs"""
        i, w = pose.hit(W, T, np.array([x, y])); c = w @ W[T[i]]; n = w @ N[T[i]]; n /= np.linalg.norm(n); a = w @ V0[T[i]]
        if c[2] < -9 or w @ hd[T[i]] < .985 or n[2] < .30 or n @ pose.UP < -.42 or abs(a[0]) > 6.7 or np.hypot(x, y) < 2.92 + R: return None
        if any((((a - e)[:2] / [1.75, 1.05]) ** 2).sum() < 1 for e in eye) or tex.signed(lips, a[None])[0] > -(.10 + R): return None
        if any(t.query(c)[0] < room[k] + R for k, t in hair.items()) or np.linalg.norm(trail - a, axis=1).min() < .13 + R: return None
        return c if free(c, R) else None
    for k in range(9):                                                                                                    # the large ones placed by hand stay where they were, a little smaller
        if k != run and np.hypot(*oc[k, :2]) > 2.95: keep.append((*oc[k], oR[k] * .80)); out.append(keep[-1])
    big = [np.array([x, y]) for x, y in g.uniform(lo, hi, (46, 2))]
    for n, tries, size, spread in ((130, 14000, lambda: .036 + .080 * g.random() ** 1.7, .55), (620, 30000, lambda: float(np.clip(np.exp(g.normal(np.log(.0145), .42)), .009, .030)), .42)):
        m = 0
        for _ in range(tries):
            c = big[g.integers(len(big))] + g.normal(0, spread, 2) if g.random() < .6 else g.uniform(lo, hi); R = size(); r = np.hypot(*c)
            if g.random() > .34 + .66 * np.exp(-max(r - 2.9, 0) / 1.6): continue                                       # denser near the close-up, so no edge shows
            q = fits(*c, R)
            if q is None: continue
            keep.append((*q, R)); out.append(keep[-1]); m += 1
            if m >= n: break
        print(m, "drops of", n)
    out = np.array(out, np.float32); np.savez(f"{OUT}/spray.npz", c=out[:, :3], R=out[:, 3]); print(len(out), "drops, radius", out[:, 3].min(), out[:, 3].max())


def shirt():
    """the body under the shirt and a first loose shell of cloth round it (neutral trunk coordinates)"""
    from skimage.measure import marching_cubes
    st = .62; ax = [np.arange(-40, 40.1, st), np.arange(-52, -7, st), np.arange(-17, 17.1, st)]; G = np.stack(np.meshgrid(*ax, indexing="ij"), -1); sh = G.shape[:3]; P = G.reshape(-1, 3)

    def cap(a, b, r0, r1):
        a, b = np.array(a, float), np.array(b, float); t = np.clip(((P - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(P - a - t[:, None] * (b - a), axis=1) - (r0 + (r1 - r0) * t)

    def su(a, b, k):
        h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
    def body(o):
        e = np.array([15.0, 26., 9.6]); q = P - np.array([0, -36, -2.5]); d = (np.linalg.norm(q / e, axis=1) - 1) * e.min() - o
        for s in (-1, 1):
            d = su(d, cap((s * 4, -13.2, -3.4), (s * 16.6, -18.9, -2.6), 4.5 + o, 4.6 + o), 4.); d = su(d, cap((s * 17.2, -19.6, -2.4), (s * 27, -43, 7.0), 4.7 + o, 4.1 + o), 3.); d = su(d, cap((s * 6.8, -31, 5.2), (s * 6.4, -32, 6.2), 5.2 + o, 5.2 + o), 3.)
        return d
    out = {}
    for name, o in (("body", 0.), ("cloth", 1.5 + 1.1 * np.clip((-20 - P[:, 1]) / 12, 0, 1))):
        d = body(o).reshape(sh); v, f, _, _ = marching_cubes(d.astype(np.float32), 0, spacing=(st,) * 3); v += [a[0] for a in ax]; out[name + "_v"], out[name + "_f"] = v.astype(np.float32), f[:, ::-1].astype(np.int32); print(name, v.shape, v.min(0), v.max(0))
    np.savez(f"{OUT}/shirtform.npz", **out)


if __name__ == "__main__":
    for n in sys.argv[1:] or ("eye", "rings", "beads", "spray", "shirt"):
        t = time.time(); globals()[n](); print(n, f"{time.time() - t:.1f} s", flush=True)
