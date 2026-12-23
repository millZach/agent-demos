"""The heads of the ten clear people, from the head kit of `face` (read only): the same person as in the cup, laughing, taken from child to old by ONE warp of space.
  python tools/farm.py --who time -- py/bin/python time/bake_heads.py part parts      writes assets/time/head_<n>.npz (millimetres, origin between the eyes, x right, y ahead, z up)"""
import os, sys, time
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face", f"{HERE}/src"]
import numpy as np
import shape, muscles, inside, hair, paint
from shape import EX
sys.path.append(f"{HERE}/time")
import bake_us_plan as plan

ss, g = muscles.ss, muscles.g
# laughing in ten ways
FACE = [dict(smile_r=.85, smile_l=.95, teeth=.25, jaw=1.35, brow_r=.5, brow_l=.55, squint=.05), dict(smile_r=1.1, smile_l=1.0, teeth=.7, jaw=1.15, squint=.35, brow_r=.2, brow_l=.2), dict(smile_r=1.0, smile_l=1.1, teeth=.75, jaw=1.6, brow_r=.5, brow_l=.5, wide=.15),
        dict(smile_r=1.0, smile_l=.85, teeth=.7, jaw=.35, squint=.35, brow_r=.35), dict(smile_r=1.05, smile_l=1.0, teeth=.8, jaw=.8, squint=.40, brow_r=.2, brow_l=.1), dict(smile_r=1.0, smile_l=.95, teeth=.8, jaw=.55, squint=.25, brow_r=.35, brow_l=.3),
        dict(smile_r=1.05, smile_l=1.0, teeth=.8, jaw=1.0, squint=.50, brow_r=.1), dict(smile_r=.95, smile_l=1.05, teeth=.7, jaw=.45, squint=.45, brow_l=.25), dict(smile_r=1.0, smile_l=1.0, teeth=.7, jaw=.9, squint=.45, brow_r=.3, brow_l=.3), dict(smile_r=1.1, smile_l=1.05, teeth=.7, jaw=1.45, squint=.55, brow_r=.35, brow_l=.35)]
CURL = [(.30, 1.0), (.62, .9), (.95, 1.0), (1.1, 1.0), (1.05, 1.0), (1.0, 1.0), (.88, 1.0), (.72, .95), (.58, .85), (.50, .72)]          # how long the curls are, how many


def warp(P, c, o):
    """The one edit from child (c = 1) over grown-up (0, 0) to old (o = 1)."""
    P = np.asarray(P, float); q = P.reshape(-1, 3); x, y, z = q.T; ax, sg = np.abs(x), np.sign(x); D = np.zeros_like(q)
    # a child: high round forehead, wide skull, short face, small nose, full cheeks, little chin
    dz = np.interp(z, [-230, -130, -111, -68, -47, -14, 14, 40, 125], [42, 27, 21, 15, 11.5, 1.0, 0, 3, 19]); D[:, 2] += c * dz
    wide = .16 * ss(18, 60, z) + .15 * g(z + 32, 34) - .02 * ss(-60, -110, z); D[:, 0] += c * x * wide * ss(22, 50, ax); D[:, 0] -= c * x * .10 * g(z + 66, 18) * ss(34, 8, ax)
    D[:, 1] += c * (7.5 * g(z - 58, 30) * g(ax, 46) * ss(-20, 30, y) + 5.0 * g(z + 40, 20) * g(ax - 38, 17) * ss(-30, 5, y) - 6.5 * g(z + 98, 17) * g(ax, 26) * ss(-20, 10, y) - 3.5 * g(z + 2, 9) * g(ax, 9) * ss(5, 14, y) - 2.2 * g(z - 17, 8) * g(ax - 14, 26) * ss(0, 14, y))
    nose = np.maximum(0, y - 21.5) * g(ax, 17) * ss(-56, -46, z) * ss(4, -10, z); D[:, 1] -= c * .42 * nose; D[:, 1] += c * .16 * np.minimum(0, y + 82) * ss(-70, 0, z)
    neck = ss(-108, -135, z); D[:, 0] -= c * x * .16 * neck; D[:, 1] -= c * (y + 75) * .16 * neck
    # old: the flesh sinks, jowls and lids hang, nose and ears grow, temples and cheeks hollow
    D[:, 2] -= o * (5.5 * g(ax - 40, 14) * g(z + 82, 17) * ss(-60, -20, y) + 2.4 * g(ax - 30, 14) * g(z + 38, 16) * ss(-10, 8, y) + 3.0 * g(ax, 14) * g(z + 44, 14) * ss(16, 28, y) + 1.4 * g(ax - 40, 14) * g(z - 14, 8) * ss(-10, 5, y))
    D[:, 0] += o * sg * 2.6 * g(ax - 45, 13) * g(z + 88, 14); D[:, 1] -= o * (3.4 * g(ax - 45, 12) * g(z + 44, 15) * ss(-30, 0, y) + 2.6 * g(ax - 55, 11) * g(z - 26, 18) + 1.5 * g(ax, 16) * g(z + 66, 9) * ss(5, 20, y)); D[:, 1] += o * 1.6 * g(ax, 20) * g(z + 100, 10) * ss(0, 14, y)
    # the eyes keep their shape; a child's are larger in the face, an old one's a little smaller
    r = np.sqrt((ax - EX) ** 2 + y ** 2 + z ** 2); k = ss(15.5, 32, r)[:, None]; e = .13 * c - .03 * o; E = np.stack([(ax - EX) * sg, y, z], 1) * e * (1 - ss(14.5, 34, r))[:, None]; return (q + D * k + E).reshape(P.shape)


def creases(S, o):
    """Laugh lines, crow's feet, lines on the forehead, wide enough to be seen from three metres. mm of depth."""
    x, y, z = S.T; ax = np.abs(x); on = ss(-14, 2, y); h = 0 * x; w = np.sin(x * .13 + 1) * .8
    for m in range(4): h += (.9, 1.0, .8, .5)[m] * np.exp(-((z - 33 - 10.5 * m - 2.2 * np.cos(ax * .075) - w * (1 + .3 * m)) / 1.5) ** 2) * ss(46, 24, ax) * on * .75
    X, Z = ax - 42.5, z + .5; an = np.arctan2(Z, X); rr = np.hypot(X, Z)
    for m, a in enumerate((.72, .30, -.10, -.50, -.92)): h += .85 * np.exp(-(((an - a + .010 * (rr - 8)) * np.maximum(rr, 4)) / 1.25) ** 2) * ss(4, 9, rr) * ss(34, 15, rr) * (ax > 42) * (y > -34)
    for m in range(3): c = z + 11.2 + 3.4 * m - .0125 * (ax - 33) ** 2; h += (.8, .7, .5)[m] * np.exp(-(c / 1.1) ** 2) * ss(18, 26, ax) * ss(54, 44, ax) * on
    d, _ = muscles.line(np.stack([ax, y, z], 1), (33, 14, -36), (39, 3, -72)); h += .9 * np.exp(-(d / 2.0) ** 2) * on; d, _ = muscles.line(np.stack([ax, y, z], 1), (44, 5, -34), (47, -8, -74)); h += .7 * np.exp(-(d / 2.2) ** 2) * ss(-30, -10, y)
    for m in range(5): h += .45 * np.exp(-((ax - 3 - 5.2 * m) / 1.0) ** 2) * g(z + 56, 5) * on * (y > 14)
    for m in range(4): h += 1.3 * np.exp(-((z + 122 + 11 * m + .14 * y) / 1.8) ** 2) * ss(-75, -45, y)
    return h * o


def build(n):
    t0 = time.time(); a = plan.AGE[n]; c, o = plan.child(a), plan.old(a); h = shape.head("us"); d = dict(h.p);
    d.update(lines=.35 * (1 - c) + 1.5 * o, hood=.6 + 1.3 * o, full=1.0 + .10 * c - .30 * o, hu=8.3 - 2.0 * o, hl=10 - 2.2 * o, nl=2.5 * o, ear=1 + .10 * c + .14 * o, eu=4.25 - .5 * o, adam=1.01); h.p = d; h.a = np.array([d[k] for k in shape.N]); r = shape.mesh(h, 1.15, 2.7, 3); v, f, S = r["v"], r["f"], r["sym"]; E = FACE[n]
    world = lambda P: shape.to_world(P.reshape(-1, 3), 0).reshape(P.shape); wp = lambda P: warp(world(P), c, o); F = muscles.fields(S, h.a); Q = S + sum(F[k] * w for k, w in E.items()); N = hair.normals(S, f); cr = creases(S, max(0, o * 1.05)); Q = Q - N * (cr * 1.1)[:, None]
    hl = hair.hairline(S, "us"); bw = hair.browmask(S, "us")[0] * (1 - hl); k = (.10 + .9 * o, .10 + .9 * o - .1 * c, .475 + .03 * c + .02 * o, .245 + .02 * c, .142 + .012 * c, .85 * (1 - c) + .5 * o, .5 * (1 - c)); fr = np.exp(-((np.abs(S[:, 0]) - 20) / 24) ** 2 - ((S[:, 2] + 18) / 15) ** 2) * np.random.default_rng(3).random(len(S)) ** 3; R = np.zeros((1, len(S), 3), np.float32); C, M = R.copy(), R.copy()
    paint.paint(S[None].astype("f8"), np.stack([hl * (CURL[n][1]), bw], 1)[None].astype(np.float32), h.a, k, fr[None].astype(np.float32), R, C, M); col = np.clip(C[0], 0, 1) * np.array([1, 1 - .10 * c, 1 - .08 * c]) * (1 - np.clip(cr, 0, 1.4)[:, None] * [.14, .24, .24]); blush = c * np.exp(-(((np.abs(S[:, 0]) - 38) / 15) ** 2 + ((S[:, 2] + 30) / 13) ** 2)) * (S[:, 1] > -20); col *= 1 - blush[:, None] * [.02, .30, .26]
    D = dict(v=wp(Q), f=f, col=col, rough=np.clip(M[0, :, 0], .2, .8), z=S[:, 2], c=c, o=o); D["top"], D["chin"] = D["v"][:, 2].max(), warp(np.array([[0, 7, -111.5]]), c, o)[0, 2]
    # curls: they hang and fly behind the movement (tm: wind towards the back and a little up)
    ln, many = CURL[n]; move = Q - S; from scipy.spatial import cKDTree; T = cKDTree(S); nh = int(3400 * many); H = hair.curls(h, S, f, N, hl * (S[:, 2] > -46), n=nh, pts=16, seed=2 + n, down=(0, -.30, -.95)); P = H["P"]; root = P[:, :1]; s = np.linspace(0, 1, 16)[None, :, None]; near = T.query(H["root"])[1]; rr = np.random.default_rng(n); L = np.linalg.norm(P[:, -1:] - root, axis=2, keepdims=True); fly = [.15, .9, 1.1, .7, .6, .35, .5, .35, .3, .4][n]; up = [.1, .5, 1.5, .5, .4, .25, .3, .2, .2, .3][n]
    P = root + (P - root) * ln; P = P + s ** 1.7 * L * ln * fly * (np.array([0, -.62, .20 + .55 * up]) + rr.normal(0, .10, (nh, 1, 3))); P = hair.push(P, h, 1.0); P[:, 0] = root[:, 0]; P = P + move[near][:, None]; grey = np.interp(plan.AGE[n], [33, 45, 60, 75, 88], [0, .12, .62, .95, 1])
    D.update(hp=wp(P), hr=np.repeat((.50 + .22 * (n == 0) * 0 + .10 * rr.random(nh))[:, None] * (1 - .55 * o * 0), 16, 1) * (1 - .6 * np.linspace(0, 1, 16) ** 3), ht=np.clip(H["tone"], 0, 1), hg=(rr.random(nh) < grey).astype(float) * rr.uniform(.6, 1, nh))
    for nm, X, keep, thick in (("b", hair.brows(h, "us", S, f, N), 2, 3.6), ("l", hair.lashes(h, "us"), 2, 2.6)):
        P = X["P"][::keep]; near = T.query(X["root"][::keep])[1]; P = P + move[near][:, None]; D[nm + "p"], D[nm + "r"], D[nm + "g"] = wp(P), X["r"][::keep] * thick * (1 - .4 * c), np.full(len(P), grey * .85 if nm == "b" else 0) * rr.uniform(.5, 1, len(P))
    # mouth
    V, FF, K, m = [], [], [], 0; ja = E.get("jaw", 0)
    for upj in (True, False):
        for nm, P, fc, val in inside.jaw(upj, h.a):
            P = np.asarray(P, float); P = P if upj else muscles.swing(P, 10 * ja); P = P + [0, -1.0, 0]; V.append(wp(P)); FF.append(np.asarray(fc) + m); K.append(np.full(len(P), 0 if nm == "teeth" else 1)); m += len(P)
    P, fc = inside.tongue(h.a); V.append(wp(muscles.swing(np.asarray(P, float), 10 * ja))); FF.append(np.asarray(fc) + m); K.append(np.full(len(P), 2)); D.update(mv=np.concatenate(V), mf=np.concatenate(FF), mk=np.concatenate(K))
    D["eye"] = world(np.array([[EX, 0, 0], [-EX, 0, 0]], float)); D["eye_r"] = 12.0 * (1 + .13 * c - .03 * o); os.makedirs(f"{HERE}/assets/time", exist_ok=True); np.savez(f"{HERE}/assets/time/head_{n}.npz", **{k: (np.asarray(x, "f4") if np.asarray(x).dtype.kind == "f" else x) for k, x in D.items()})
    print(f"head {n} ({a}): {len(v)} points, hair {nh}, mouth {m}, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    for n in ([int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else range(int(sys.argv[1]), 10, int(sys.argv[2]))): build(n)
