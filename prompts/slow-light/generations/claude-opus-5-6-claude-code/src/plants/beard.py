"""Beards: curtains of silver threads from knots on a creeping stem along a ledge. A thread grows the same length every day and leaves a
tiny bead there, water gathers on the beads, so the drops hang in tiers: every tier is a day.
beard(i, q)   curtain i (0..3): dict(strands=(points (n,3), counts, radius (n,)), drops=(points, radius), beads=(points, radius), wood=M). It hangs down from z = 0, front +Y, 2 m along x."""
import numpy as np
from .geo import *
CURTAINS = [
    dict(seed=1, L=3.2, knots=12, per=150, day=.052, ragged=.45),
    dict(seed=2, L=4.7, knots=10, per=170, day=.060, ragged=.35),
    dict(seed=3, L=1.75, knots=13, per=120, day=.044, ragged=.55),
    dict(seed=4, L=3.9, knots=8, per=150, day=.056, ragged=.70),
]
NEAR, MID, FAR = dict(name="near", step=.045, part=1.0, fat=1.0), dict(name="mid", step=.13, part=.42, fat=1.7), dict(name="far")

def few(D, R, share=.0008, size=.5):
    """Hardly any of the drops and beads, and small: close to the eye they read as snow across the giants' faces (the lead, 16:32: no drops). One or two stay, so that their materials stay in the library."""
    k = np.random.default_rng(9).random(len(D)) < share; k[:1] |= not k.any(); return D[k], R[k] * size, k
def beard(i, q=NEAR):
    c = CURTAINS[i]; r = np.random.default_rng(c["seed"] * 97); kx = np.linspace(-.97, .97, c["knots"]) + r.uniform(-.055, .055, c["knots"]); stem = lambda x: np.stack([x, .02 + .035 * n1(x * 2.1, c["seed"]), .012 + .022 * n1(x * 2.7, c["seed"] + 4)], -1); size = r.uniform(.55, 1.35, c["knots"]); K = stem(kx)
    if q["name"] == "far":        # a ragged strip of five triangles in front of the ledge
        x = np.linspace(-1, 1, 4); ln = c["L"] * (.62 + .30 * n1(x * 1.7, c["seed"] + 9)); V = np.concatenate([np.stack([x, 0 * x + .05, 0 * x], -1), np.stack([x[1:3], 0 * x[1:3] + .08, -ln[1:3]], -1)]); return dict(strands=None, drops=None, wood=M(V, [[0, 4, 1], [1, 4, 5], [1, 5, 2], [2, 5, 3]], mat=1, a=dict(up=np.array([0, 0, 0, 0, 1, 1.0]))))
    env = lambda x: c["L"] * np.clip(1 - c["ragged"] * (.5 + .5 * n1(x * 2.2, c["seed"] + 20, 2)) - .25 * np.abs(x) ** 4, .25, 1); sd = c["seed"]; near = q["name"] == "near"
    # locks: each knot carries a few, and neighbours run together further down, as wet threads do
    kn = np.repeat(np.arange(c["knots"]), r.integers(3, 7, c["knots"])); nl = len(kn); lx, ly, lw = kx[kn] + r.normal(0, .045, nl), .045 + r.uniform(-.03, .075, nl), r.uniform(.5, 1.4, nl) * size[kn]; order = np.argsort(lx); mate = np.arange(nl); mate[order[:-1]] = order[1:]; mate = np.where(r.random(nl) < .55, mate, np.arange(nl)); depth = r.uniform(.2, .7, nl) * c["L"]
    def lock(l, t): k = np.minimum(t * 1.5, 1.4); return lx[l] + .050 * n1(t * .9 + l * 3.3, sd + 31, 2) * k, ly[l] + .040 * n1(t * .8 + l * 5.1, sd + 32, 2) * k
    th = np.repeat(np.arange(nl), np.maximum((lw / lw.sum() * c["per"] * c["knots"] * q["part"]).astype(int), 1 if not near else 4)); n = len(th); free = r.random(n) < .10; e = env(lx[th]) * r.uniform(.72, 1.0, nl)[th]; L = np.where(free, e * r.uniform(.2, .85, n), e * (1 - .55 * r.random(n) ** 2.2)); cnt = np.maximum(5, (L / q["step"]).astype(int)); i = np.repeat(np.arange(n), cnt); j = np.arange(len(i)) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    sp, ph0, sag, end, rt = .055 * r.random(n) ** .5 * np.where(free, 1.8, 1), r.uniform(0, 6.283, n), r.uniform(.0, .2, n), r.random(n), r.normal(0, 1, (n, 3)) * [.014, .008, .005] + [0, .010, .004]; tw = r.uniform(.00018, .00036, n)
    def path(i, t):
        l = th[i]; x, y = lock(l, t); xm, ym = lock(mate[l], t); g = ss(0, 1, (t - depth[l]) / .45); x, y = lerp(x, (x + xm) / 2, g), lerp(y, (y + ym) / 2, g); ph = ph0[i] + 2.4 * n1(t * .8 + i * 1.37, sd + 50); tight = lerp(1.0, .09 + .24 * np.abs(n1(t * 1.6 + l * 7, sd + 60, 2)), ss(0, 1, t / (.26 + sag[i]))) + .45 * ss(0, 1, (t - L[i] + .20) / .20) * end[i]; tight = np.where(free[i], 1.0 + .7 * n1(t * 1.2 + i * 1.7, 5), tight); ro = sp[i] * tight; w = .0028 * n1(t * 11 + i * 3.7, sd + 70) + .0012 * n1(t * 31 + i * 1.9, sd + 71); K0 = K[kn[l]] + rt[i] * size[kn[l]][:, None]; f = ss(0, .10, t)
        return np.stack([lerp(K0[:, 0], x + ro * np.cos(ph), f) + w, lerp(K0[:, 1], y + ro * np.sin(ph), f) + .010 * np.sin(np.clip(t / .06, 0, 1) * np.pi) + w * .7, K0[:, 2] - t + .012 * np.sin(np.clip(t / .05, 0, 1) * np.pi)], -1)
    t = (j / (cnt[i] - 1)) ** 1.12 * L[i]; P = path(i, t); rad = q["fat"] * tw[i] * np.interp(t / L[i], [0, .1, .9, 1], [1.4, 1, .75, .35]); D = DR = B = None
    if near:     # one bead a day on every thread; water sits on some of them, and at the ends
        m = (L / c["day"]).astype(int); i2 = np.repeat(np.arange(n), m); k2 = np.arange(len(i2)) - np.repeat(np.cumsum(m) - m, m) + 1; tb = k2 * c["day"] + r.uniform(-.005, .005, nl)[th[i2]] + r.normal(0, .0015, len(i2)); ok = tb < L[i2] - .01; i2, tb = i2[ok], tb[ok]; B = path(i2, tb); wet = r.random(len(i2)) < np.where(free[i2], .55, .38) * (.55 + .45 * np.sin(tb * 2.1 + th[i2]) ** 2); big = r.random(len(i2)) < .10; tip = r.random(n) < .5; e1 = path(np.arange(n)[tip], L[tip])
        D = np.concatenate([B[wet], e1 - [0, 0, .0015]]); DR = np.concatenate([(r.uniform(.0008, .0021, len(i2)) * np.where(big, 1.6, 1))[wet], r.uniform(.0014, .0031, tip.sum())])
    xs = np.linspace(-1.04, 1.04, 150 if q["name"] == "near" else 16); bump = sum(size[k] * np.exp(-((xs - kx[k]) / .030) ** 2) for k in range(c["knots"])); nu = 12 if q["name"] == "near" else 4; a = np.arange(nu) * 2 * np.pi / nu; g = 1 + .28 * around(a, xs[:, None] * 26, c["seed"] + 80, 4, 1.8); wood = tube(stem(xs), (.0105 + .016 * bump)[:, None] * g, nu, up=(0, 0, 1), mat=0, caps=(True, True), a=dict(up=0 * xs))
    if near: D, DR, _ = few(D, DR); B = few(B, B, .0008, 1)[0]
    return dict(strands=(P, cnt, rad), drops=(D, DR) if near else None, beads=(B, np.full(len(B), .00055)) if near else None, wood=wood)

# ---------------------------------------------------------------- tufts: one knot each, set one by one on the real rock along the edge
TUFTS = [(2.6, 150, .9), (3.7, 190, 1.1), (1.5, 110, .75), (4.4, 170, 1.0), (.8, 90, .6), (3.0, 90, .8), (2.1, 200, 1.25), (4.0, 120, .9), (1.1, 140, .85), (3.4, 160, 1.0), (.5, 60, .5), (2.4, 120, .8)]      # length, threads, thickness
def tuft(i, q=NEAR):
    """One knot gripping the rock with small roots, and the few locks of thread it has let down. Rock behind it (-Y), threads fall from (0, .03, 0)."""
    Lc, per, size = TUFTS[i]; r = np.random.default_rng(600 + i); sd = 700 + i * 17; near = q["name"] == "near"; nl = max(2, int(per / 34)); per = max(int(per * q["part"]), 14); lx, ly, lw = r.normal(0, .040 * size, nl), .040 + r.uniform(-.015, .055, nl), r.uniform(.4, 1.4, nl); mate = np.where(r.random(nl) < .6, (np.arange(nl) + 1) % nl, np.arange(nl)); depth = r.uniform(.15, .65, nl) * Lc
    def lock(l, t): k = np.minimum(t * 1.5, 1.4); return lx[l] + .055 * n1(t * .9 + l * 3.3, sd + 31, 2) * k, ly[l] + .045 * n1(t * .8 + l * 5.1, sd + 32, 2) * k
    th = np.repeat(np.arange(nl), np.maximum((lw / lw.sum() * per).astype(int), 4)); n = len(th); free = r.random(n) < .12; e = Lc * r.uniform(.62, 1.0, nl)[th]; L = np.where(free, e * r.uniform(.15, .8, n), e * (1 - .62 * r.random(n) ** 2.0)); cnt = np.maximum(5, (L / q["step"]).astype(int)); i2 = np.repeat(np.arange(n), cnt); j = np.arange(len(i2)) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    sp, ph0, sag, end, rt = .050 * r.random(n) ** .5 * np.where(free, 2.0, 1), r.uniform(0, 6.283, n), r.uniform(.0, .2, n), r.random(n), r.normal(0, 1, (n, 3)) * [.015, .008, .007] * size + [0, .014, .002]; tw = r.uniform(.00018, .00036, n)
    def path(i, t):
        l = th[i]; x, y = lock(l, t); xm, ym = lock(mate[l], t); g = ss(0, 1, (t - depth[l]) / .45); x, y = lerp(x, (x + xm) / 2, g), lerp(y, (y + ym) / 2, g); ph = ph0[i] + 2.4 * n1(t * .8 + i * 1.37, sd + 50); tight = lerp(1.0, .09 + .24 * np.abs(n1(t * 1.6 + l * 7, sd + 60, 2)), ss(0, 1, t / (.26 + sag[i]))) + .45 * ss(0, 1, (t - L[i] + .20) / .20) * end[i]; tight = np.where(free[i], 1.0 + .7 * n1(t * 1.2 + i * 1.7, 5), tight); ro = sp[i] * tight; w = .0028 * n1(t * 11 + i * 3.7, sd + 70) + .0012 * n1(t * 31 + i * 1.9, sd + 71); f = ss(0, .10, t)
        return np.stack([lerp(rt[i, 0], x + ro * np.cos(ph), f) + w, lerp(rt[i, 1], y + ro * np.sin(ph), f) + .010 * np.sin(np.clip(t / .06, 0, 1) * np.pi) + w * .7, rt[i, 2] - t + .012 * np.sin(np.clip(t / .05, 0, 1) * np.pi)], -1)
    t = (j / (cnt[i2] - 1)) ** 1.12 * L[i2]; P = path(i2, t); rad = q["fat"] * tw[i2] * np.interp(t / L[i2], [0, .1, .9, 1], [1.4, 1, .75, .35]); D = DR = B = None
    if near:
        day = r.uniform(.044, .060); m = np.maximum((L / day).astype(int), 1); i3 = np.repeat(np.arange(n), m); k3 = np.arange(len(i3)) - np.repeat(np.cumsum(m) - m, m) + 1; tb = k3 * day + r.uniform(-.005, .005, nl)[th[i3]] + r.normal(0, .0015, len(i3)); ok = tb < L[i3] - .01; i3, tb = i3[ok], tb[ok]; B = path(i3, tb); wet = r.random(len(i3)) < np.where(free[i3], .55, .38) * (.55 + .45 * np.sin(tb * 2.1 + th[i3]) ** 2); big = r.random(len(i3)) < .10; tip = r.random(n) < .5; e1 = path(np.arange(n)[tip], L[tip]); D = np.concatenate([B[wet], e1 - [0, 0, .0015]]); on = dict(beads=(i3, tb), drops=(np.concatenate([i3[wet], np.arange(n)[tip]]), np.concatenate([tb[wet], L[tip]]))); DR = np.concatenate([(r.uniform(.0008, .0021, len(i3)) * np.where(big, 1.6, 1))[wet], r.uniform(.0014, .0031, tip.sum())])
    nu = 10 if near else 5; a = np.arange(nu) * 2 * np.pi / nu; k = 15 if near else 6; out = []; s = np.linspace(0, 1, k); g = 1 + .30 * around(a, s[:, None] * 3, sd + 80, 4, 1.8); out.append(tube(np.stack([.012 * n1(s * 2, sd), lerp(-.03, .030, s), .006 * n1(s * 2, sd + 1) + .004 * s], -1), .019 * size * np.interp(s, [0, .25, .6, .85, 1], [1.2, 1.1, 1.0, .72, .05])[:, None] * g, nu, up=(0, 0, 1), caps=(True, True), a=dict(up=0 * s)))
    for b in range(int(r.integers(4, 8)) if near else 3):          # little roots over the rock
        an = r.uniform(-.5, np.pi + .5); ln = r.uniform(.05, .17) * size; s = np.linspace(0, 1, 12 if near else 4); d = np.array([np.cos(an), 0, np.sin(an) * .8 + .1]); C = d * (ln * s)[:, None] + np.stack([.014 * n1(s * 3 + b, sd + 3), .010 * np.sin(np.pi * s) * r.uniform(-.2, 1) - .022 * s, .014 * n1(s * 3 + b, sd + 4)], -1) * s[:, None] ** .5; g = 1 + .22 * around(a, s[:, None] * 4, sd + 90 + b, 3, 1.6); out.append(tube(C, .0075 * size * (1 - .75 * s)[:, None] * g, nu, up=(0, 1, 0), caps=(False, True), a=dict(up=0 * s)))
    if near: D, DR, k = few(D, DR); on["drops"] = tuple(q[k] for q in on["drops"]); B, _, k = few(B, B, .0008, 1); on["beads"] = tuple(q[k] for q in on["beads"])
    return dict(strands=(P, cnt, rad), drops=(D, DR) if near else None, beads=(B, np.full(len(B), .00055)) if near else None, wood=join(out), on=on if near else None, depth=t, lock=th)          # on, depth: which thread each bead and drop sits on and how far down; lock: which threads run together

def to_blender(b, name, mats):
    """Objects for one curtain: threads (a Curves object), drops (a point cloud drawn as true spheres), wood. mats = dict(thread, drop, wood)."""
    import bpy
    out = []
    if b["strands"]:
        p, n, r = b["strands"]; h = bpy.data.hair_curves.new(name + "_threads"); h.add_curves([int(x) for x in n]); h.points.foreach_set("position", p.astype(np.float32).ravel()); h.points.foreach_set("radius", r.astype(np.float32)); h.materials.append(mats["thread"]); a = h.attributes.new("up", "FLOAT", "POINT"); s = np.concatenate([np.linspace(0, 1, k) for k in n]); a.data.foreach_set("value", s.astype(np.float32)); out.append(bpy.data.objects.new(name + "_threads", h))
    for k, mat in (("drops", "drop"), ("beads", "wood")):
        if not b.get(k): continue
        p, r = b[k]; d = bpy.data.pointclouds.new(f"{name}_{k}"); d.resize(len(p)); d.points.foreach_set("co", p.astype(np.float32).ravel()); d.points.foreach_set("radius", r.astype(np.float32)); d.materials.append(mats[mat]); out.append(bpy.data.objects.new(f"{name}_{k}", d))
    from . import geo
    out.append(bpy.data.objects.new(name + "_wood", geo.to_blender(b["wood"], name + "_wood", [mats["wood"], mats["thread"]], uv=False))); return out
