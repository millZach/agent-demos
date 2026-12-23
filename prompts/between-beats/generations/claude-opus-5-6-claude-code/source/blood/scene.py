"""Between Beats, the blood stretch: down the pore, the living tissue with its capillary, the stream, the white cell and the cup it makes. Micrometres. The target (0, 0, 0) lies inside the white cell."""
import math
import bpy
import numpy as np
import look, zoom
import sys
sys.path.insert(0, look.HERE + "/blood")
import kern, mats

UNIT = 1e-6
F0, F1 = 432, 1122
ROT = math.radians(13)                                         # the vessel runs across the picture, rising a little to the right
E1, E2 = np.array([math.cos(ROT), math.sin(ROT), 0]), np.array([-math.sin(ROT), math.cos(ROT), 0]); E3 = np.array([0, 0, 1.0])
VC, VR = np.array([0, 0, 5.5]), 14.5                          # the wide vessel: a point on its axis, its radius
CELL_AX, CELL_C = (6.7, 4.7, 5.0), (0, 0, -1.65)              # the white cell: half axes, middle. Its front skin on the axis is z = 3.35, the rim of the cup z = 4.4
MOUTH, END = 350.0, 190.0                                      # the tunnel


def sst(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def ramp(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x ** 3 * (x * (x * 6 - 15) + 10)


# ---- meshes that we move ourselves: the number and order of points never change; 'velocity' gives Cycles the blur
def mesh(name, co, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name); co = np.asarray(co, np.float32); f = np.asarray(faces, np.int32); me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel()); k = f.shape[1]; me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth() if smooth else None; me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def put(o, name, a, kind=None):
    a = np.asarray(a, np.float32); me = o.data; kind = kind or ("FLOAT" if a.ndim == 1 else "FLOAT_VECTOR" if a.shape[1] == 3 else "FLOAT_COLOR"); at = me.attributes.get(name) or me.attributes.new(name, kind, "POINT"); at.data.foreach_set({"FLOAT": "value", "FLOAT_VECTOR": "vector", "FLOAT_COLOR": "color"}[kind], a.ravel())


def move(o, co, vel=None):
    put(o, "position", co, "FLOAT_VECTOR")
    if vel is not None:
        put(o, "velocity", vel, "FLOAT_VECTOR")
    o.data.update()


def grid(nu, nv, close=True):
    """Faces of a sheet of nu rows of nv points; close: the rows are rings."""
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv if close else nv - 1), indexing="ij"); a = i * nv + j; b = i * nv + (j + 1) % nv; return np.stack([a, b, b + nv, a + nv], -1).reshape(-1, 4)


def curves(name, paths, radii, mat):
    """paths: list of (k, 3). radii: list of numbers or arrays."""
    h = bpy.data.hair_curves.new(name); h.add_curves([len(p) for p in paths]); co = np.concatenate(paths).astype(np.float32); h.attributes["position"].data.foreach_set("vector", co.ravel()); r = np.concatenate([np.broadcast_to(np.asarray(r, np.float32), len(p)) for p, r in zip(paths, radii)])
    a = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", r); h.materials.append(mat); o = bpy.data.objects.new(name, h); bpy.context.scene.collection.objects.link(o); return o, co


def spline(pts, step=1.0):
    """A smooth line through pts with a steady step, and a frame that does not twist. Returns s, P, T, N, B."""
    from numpy.linalg import norm
    p = np.asarray(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); q = []
    for i in range(1, len(p) - 2):
        u = np.linspace(0, 1, 60, endpoint=False)[:, None]; a, b, c, d = p[i - 1:i + 3]; q.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    q = np.vstack(q + [p[-2][None]]); s = np.concatenate([[0], np.cumsum(norm(np.diff(q, axis=0), axis=1))]); n = int(s[-1] / step) + 1; t = np.linspace(0, s[-1], n); q = np.stack([np.interp(t, s, q[:, k]) for k in range(3)], 1)
    T = np.gradient(q, axis=0); T /= norm(T, axis=1)[:, None]; N = np.empty_like(q); v = np.cross(T[0], (0.3, .8, .52)); N[0] = v / norm(v)
    for i in range(1, n):
        v = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = v / norm(v)
    return t, q, T, N, np.cross(T, N)


# ---- the red cell at rest (measured shape, Evans and Fung)
def disc(nr=13, nt=36, R=3.9):
    a = np.linspace(0, math.pi / 2, nr) ; r = np.sin(a) * R; half = lambda x: .5 * np.sqrt(np.maximum(1 - x ** 2, 0)) * (.81 + 7.83 * x ** 2 - 4.39 * x ** 4); z = half(r / R); rows = [(r[i], z[i]) for i in range(1, nr)] + [(r[i], -z[i]) for i in range(nr - 2, 0, -1)]; rows = np.array(rows)
    rows[-1 * 0 + nr - 2, 1] = 0; th = np.arange(nt) / nt * 2 * math.pi; v = np.stack([(rows[:, :1] * np.cos(th)), (rows[:, :1] * np.sin(th)), np.repeat(rows[:, 1:], nt, 1)], -1).reshape(-1, 3); n = len(rows); f = grid(n, nt); top, bot = len(v), len(v) + 1; v = np.vstack([v, [0, 0, half(0)], [0, 0, -half(0)]])
    j = np.arange(nt); k = (j + 1) % nt; cap = np.vstack([np.stack([np.full(nt, top), j, k, k], 1)[:, :4], np.stack([np.full(nt, bot), (n - 1) * nt + k, (n - 1) * nt + j, (n - 1) * nt + j], 1)]); thick = 2 * half(np.minimum(np.hypot(v[:, 0], v[:, 1]) / R, 1)); return v, f, cap[:, :3], np.where(np.hypot(v[:, 0], v[:, 1]) > .66 * R, thick.max(), np.maximum(thick, .5))                            # the edge counts as thick: no thin bright line around the cell


def many(name, n, mat, nr=13, nt=36, seed=1):
    v, f, cap, thick = disc(nr, nt); f = np.vstack([f[:, [2, 1, 0]], f[:, [3, 2, 0]], cap]); m = len(v); F = (f[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3); o = mesh(name, np.tile(v, (n, 1)), F, mat); rng = np.random.default_rng(seed)
    put(o, "thick", np.tile(thick, n)); put(o, "tone", np.repeat(rng.random(n), m)); put(o, "rest", (v[None] + rng.random((n, 1, 3)) * 90).reshape(-1, 3)); put(o, "axis", np.zeros((n * m, 3))); return o, v


class Train:
    """Red cells squeezing through a capillary one after another."""
    def __init__(s, name, line, mat, radius=3.7, speed=11.0, seed=1, nr=13, nt=36, gap=(3.9, 7.0)):
        s.s, s.P, s.T, s.N, s.B = line; s.L = s.s[-1]; s.speed = speed; s.rad = radius; rng = np.random.default_rng(seed); pos = []; x = -speed * 6
        while x < s.L + speed * 14:
            pos.append(x); x += rng.uniform(*gap) if rng.random() > .12 else rng.uniform(10, 17)
        s.x0 = np.array(pos) - speed * 6; s.n = len(pos); s.o, s.v = many(name, s.n, mat, nr, nt, seed); s.k = rng.random((s.n, 8))

    def at(s, t):
        k = s.k; v = s.v; x = s.x0 + s.speed * (t - 9) + .9 * np.sin(t * (.6 + k[:, 0]) + k[:, 1] * 6.3) ; fold = .5 + 2.3 * k[:, 2] + .35 * np.sin(t * 1.7 + k[:, 3] * 6.3); wid = .82 + .11 * k[:, 4] + .03 * np.sin(t * 2.1 + k[:, 5] * 6.3); slant = (k[:, 6] - .5) * 2.4 + .2 * np.sin(t * .9 + k[:, 7] * 6.3); spin = k[:, 5] * 6.3 + .35 * t * (k[:, 3] - .5)
        q = (wid / (1 + .035 * fold ** 2))[:, None]; rho = np.hypot(v[:, 0], v[:, 1])[None]; F = -fold[:, None] * (rho / 3.9) ** 2; dF = -2 * fold[:, None] * rho / 3.9 ** 2; l = np.sqrt(1 + dF ** 2)      # the disc bends into a bowl and keeps its thickness
        ax = F + fold[:, None] * .5 + v[None, :, 2] * 1.05 / l + slant[:, None] * v[None, :, 0] * .55; q = q * (1 - .09 * np.abs(slant[:, None])) * (1 - v[None, :, 2] * dF / l / np.maximum(rho, .3)); cu, cv = v[None, :, 0] * q, v[None, :, 1] * q
        c, d = np.cos(spin)[:, None], np.sin(spin)[:, None]; n1, n2 = cu * c - cv * d, cu * d + cv * c; S = np.clip(x[:, None] + ax, 0, s.L)
        def on(A):
            return np.stack([np.interp(S, s.s, A[:, j]) for j in range(3)], -1)
        P, N, B = on(s.P), on(s.N), on(s.B); axis = on(s.T); out = (P + n1[..., None] * N + n2[..., None] * B); return out.reshape(-1, 3), axis.reshape(-1, 3)

    def go(s, t, blur):
        co, ax = s.at(t); put(s.o, "axis", ax); h = 1 / 240; move(s.o, co, (s.at(t + h)[0] - s.at(t - h)[0]) / (2 * h) if blur else None)


def rotations(axis, ang):
    axis = axis / np.linalg.norm(axis, axis=1)[:, None]; c, s = np.cos(ang), np.sin(ang); x, y, z = axis.T; C = 1 - c; return np.stack([np.stack([c + x * x * C, x * y * C - z * s, x * z * C + y * s], -1), np.stack([y * x * C + z * s, c + y * y * C, y * z * C - x * s], -1), np.stack([z * x * C - y * s, z * y * C + x * s, c + z * z * C], -1)], 1)


class Stream:
    """Loose red cells (or platelets) tumbling along the wide vessel, round the white cell and never into the lens."""
    def __init__(s, name, n, mat, seed, size=1.0, squash=1.0, nr=13, nt=36, span=170.0, speed=9.0):
        rng = np.random.default_rng(seed); s.o, s.v = many(name, n, mat, nr, nt, seed); s.v = s.v * size * .97; s.v[:, 2] *= squash * (.92 if size == 1 else 1); s.n = n; s.span = span; Y = []; Z = []; X = []
        tries = 0
        while len(X) < n and tries < 200000:
            tries += 1; y, z = rng.uniform(-1, 1, 2) * (VR - 2.6 * size - .6)
            if math.hypot(y, z) > VR - 2.6 * size - .6:
                continue
            z += VC[2]; out = math.hypot(y / (CELL_AX[1] + 3.2 * size + .8), (z - CELL_C[2]) / (CELL_AX[2] + 3.4 * size + 1.0))
            if out < 1 or (z > 1.5 and abs(y) < 4.6 + 2.0 * size + .12 * z) or z < -8 + 2 * size:
                continue
            x = rng.uniform(0, span); d = [math.sqrt(min(abs(x - a), span - abs(x - a)) ** 2 + (y - b) ** 2 + (z - c) ** 2) for a, b, c in zip(X, Y, Z)]
            if d and min(d) < 4.4 * size * (1 if tries < 60000 else .7):
                continue
            X.append(x); Y.append(y); Z.append(z)
        m = len(X); s.on = np.zeros(n, bool); s.on[:m] = True; X += [0] * (n - m); Y += [0] * (n - m); Z += [0] * (n - m); s.x, s.y, s.z = map(np.array, (X, Y, Z)); rr = np.hypot(s.y, s.z - VC[2]) / VR; s.sp = speed * (1.25 - .9 * rr ** 2) * np.ones(n); s.ax = rng.normal(size=(n, 3)); s.w = rng.uniform(-1.3, 1.3, n); s.a0 = rng.uniform(0, 6.3, n); s.k = rng.random((n, 4)); print(name, m, "cells")

    def at(s, t):
        x = np.mod(s.x + speed_common(t) * s.sp / 9.0, s.span) - s.span / 2; y = s.y + .5 * np.sin(t * .7 + s.k[:, 0] * 6.3); z = s.z + .4 * np.sin(t * .6 + s.k[:, 1] * 6.3); R = rotations(s.ax, s.a0 + s.w * t)
        if s.n > 100:                                              # every sixth red cell stays nearly edge-on to us, so that one sees how thin and dished they are
            i = np.flatnonzero(s.k[:, 1] < .17); a, b = s.a0[i] + .22 * s.w[i] * t, 1.22 + .16 * np.sin(t * .8 + s.k[i, 0] * 6.3); o = np.zeros(len(i)); ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b); R[i] = np.stack([np.stack([ca, -sa * cb, sa * sb], -1), np.stack([sa, ca * cb, -ca * sb], -1), np.stack([o, sb, cb], -1)], 1)
        bend = (s.k[:, 2] - .5) * .19 + .02 * np.sin(t * 1.1 + s.k[:, 3] * 6.3); sad = (s.k[:, 3] - .5) * .15; v = np.repeat(s.v[None], s.n, 0).copy(); v[..., 2] += bend[:, None] * (s.v[None, :, 0] ** 2 - 5) * .5 + sad[:, None] * s.v[None, :, 0] * s.v[None, :, 1]
        c = VC[None] + x[:, None] * E1 + y[:, None] * E2 + (z - VC[2])[:, None] * E3; keep = np.where(s.on, 1.0, 0)[:, None, None]; return (np.einsum("nij,nkj->nki", R, v) * keep + c[:, None]).reshape(-1, 3), np.repeat(R[:, :, 2], len(s.v), 0), c

    def go(s, t, blur):
        co, ax, c = s.at(t); put(s.o, "axis", ax); vel = None
        if blur:
            h = 1 / 240; vel = (s.at(t + h)[0] - s.at(t - h)[0]) / (2 * h); vel[np.linalg.norm(vel, axis=1) > 200] = 0
        move(s.o, co, vel)


def speed_common(t):
    return 9.0 * (t - 9) + .9 * np.sin(t * 1.9)


# ---- the ways of the vessels through the tissue
MAIN = [(-170, 80, -50), (-105, 58, 0), (-62, 34, 26), (-30, 17, 33), (-4, 14.5, 32), (18, 15, 29), (31, 6, 27), (25, -8, 28), (8, -14, 30), (-14, -14.5, 29), (-34, -17, 25), (-52, -16, 17), (-66, -15, 8), (-80, -16, 2)]
SIDE = [[(60, -120, -40), (48, -60, 10), (40, -22, 30), (44, 6, 34), (62, 30, 20), (100, 55, -20), (150, 90, -80)], [(-140, -50, 60), (-80, -46, 70), (-40, -40, 76), (-8, -46, 60), (30, -60, 20), (70, -90, -40)], [(-60, 130, 60), (-20, 70, 100), (22, 48, 104), (60, 50, 84), (110, 40, 40), (160, 10, 0)]]
BACK = [[(-220, 90, -90), (-120, 70, -60), (-40, 60, -50), (30, 44, -44), (90, 60, -60), (200, 40, -90)], [(-200, -120, -120), (-90, -70, -70), (0, -56, -52), (70, -44, -60), (180, -70, -110)], [(-90, 200, -140), (-70, 90, -90), (-90, 10, -70), (-70, -80, -90), (-90, -200, -130)], [(90, 220, -160), (110, 90, -100), (90, 0, -80), (120, -90, -110), (110, -220, -160)]]


def tube(name, line, radius, mat, nt=40, seed=0, lump=.5):
    s, P, T, N, B = line; n = len(s); th = np.arange(nt) / nt * 2 * math.pi; rng = np.random.default_rng(seed); q = np.stack([np.repeat(s[:, None], nt, 1) * .12, np.repeat(np.cos(th)[None], n, 0) * .8, np.repeat(np.sin(th)[None], n, 0) * .8], -1).reshape(-1, 3); w = kern.noise(q, seed).reshape(n, nt) * lump; nuc = np.zeros((n, nt)); x = rng.uniform(4, 16)
    while x < s[-1]:
        a = rng.uniform(0, 6.28); d = np.angle(np.exp(1j * (th - a))); nuc = np.maximum(nuc, np.exp(-((s[:, None] - x) / 5.0) ** 2 - (d[None] / .55) ** 2)); x += rng.uniform(16, 34)
    r = radius + w + nuc * 1.3; dirs = np.cos(th)[None, :, None] * N[:, None] + np.sin(th)[None, :, None] * B[:, None]; co = P[:, None] + r[..., None] * dirs; o = mesh(name, co.reshape(-1, 3), grid(n, nt), mat); put(o, "nuc", nuc.ravel()); put(o, "rest", np.stack([np.repeat(s[:, None], nt, 1) + seed * 77, np.repeat((np.cos(th) * radius)[None], n, 0), np.repeat((np.sin(th) * radius)[None], n, 0)], -1).reshape(-1, 3)); o.visible_shadow = False; return o


def free(p, main, slack=1.0):
    """True if a fibre stays out of the camera's way, out of the wide vessel and off the main capillary."""
    rho = np.hypot(p[:, 0], p[:, 1]); d = p - VC; off = d - (d @ E1)[:, None] * E1; near = np.min(np.linalg.norm(p[:, None] - main[None], axis=2)); return not (np.any((p[:, 2] > 12) & (rho < .17 * p[:, 2] + 2.5 + slack)) or np.any(np.linalg.norm(off, axis=1) < VR + 1.5 + slack) or near < 5.2 + slack)


def tissue(S):
    rng = np.random.default_rng(12); main = np.vstack([spline(p, 4.0)[1] for p in [MAIN] + SIDE]); paths = []; home = []; rad = []; singles = []; srad = []

    def way(c, d, L, k, wob, seed):
        u = np.linspace(-.5, .5, k); p = c + d * (u * L)[:, None]; q = np.stack([u * L * .016 + seed * 3.1, np.full(k, seed * 1.7), np.zeros(k)], 1); q2 = q * 4.3 + 11; return p + np.stack([kern.noise(q, 1), kern.noise(q, 2), kern.noise(q, 3)], 1) * wob + np.stack([kern.noise(q2, 4), kern.noise(q2, 5), kern.noise(q2, 6)], 1) * wob * .13
    for b in range(330):
        c = np.array([rng.uniform(-150, 150), rng.uniform(-110, 110), rng.uniform(-190, 165)]); a = rng.normal(-.35, .75); d = np.array([math.cos(a), math.sin(a), rng.normal(0, .35)]); d /= np.linalg.norm(d); L = rng.uniform(140, 380); k = 70; mid = way(c, d, L, k, 34, b); w = rng.uniform(1.6, 5.0); ok = free(mid, main, w); n = int(rng.uniform(7, 24)); e1 = np.cross(d, (0, 0, 1)); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); u = np.linspace(0, 1, k); tw = rng.uniform(-5, 5)
        for i in range(n if ok else 0):
            r, f = w * math.sqrt(rng.random()), rng.uniform(0, 6.28); g = f + tw * u; rr = r * (1 + .5 * np.sin(u * rng.uniform(4, 11) + f)); p = mid + (rr * np.cos(g))[:, None] * e1 + (rr * np.sin(g))[:, None] * e2; p += way(np.zeros(3), d * 0, L, k, 1.6, b * 31 + i) ; paths.append(p); home.append(b); rad.append(rng.uniform(.22, .62))
    for i in range(3600):
        c = np.array([rng.uniform(-130, 130), rng.uniform(-90, 90), rng.uniform(-120, 160)]); a = rng.uniform(0, 3.14); d = np.array([math.cos(a), math.sin(a), rng.normal(0, .6)]); d /= np.linalg.norm(d); p = way(c, d, rng.uniform(130, 320), 72, rng.uniform(18, 48), 900 + i); w = rng.uniform(.07, .24) * np.sin(np.linspace(.02, 3.12, 72)) ** .3
        if free(p, main):
            singles.append(p); srad.append(w)
    print("strands", len(paths), "threads", len(singles))
    m1, m2 = mats.fibre("collagen", (.93, .72, .62), .10), mats.fibre("threads", (.95, .78, .69), .25); S["sway"] = []; S["clear"] = []; pick = np.random.default_rng(41); o1, o2 = pick.random(len(paths)) < .40, pick.random(len(singles)) < .40
    for g in range(3):                                         # three groups each, that breathe slowly against each other. Every group is two objects: strands that stop the light, and (40 percent) strands that cast no shadow, see mats.fibre
        for n, ways, wide, m, open_, mine in (("collagen", paths, rad, m1, o1, np.array(home) % 3 == g), ("threads", singles, srad, m2, o2, np.arange(len(singles)) % 3 == g)):
            a, b = (curves(f"{n}{g}{w}", [ways[i] for i in np.flatnonzero(mine & (open_ == v))], [wide[i] for i in np.flatnonzero(mine & (open_ == v))], m)[0] for w, v in (("", False), (" clear", True))); b.parent = a; b.visible_shadow = False; S["sway"].append(a); S["clear"].append(b)


def spindle(S):
    """Fibroblasts: long, flat, see-through, with thin arms."""
    m = mats.film("fibroblast", (.80, .45, .38), .34, .5, wet_=.3); rng = np.random.default_rng(5); out = []
    for i, (c, a, L) in enumerate([((-44, -10, 84), .5, 52), ((38, 22, 72), -.6, 60), ((-34, 34, 24), .2, 58), ((52, -26, 6), .9, 70), ((-70, -34, -10), -.3, 80), ((16, 52, -20), .1, 80), ((-20, -62, -30), .4, 90), ((90, 60, -50), -.8, 90)]):
        nu, nv = 90, 28; u = np.linspace(-1, 1, nu); th = np.arange(nv) / nv * 6.2832; w = (6.5 * np.exp(-(u / .22) ** 2) + 1.5 * np.exp(-(u / .6) ** 2) + .25) * (1 - np.abs(u) ** 6); h = (2.6 * np.exp(-(u / .16) ** 2) + .8 * np.exp(-(u / .5) ** 2) + .18) * (1 - np.abs(u) ** 6); q = np.stack([u * 2.2 + i * 9, u * 0, u * 0], 1); y = kern.noise(q, 3) * 11; z = kern.noise(q, 4) * 9
        p = np.stack([np.repeat((u * L * .5)[:, None], nv, 1), y[:, None] + w[:, None] * np.cos(th)[None], z[:, None] + h[:, None] * np.sin(th)[None]], -1).reshape(-1, 3); ca, sa = math.cos(a), math.sin(a); p = p @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]]) + np.array(c); o = mesh(f"spindle{i}", p, grid(nu, nv), m); put(o, "rest", p); put(o, "nuc", np.repeat(np.exp(-(u / .12) ** 2), nv)); o.visible_shadow = False; out.append(o)
    S["spindles"] = out


def paving(u, v, su, sv, seed, circ=None):
    """Which flat cell a point of a wall belongs to: the distance to its seam (0..1) and to its middle. Cells of su x sv in staggered rows, shaken."""
    U, V = u / su, v / sv; best = np.full(u.shape, 9.0); sec = np.full(u.shape, 9.0); near = np.zeros(u.shape); i0, j0 = np.floor(U).astype(int), np.floor(V).astype(int); wrap = None if circ is None else max(int(round(circ / sv)), 1); cu = np.zeros(u.shape); cv = np.zeros(u.shape); cid = np.zeros(u.shape)
    for a in range(-1, 2):
        for b in range(-1, 2):
            i, j = i0 + a, j0 + b; jj = j if wrap is None else j % wrap; h = lambda k: np.abs(np.sin(i * 127.1 + jj * 311.7 + seed * 17.3 + k * 74.7) * 43758.5453) % 1; x = i + .5 + (jj % 2) * .5 * 0 + (h(1) - .5) * .75; y = j + .5 + (h(2) - .5) * .75; d = np.hypot(U - x, V - y); m = d < best; sec = np.where(m, best, np.minimum(sec, d)); cu = np.where(m, U - x, cu); cv = np.where(m, V - y, cv); cid = np.where(m, h(3), cid); best = np.where(m, d, best)
    return sec - best, best, cu, cv, cid


TOP, FOOT = 350.0, 205.0


def shaft_r(H, z):
    """Radius of the shaft at rest: uneven, never a circle."""
    H, z = np.broadcast_arrays(np.asarray(H, float), np.asarray(z, float)); r = np.interp(z, [200, 235, 290, 335, 360], [96, 104, 128, 160, 176]); q = lambda a, b: np.stack([np.cos(H) * a, np.sin(H) * a, z * b], -1); return r * (1 + .30 * kern.noise(q(1.25, .011), 70).reshape(H.shape) + .16 * kern.noise(q(3.1, .03), 71).reshape(H.shape))


def shaft_g(z, t, k):
    """How far the shaft has opened: below it is narrow first and gives way, every cell in its own time."""
    u = ramp(7.6 + .35 * k, 9.05 + .25 * k, t); low = sst(345, 230, z); return (1 - low) * (.95 + .10 * u) + low * (.62 + .62 * u)


def ball(n=14, m=20):
    a = np.linspace(.12, math.pi - .12, n); th = np.arange(m) / m * 6.283185; v = np.stack([np.sin(a)[:, None] * np.cos(th), np.sin(a)[:, None] * np.sin(th), np.repeat(np.cos(a)[:, None], m, 1)], -1).reshape(-1, 3); f = grid(n, m); f = np.vstack([f[:, [2, 1, 0]], f[:, [3, 2, 0]]]); j = np.arange(m); k = (j + 1) % m; v = np.vstack([v, [0, 0, 1], [0, 0, -1]]); L = len(v)
    return v, np.vstack([f[:, ::-1] * 1, np.stack([np.full(m, L - 2), j, k], 1), np.stack([np.full(m, L - 1), (n - 1) * m + k, (n - 1) * m + j], 1)])


def tunnel(S):
    """The pore's shaft: single dry plates above, single plump living cells below, open at the foot into the tissue."""
    rng = np.random.default_rng(77); Q = S["tun"] = {}
    # plates
    H, Z, R = [], [], []
    for row, (step, wide) in enumerate(((4.3, 15.5), (6.5, 19), (8, 24))):            # roof tiles on the wall, two more rows behind them so that nothing shows through
        z = 286.0
        while z < 356:
            n = int(6.283 * (128 + row * 14 + (z - 290) * .7) / wide); H.append((np.arange(n) + rng.uniform(-.42, .42, n)) / n * 6.283185 + rng.uniform(0, 6)); Z.append(z + rng.uniform(-3, 3, n)); R.append(row * 11 + rng.uniform(-1.6, 1.6, n) + rng.choice([0, 0, 0, 0, 0, -5], n)); z += step
    H, Z, R = map(np.concatenate, (H, Z, R)); n = len(H); nr, nt = 5, 18; rr = np.array([.02, .5, .84, .97, 1.0]); th = np.arange(nt) / nt * 6.283185; k = rng.random((n, 12)); size = np.clip(np.exp(rng.normal(math.log(15.5), .34, n)), 8.5, 32); sides = rng.integers(5, 8, n); out = np.empty((n, nt))
    for i in range(n):                                         # the same outline as the skin's dead cells: five to seven sides with worn corners
        c = (np.arange(sides[i]) + rng.uniform(-.24, .24, sides[i])) * 6.283185 / sides[i]; d = rng.uniform(.78, 1.12, sides[i]); out[i] = (np.maximum(np.cos(th[None] - c[:, None]), 0) ** 22 / d[:, None] ** 22).sum(0) ** (-1 / 22)
    out = np.minimum(out, 1.35); rho = rr[None, :, None] * out[:, None] * size[:, None, None]; x, y = rho * np.cos(th), rho * np.sin(th) * (.75 + .25 * k[:, 3])[:, None, None]; curl = np.where(k[:, 4] < .13, .30, .05)[:, None, None]; top = curl * size[:, None, None] * ((k[:, 0][:, None, None]) * rr[None, :, None] ** 2.2 + (k[:, 1] - .5)[:, None, None] * x * y / size[:, None, None] ** 2); thick = .35 * np.sqrt(np.maximum(1 - rr ** 6, 0))[None, :, None]
    v = np.concatenate([np.stack([x, y, top + thick], -1).reshape(n, -1, 3), np.stack([x, y, top - thick], -1).reshape(n, -1, 3)], 1); g = grid(nr, nt); m = nr * nt; f = np.vstack([g, g[:, ::-1] + m]); F = (f[None] + np.arange(n)[:, None, None] * 2 * m).reshape(-1, 4)
    tilt = np.stack([rng.normal(.98, .10, n), rng.normal(0, .10, n)], 1); v[..., :2] *= .82; Q["plates"] = dict(H=H, Z=Z, R=shaft_r(H, Z) + R, v=v, tilt=tilt, spin=k[:, 5] * 6.3, k=k); o = mesh("plates", v.reshape(-1, 3), F, mats.plate()); put(o, "tone", np.repeat(k[:, 6], 2 * m)); put(o, "edge", np.tile(np.repeat(rr, nt), 2 * n)); put(o, "rest", (v + np.arange(n)[:, None, None] * 13.7).reshape(-1, 3)); S["plates"] = o
    # living cells
    C = []; D = []
    for row in range(3):
        z = 200.0
        while z < 304:
            c = int(6.283 * (110 + row * 12) / 12.4); h = (np.arange(c) + rng.uniform(-.3, .3, c)) / c * 6.283185 + rng.uniform(0, 6); zz = z + rng.uniform(-4, 4, c) + (0 if z > 214 else rng.uniform(-10, 4, c)); r = shaft_r(h, zz) + row * 11.5 + rng.uniform(-6, 6, c) + rng.choice([0, 0, 0, 0, -7, 9], c); C.append(np.stack([r * np.cos(h), r * np.sin(h), zz], 1)); D.append(np.full(c, row)); z += 9.8
    C, D = np.vstack(C), np.concatenate(D); n = len(C); k = rng.random((n, 8)); s = 6.0 + 4.2 * k[:, 0]
    for _ in range(12):                                        # push them apart until they only just press on each other
        for i0 in range(0, n, 400):
            d = C[i0:i0 + 400, None] - C[None]; l = np.linalg.norm(d, axis=2) + 1e-6; over = np.clip((s[i0:i0 + 400, None] + s[None]) * .74 - l, 0, None); over[l < 1e-5] = 0; C[i0:i0 + 400] += (d / l[..., None] * over[..., None]).sum(1) * .22
    b, f = ball(12, 17); m = len(b); q = b[None] * 1.1 + rng.random((n, 1, 3)) * 50; bump = 1 + .34 * kern.noise(q, 74).reshape(n, m) + .07 * kern.noise(q * 3, 75).reshape(n, m); sq = np.stack([.80 + .2 * k[:, 1], .95 + .28 * k[:, 2], .82 + .3 * k[:, 3]], 1); fl = sst(245, 300, C[:, 2]); sq = sq * np.stack([1 + .35 * fl, 1 + .35 * fl, 1 - .62 * fl], 1); v = b[None] * bump[..., None] * s[:, None, None] * 1.16 * sq[:, None]
    H = np.arctan2(C[:, 1], C[:, 0]); Q["cells"] = dict(H=H, Z=C[:, 2], R=np.hypot(C[:, 0], C[:, 1]), v=v, k=k); F = (f[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3); o = mesh("living cells", v.reshape(-1, 3), F, mats.stone()); put(o, "tone", np.repeat(k[:, 4], m)); put(o, "down", np.repeat(sst(300, 225, C[:, 2] + 24 * (k[:, 5] - .5)), m)); put(o, "rest", (v + np.arange(n)[:, None, None] * 17.3).reshape(-1, 3)); put(o, "mid", np.zeros((n * m, 3))); S["cells"] = o; print("plates", len(Q["plates"]["H"]), "living cells", n)
    # the bed behind them, and the flat rim under the skin
    nt, z = 300, np.concatenate([np.linspace(212, 326, 60), np.full(12, 327.0)]); back = np.concatenate([np.full(60, 0.0), np.linspace(10, 900, 12)]); th = np.arange(nt) / nt * 6.283185; Zg, Hg = np.meshgrid(z, th, indexing="ij"); Q["bed"] = dict(H=Hg, Z=Zg, R=shaft_r(Hg, Zg) + 33 + back[:, None] + 9 * kern.noise(np.stack([np.cos(Hg) * 6, np.sin(Hg) * 6, Zg * .06], -1), 76).reshape(Hg.shape)); o = mesh("bed", np.zeros((Hg.size, 3)), grid(len(z), nt), mats.bed()); put(o, "rest", np.stack([np.cos(Hg) * 150, np.sin(Hg) * 150, Zg], -1).reshape(-1, 3)); S["bed"] = o


def shaft_at(S, t):
    """Points of the plates, of the cells (and their middles) and of the bed."""
    Q = S["tun"]; out = []
    for name in ("plates", "cells"):
        p = Q[name]; k = p["k"]; H, Z, v = p["H"] + .008 * np.sin(t * 1.3 + k[:, 6] * 6.3), p["Z"] + .5 * np.sin(t * 1.1 + k[:, 7] * 6.3), p["v"]; R = p["R"] * shaft_g(p["Z"], t, k[:, 5]); er = np.stack([np.cos(H), np.sin(H), H * 0], 1); et = np.stack([-np.sin(H), np.cos(H), H * 0], 1); ez = np.array([0, 0, 1.0]); c = er * R[:, None] + ez * Z[:, None]
        if name == "plates":
            a, b = p["tilt"][:, 0] + .03 * np.sin(t * 1.7 + k[:, 8] * 6.3), p["tilt"][:, 1]; cs, sn = np.cos(p["spin"]), np.sin(p["spin"]); x, y = v[..., 0] * cs[:, None] - v[..., 1] * sn[:, None], v[..., 0] * sn[:, None] + v[..., 1] * cs[:, None]; zz = v[..., 2] - x * a[:, None] * -1 + y * b[:, None]; out.append((c[:, None] + x[..., None] * er[:, None] + y[..., None] * et[:, None] + zz[..., None] * ez).reshape(-1, 3))
        else:
            out.append((c[:, None] + v[..., :1] * er[:, None] + v[..., 1:2] * et[:, None] + v[..., 2:] * ez).reshape(-1, 3)); mid = np.repeat(c, v.shape[1], 0)
    b = Q["bed"]; R = b["R"] * np.where(b["Z"] < 326.5, shaft_g(b["Z"], t, .5), 1.05); return out[0], out[1], mid, np.stack([R * np.cos(b["H"]), R * np.sin(b["H"]), b["Z"]], -1).reshape(-1, 3)


def shaft_go(S, t, blur):
    p, c, mid, b = shaft_at(S, t); vel = (None,) * 4
    if blur:
        h = 1 / 240; u, w = shaft_at(S, t + h), shaft_at(S, t - h); vel = [(x - y) / (2 * h) for x, y in zip(u, w)]
    put(S["cells"], "mid", mid); move(S["plates"], p, vel[0]); move(S["cells"], c, vel[1]); move(S["bed"], b, vel[3])


def unseen(m):
    """The same material, but the camera looks straight through it; for light it stays."""
    m = m.copy(); m.name = "unseen"; n, l = m.node_tree.nodes, m.node_tree.links; out = next(x for x in n if x.type == "OUTPUT_MATERIAL" and x.is_active_output).inputs[0]; src = out.links[0].from_socket; x = n.new("ShaderNodeMixShader"); l.new(n.new("ShaderNodeLightPath").outputs["Is Camera Ray"], x.inputs[0]); l.new(src, x.inputs[1]); l.new(n.new("ShaderNodeBsdfTransparent").outputs[0], x.inputs[2]); l.new(x.outputs[0], out); return m


def vessel(S):
    """The wide vessel. Its seam runs along the side that faces us; two wall cells part there."""
    nu, nv = 380, 420; x = np.sinh(np.linspace(-1, 1, nu) * 2.2) / math.sinh(2.2) * 130; v = np.linspace(-1, 1, nv); a = (np.sign(v) * np.abs(v) ** 1.35) * math.pi; X, A = np.meshgrid(x, a, indexing="ij"); wob = kern.noise(np.stack([X * .05, np.cos(A) * 1.0, np.sin(A) * 1.0], -1), 90).reshape(X.shape); e, d, cu, cv, cid = paving(X + 60 + 4 * wob, (A + math.pi) * VR, 27, 11.4, 3, 2 * math.pi * VR); nuc = np.exp(-(cu / .16) ** 2 - (cv / .22) ** 2); seam = np.clip(1 - e * 9, 0, 1)
    S["ves"] = dict(X=X, A=A, R=VR + 1.1 * wob + .0, nuc=nuc, seam=seam); front = np.abs(A) < 1.75; rest = np.stack([X, A * VR, wob], -1).reshape(-1, 3); f = grid(nu, nv, close=False); m1 = mats.film("vessel wall", (.86, .47, .40), .07, .55, cells=True, wet_=.05); m2 = mats.far_wall(); o = mesh("vessel", np.zeros((nu * nv, 3)), f, m1); o.data.materials.append(m2); ang = np.abs(A.reshape(-1)[f[:, 0]]); across = (np.arange(len(f)) % (nv - 1) == nv // 2 - 1) & (np.abs(X.reshape(-1)[f[:, 0]]) < 16) & CLEAN; o.data.materials.append(unseen(m1)); o.data.polygons.foreach_set("material_index", np.where(across, 2, ang > 1.95).astype(np.int32)); put(o, "rest", rest); put(o, "nuc", nuc.ravel()); put(o, "seam", seam.ravel()); o.visible_shadow = False; S["vessel"] = o


def vessel_at(S, t):
    q = S["ves"]; X, A = q["X"], q["A"]; op = float(ramp(12.7, 14.05, t)); O = (.62 * op * np.exp(-(np.abs(X) / 11) ** 2.6) * (1 + .12 * np.sin(X * .5 + 1) + .05 * np.sin(X * 1.7 + np.sign(A)))); a = np.abs(A); a1 = O + a * (math.pi - O) / math.pi; sg = np.where(A >= 0, 1, -1); lip = np.exp(-((a1 - O) / .10) ** 2) * op * np.exp(-(X / 13) ** 2)
    R = q["R"] + 1.0 * lip + q["nuc"] * np.where(a > 1.95, -1.5, 1.2) + .18 * np.sin(t * 6.9 - X * .05) + .12 * np.sin(X * .9 + A * 5 + t); a2 = sg * a1; return (VC + X[..., None] * E1 + (R * np.sin(a2))[..., None] * E2 + (R * np.cos(a2))[..., None] * E3).reshape(-1, 3)


def white_cell(S, q):
    nr, nt = (860, 1100) if q == "final" else (620, 800); x = np.linspace(0, 1, nr); phi = np.sinh(x * 3.1) / math.sinh(3.1); phi = .55 * phi + .45 * x ** 1.6; phi = phi * math.pi; phi[0] = 1e-5; S["phi"], S["nt"] = phi, nt; print("rings", nr, "step near the axis", phi[60] * 6.7 / 60)
    blobs = [((1.5, 2.6, -1.7), 1.25, 1.0), ((2.9, 1.9, -1.9), 1.35, 1.0), ((3.7, .5, -1.8), 1.3, 1.0), ((3.3, -1.0, -1.5), 1.15, .9), ((-3.6, -1.6, -2.2), .8, .35)]; m = mats.white(blobs); S["blobs"] = blobs; o = mesh("white cell", np.zeros((nr * nt, 3)), grid(nr, nt)[:, ::-1], m); S["white"] = o; S["wm"] = m; put(o, "skin", np.zeros((nr * nt, 4)))
    rng = np.random.default_rng(8); n = 5200; r = np.sqrt(rng.random(n)) * .62 + .02; i = np.searchsorted(phi / math.pi, r * .75); j = rng.integers(0, nt, n); S["hi"] = np.clip(i, 2, nr - 3) * nt + j; S["hl"] = rng.uniform(.10, .28, n); S["hd"] = rng.normal(size=(n, 3)); S["hk"] = rng.random((n, 3)) * 6.3; k = 7; S["hu"] = np.linspace(0, 1, k); S["hairs"], _ = curves("fine hairs", [np.zeros((k, 3))] * n, [np.array([1, .95, .9, .82, .74, .62, .35]) * .0125 * rng.uniform(.8, 1.25) for _ in range(n)], mats.hairs())


def cup(t):
    """How far the fold is (0..1), and how deep the floor."""
    return float(ramp(14.2, 16.4, t)), float(ramp(14.6, 16.6, t))


def floor(t):
    """How far the floor of the cup has thinned to a film, and how far it has drawn back."""
    f = t * 60; return float(ramp(960, 1008, f)), float(ramp(998, 1070, f))


def white_at(S, t, attrs=True):
    a, b = cup(t); crawl = .22 * math.sin(t * .8); return kern.wbc(S["phi"], S["nt"], CELL_AX, (CELL_C[0], CELL_C[1], CELL_C[2]), ROT + .05 * crawl, t, a, b, attrs, *floor(t))


def fuzz(S, q):
    """All the small things that ride on the skin of the cell near the cup. Each keeps its place on the skin (a point of the grid)."""
    rng = np.random.default_rng(18); phi, nt, nr = S["phi"], S["nt"], len(S["phi"]); at = lambda r: np.clip(np.searchsorted(phi, np.arcsin(np.clip(r / 6.0, 0, .99))), 2, nr - 3); n = 15000; r = np.concatenate([.18 + .95 * np.sqrt(rng.random(n * 8 // 10)), 1.0 + 1.6 * rng.random(n - n * 8 // 10) ** 1.5])
    S["fi"] = at(r) * nt + rng.integers(0, nt, n); S["fl"] = np.clip(np.exp(rng.normal(math.log(.042), .38, n)), .02, .10); S["fd"] = rng.normal(size=(n, 3)); S["fk"] = rng.random((n, 3)) * 6.3; S["fu"] = np.linspace(0, 1, 5); S["fuzz"], _ = curves("fuzz", [np.zeros((5, 3))] * n, [np.array([1, .9, .8, .65, .35]) * .0034 * rng.uniform(.7, 1.3) for _ in range(n)], mats.hairs())
    b, f = ball(7, 10); m = len(b); n = 2200; r = np.concatenate([.20 + .85 * np.sqrt(rng.random(n * 6 // 10)), 1.0 + .35 * rng.random(n - n * 6 // 10) ** 1.5]); S["bi"] = at(r) * nt + rng.integers(0, nt, n); S["bs"] = np.clip(np.exp(rng.normal(math.log(.0125), .42, n)), .005, .034); S["bv"] = b; o = mesh("protein", np.zeros((n * m, 3)), (f[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3), mats.bead()); put(o, "tone", np.repeat(rng.random(n), m)); S["beads"] = o
    b, f = ball(16, 24); m = len(b); n = 26; r = np.concatenate([rng.uniform(.70, .90, 15), rng.uniform(1.2, 2.3, 11)]); S["vi"] = at(r) * nt + rng.integers(0, nt, n); S["vk"] = rng.random((n, 4)); S["vb"] = b; S["bubbles"] = mesh("bubbles", np.zeros((n * m, 3)), (f[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3), mats.bubble())
    n = 15; a = rng.uniform(0, 1, n); S["ti"] = np.stack([(a * nt).astype(int), ((a + rng.uniform(.18, .42, n)) % 1 * nt).astype(int)], 1); S["tb"] = rng.uniform(1014, 1064, n) / 60; S["tu"] = np.linspace(0, 1, 12); S["tr"] = np.stack([(.0026 + .012 * (1 - S["tu"]) ** 2.5) * k for k in np.repeat(rng.uniform(.7, 1.5, n), 2)]); S["threads_"], _ = curves("strands", [np.zeros((12, 3))] * (2 * n), list(S["tr"]), mats.hairs())
    b, f = ball(30, 40); S["void"] = mesh("void", b * np.array([5.5, 3.6, 4.3]) + np.array([0, 0, -1.62]), f, mats.void()); S["void"].rotation_euler = (0, 0, ROT)
    for k in ("diffuse", "glossy", "transmission", "shadow", "volume_scatter"):
        setattr(S["void"], "visible_" + k, False)
    d = bpy.data.lights.new("light of the next place", "POINT"); d.shadow_soft_size = .30; d.color = (1.0, .74, .62); d.energy = 0; o = bpy.data.objects.new("light of the next place", d); bpy.context.scene.collection.objects.link(o); o.location = (0, 0, 2.95); o.visible_camera = False; S["inner"] = o; return [S["fuzz"], S["beads"], S["bubbles"], S["threads_"], S["void"]]


def _hold(o, p):
    h = o.data; h.attributes["position"].data.foreach_set("vector", p.astype(np.float32).ravel()); h.update_tag()


def riders(S, g, film, t):
    """Where the riders are, for a given skin g (rings, spokes, 3)."""
    nt = S["nt"]
    def on(idx):
        i, j = idx // nt, idx % nt; n = np.cross(g[i + 1, j] - g[i - 1, j], g[i, (j + 1) % nt] - g[i, j - 1]); return g[i, j], n / (np.linalg.norm(n, axis=1)[:, None] + 1e-9), 1 - np.clip(film[i, j] * 3, 0, 1)
    out = {}; r, n, k = on(S["fi"]); grow = float(ramp(14.2, 15.6, t)); d = n + .45 * S["fd"]; d /= np.linalg.norm(d, axis=1)[:, None]; u = S["fu"]; bend = .30 * np.sin(S["fk"] * 5) + .16 * np.sin(t * 2.6 + S["fk"]); out["fuzz"] = r[:, None] - n[:, None] * .004 + (u[None, :, None] * d[:, None] + (u ** 2)[None, :, None] * bend[:, None]) * (S["fl"] * k * grow)[:, None, None]
    r, n, k = on(S["bi"]); s = S["bs"] * k * grow; out["beads"] = ((r + n * s[:, None] * .45)[:, None] + S["bv"][None] * s[:, None, None]).reshape(-1, 3)
    r, n, k = on(S["vi"]); q = S["vk"]; life = np.mod(t / (1.7 + 1.3 * q[:, 0]) + q[:, 1], 1.0); size = (.035 + .065 * q[:, 2] ** 2) * sst(0, .30, life) * (1 - sst(.80, 1, life)) * k * float(ramp(15.0, 16.0, t)); off = np.where(life < .34, .55, .55 + 5.5 * (life - .34)); up = np.array([0, 0, 1.0]); way = n * .8 + up * .45; c = r + way * (size * off + .10 * sst(.34, 1, life) * (size > 0))[:, None]; stretch = 1 + .35 * np.exp(-((life - .34) / .07) ** 2); v = S["vb"][None] * size[:, None, None]; al = (v @ n[..., None])[..., 0]; v = v + al[..., None] * n[:, None] * (stretch - 1)[:, None, None]; out["bubbles"] = (c[:, None] + v).reshape(-1, 3)
    A, B = g[1, S["ti"][:, 0]], g[1, S["ti"][:, 1]]; M = (A + B) / 2 - np.array([0, 0, .06]); e = np.where(t < S["tb"], 1.0, np.exp(-np.maximum(t - S["tb"], 0) / .13)); u = S["tu"][None, :, None]; wob = lambda s: (.05 * np.sin(u * 7 + t * 9 + s) * u * ((1 - e) * e)[:, None, None]) * np.array([.6, .5, 1.0]); P = [X[:, None] + (M - X)[:, None] * u * e[:, None, None] - np.array([0, 0, 1.0]) * .03 * np.sin(u * 3.14) + wob(s) for s, X in ((0, A), (2, B))]; out["strands"] = np.stack(P, 1).reshape(-1, 3); return out


def white_go(S, t, blur):
    co, at = white_at(S, t); shape = (len(S["phi"]), S["nt"], 3); f = t * 60; near = f >= 840; film = at[:, 3].reshape(shape[:2]); vel = None; g = co.reshape(shape); now = riders(S, g, film, t) if near else {}; rv = {}
    if blur:
        h = 1 / 240; a = white_at(S, t + h, False)[0]; vel = (a - co) / h                                    # one side only: the skin is the dearest thing to compute
        if near:
            x = riders(S, a.reshape(shape), film, t + h); rv = {k: (x[k] - now[k]) / h for k in ("beads", "bubbles")}
            rv["bubbles"][np.linalg.norm(rv["bubbles"], axis=1) > 6] = 0
    put(S["white"], "skin", at, "FLOAT_COLOR"); move(S["white"], co, vel); i, j = S["hi"] // S["nt"], S["hi"] % S["nt"]; nt = S["nt"]; n = np.cross(g[i + 1, j] - g[i - 1, j], g[i, (j + 1) % nt] - g[i, j - 1]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; root = g[i, j]; u = S["hu"]
    d = n + .22 * S["hd"]; d /= np.linalg.norm(d, axis=1)[:, None]; bend = np.stack([np.sin(t * 2.1 + S["hk"][:, k]) for k in range(3)], 1) * .15 + .22 * np.sin(S["hk"] * 5); L = S["hl"] * (at[S["hi"], 1] > 2.2); p = root[:, None] - n[:, None] * .02 + (u[None, :, None] * d[:, None] + (u ** 2)[None, :, None] * bend[:, None]) * L[:, None, None]; _hold(S["hairs"], p)
    for o in S["small"]:
        hide = not (near if o is not S["void"] else f >= 958)
        if o.hide_render != hide:
            o.hide_render = o.hide_viewport = hide
    if near:
        _hold(S["fuzz"], now["fuzz"]); w = float(sst(.10, .45, floor(t)[1])); S["threads_"].data.attributes["radius"].data.foreach_set("value", (S["tr"] * w).astype(np.float32).ravel()); _hold(S["threads_"], now["strands"] - np.array([0, 0, 2.0]) * (w <= 0)); move(S["beads"], now["beads"], rv.get("beads")); move(S["bubbles"], now["bubbles"], rv.get("bubbles"))
    e = 2.6 * float(ramp(965, 1030, f))
    if abs(S["inner"].data.energy - e) > .01:
        S["inner"].data.energy = e
    nt_ = S["wm"].node_tree
    for k, (c, s, w) in enumerate(S["blobs"]):
        for a in range(3):
            nt_.nodes[f"blob{k}"].inputs[a].default_value = c[a] + .25 * math.sin(t * .5 + k * 1.3 + a * 2)
    for a, v in enumerate((.22 * t, .10 * math.sin(t), -.12 * t)):
        nt_.nodes["drift"].inputs[a].default_value = v


# ---- one large red cell that drifts across in front of the white cell, close to us
class Big:
    def __init__(s, mat):
        s.o, v = many("big red cell", 1, mat, 21, 64, 9); s.v = v * np.array([.99, .99, .90]); s.n = 1

    def at(s, t):
        f = t * 60; x = 20 * (f - 803) / 47; c = np.array([x * math.cos(.10) , -1.4 + .035 * x, 13.0 + .02 * x]); R = rotations(np.array([[.35, 1.0, .25]]), np.array([.75 + 1.5 * (f - 803) / 60]))[0]; v = s.v.copy(); v[:, 2] += .055 * (v[:, 0] ** 2 - .5 * v[:, 1] ** 2) + .02 * v[:, 0] * v[:, 1]; return v @ R.T + c, np.repeat(R[:, 2][None], len(v), 0)

    def go(s, t, blur):
        co, ax = s.at(t); h = 1 / 240; put(s.o, "axis", ax); move(s.o, co, (s.at(t + h)[0] - s.at(t - h)[0]) / (2 * h) if blur else None)


# ---- what is there at which frame
SHOW = {"tunnel": (0, 598), "tissue": (440, 858), "vessel": (440, 9999), "capillaries": (440, 858), "stream": (440, 9999), "white": (530, 9999), "big": (735, 856)}
CLEAN = __import__("os").environ.get("CLEAN") == "1"             # for 826 to 861 only: without the tissue (behind us by then, it only shades) and with the skin across the opening of the vessel not seen by the camera (its light stays). tools/soften.py fades the normal pictures into these: else the light steps at 859 and 862
if CLEAN:
    SHOW["tissue"] = SHOW["capillaries"] = (440, 500)


def build(q):
    S = dict(q=q); lo, hi = look.RANGE; need = lambda k: hi >= SHOW[k][0] and lo <= SHOW[k][1]; S["groups"] = g = {k: [] for k in SHOW}; S["lamp"] = look.window(250, size=150, strength=2.4, fill=.10, warm=(1.0, .60, .50)); S["watt"] = S["lamp"].data.energy / 2.4; S["lamp2"] = look.window(170, strength=1, fill=.10, warm=(1.0, .60, .50), name="Window inside"); S["watt2"] = S["lamp2"].data.energy; S["lamp"].data.energy = S["watt"] * 3.1; rbc = mats.red(ruby=True); S["ruby"] = [rbc.node_tree.nodes["ruby"].outputs[0]]
    me = bpy.data.meshes.new("backdrop"); import bmesh; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=60000); bm.to_mesh(me); bm.free(); me.materials.append(mats.backdrop()); o = bpy.data.objects.new("backdrop", me); bpy.context.scene.collection.objects.link(o)
    for k in ("diffuse", "glossy", "transmission", "shadow", "volume_scatter"):
        setattr(o, "visible_" + k, k == "transmission")
    if need("tunnel"):
        tunnel(S); g["tunnel"] += [S["plates"], S["cells"], S["bed"]]
    if need("tissue"):
        tissue(S); spindle(S); g["tissue"] += [*S["sway"], *S["clear"], *S["spindles"]]
    S["trains"] = []
    if need("capillaries"):
        wall = mats.film("capillary wall", (.92, .58, .47), .13, .75, wet_=.6, ruby=True); S["ruby"].append(wall.node_tree.nodes["ruby"].outputs[0])
        for i, p in enumerate([MAIN] + SIDE + BACK):
            ln = spline(p); near = i == 0; o = tube(f"capillary{i}", ln, 4.35, wall, 40 if i < 4 else 24, seed=20 + i); g["capillaries"].append(o); tr = Train(f"train{i}", ln, rbc, seed=30 + i, nr=15 if near else 9, nt=44 if near else 22, speed=11 + (i * 37 % 5) - 2); g["capillaries"].append(tr.o); S["trains"].append(tr)
    S["streams"] = []
    if need("vessel"):
        vessel(S); g["vessel"].append(S["vessel"])
    if need("stream"):
        S["streams"] = [Stream("red stream", 205, mats.red(.62), 3, nr=15, nt=44), Stream("platelets", 70, mats.pale(), 4, size=.34, squash=1.5, nr=9, nt=22)]; g["stream"] += [x.o for x in S["streams"]]
    if hi >= SHOW["big"][0] and lo <= SHOW["big"][1]:
        S["big"] = Big(mats.red(.8)); g["big"].append(S["big"].o)
    if need("white"):
        white_cell(S, q); S["small"] = fuzz(S, q); g["white"] += [S["white"], S["hairs"]]; [setattr(o, "hide_render", True) for o in S["small"]]
    # the window twice: one for the tissue, one for all that is in the wide vessel, which the tissue in front does not shade: else the light would jump when the tissue has passed
    a, b = bpy.data.collections.new("outside"), bpy.data.collections.new("inside"); c = bpy.data.collections.new("inside blockers")
    d = bpy.data.collections.new("shaft"); S["lamp3"] = look.window(6000, strength=1.9, fill=.10, warm=(1.0, .60, .50), name="Window shaft"); S["watt3"] = S["lamp3"].data.energy; S["lamp3"].light_linking.receiver_collection = d; S["lamp3"].light_linking.blocker_collection = d
    low = bpy.data.lights.new("from below", "AREA"); S["below"] = low; low.size = 260; low.color = (1.0, .64, .54); low.energy = .45 * math.pi * math.pi * 200 ** 2 * .5; S["belowwatt"] = low.energy; o = bpy.data.objects.new("from below", low); bpy.context.scene.collection.objects.link(o); o.location = (0, 0, 60); o.rotation_euler = (math.pi, 0, 0); o.light_linking.receiver_collection = d; o.light_linking.blocker_collection = d; o.visible_camera = False
    S["own"] = [(S["lamp"], "tissue"), (S["lamp2"], "vessel"), (S["lamp3"], "tunnel"), (o, "tunnel")]         # in Blender a lamp whose receiver collection is EMPTY lights everything: each lamp is only on while its own things are there
    for n in ("lamp", "lamp2", "lamp3"):
        S[n].visible_camera = False
    for k, obs in g.items():
        for x in obs:
            (d if k == "tunnel" else b if k in ("vessel", "stream", "white", "big") else a).objects.link(x)
            if k in ("stream", "white", "big"):
                c.objects.link(x)
    for x in S.get("small", []):
        b.objects.link(x); c.objects.link(x)
    if "inner" in S:
        e = bpy.data.collections.new("near the cup"); S["inner"].light_linking.receiver_collection = e; [e.objects.link(x) for x in [S["white"], *S["small"]]]
    S["lamp"].light_linking.receiver_collection = a; S["lamp"].light_linking.blocker_collection = a; S["lamp2"].light_linking.receiver_collection = b; S["lamp2"].light_linking.blocker_collection = c
    for o in bpy.data.objects:                                     # what has no 'velocity' of its own only moves as a whole: without this Cycles builds all fibres again for every moment of the blur, 1.5 s a picture
        if o.type == "CURVES" or o.name.startswith(("spindle", "capillary", "vessel", "backdrop", "void")):
            o.cycles.use_deform_motion = False
    return S


def _near(t):
    return float(ramp(9.62, 10.4, t) * (1 - ramp(11.3, 12.6, t)))


def _skin(t):
    return float(ramp(13.0, 14.0, t) * (1 - ramp(15.2, 16.2, t)))


def focus(t):
    """On the capillary while it is the hero, then on the front skin of the white cell; on the target in the frames of the joins."""
    d = zoom.distance(t); lip = 3.0 * float(ramp(15.2, 16.2, t)); return d - min(28 * _near(t) + 3.7 * _skin(t) + lip, .68 * d / UNIT) * UNIT


def opening(t):
    own = zoom.OPEN + .004 * _near(t) - .003 * _skin(t) * float(1 - ramp(15.6, 16.2, t)) - .0035 * float(ramp(15.6, 16.2, t))
    return own * (1 - .62 * zoom.smooth(7.7, 8.5, t) * (1 - zoom.smooth(9.3, 10.0, t)))         # the same lens as the skin until its last flake has left


def animate(S, f0, f1):
    t = np.arange(f0 - 1, f1 + 2) / 60
    for i, o in enumerate(S.get("sway", []) + S.get("spindles", [])):
        p = i * 1.7; look.keys(o, "location", f0 - 1, np.stack([1.1 * np.sin(t * .9 + p), .9 * np.sin(t * .73 + p * 2.1), .8 * np.sin(t * .6 + p * 1.3)], 1)); look.keys(o, "rotation_euler", f0 - 1, np.stack([.006 * np.sin(t * .8 + p), .006 * np.sin(t * .7 + p * 1.9), .010 * np.sin(t * .5 + p * .7)], 1))


def haze(t):
    """k: how fast things sink into the haze; its dark and light colour."""
    d = zoom.distance(t) / UNIT; k = float(np.exp(np.interp(math.log(d), [math.log(3), math.log(8), math.log(20), math.log(60), math.log(140), math.log(700), math.log(7000)], np.log([.012, .008, .0044, .0009, .0006, .0003, .00004]))))
    u = float(sst(13.2, 14.6, t)); a, b = np.array(mats.HAZE["dark"]), np.array(mats.HAZE["light"]); return k, a * (1 - u) + np.array((.055, .016, .016)) * u, b * (1 - u) + np.array((.40, .19, .15)) * u


OPENSKY = float(__import__("os").environ.get("OPENSKY", .8))         # the haze lights less once the shaft no longer stands over the tissue and shades it: no step at frame 599


RUBY = float(__import__("os").environ.get("RUBY", 1))              # the clearer red of the cells in the thin tubes, until 735


def update(S, f):
    import time; t0 = time.time(); t = f / 60; blur = bpy.context.scene.render.use_motion_blur; c = bpy.context.scene.cycles; bpy.context.scene.cycles_curves.shape = "THICK"
    c.adaptive_threshold = .022; c.adaptive_min_samples = 16; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 4; c.transparent_max_bounces = 24        # cheaper light paths: here everything is soft and translucent
    for k, obs in S["groups"].items():
        hide = not SHOW[k][0] <= f <= SHOW[k][1]
        for o in obs:
            if o.hide_render != hide:
                o.hide_render = o.hide_viewport = hide
    on = lambda k: S["groups"][k] and SHOW[k][0] <= f <= SHOW[k][1]
    for o, k in S["own"]:
        if o.hide_render == bool(on(k)):
            o.hide_render = o.hide_viewport = not on(k)
    if on("tunnel"):
        shaft_go(S, t, blur)
    if on("vessel"):
        move(S["vessel"], vessel_at(S, t))
    for x in S["trains"] if on("capillaries") else []:
        x.go(t, blur)
    for x in S["streams"] if on("stream") else []:
        x.go(t, blur)
    if on("big"):
        S["big"].go(t, blur)
    if on("white"):
        white_go(S, t, blur)
    up = float(sst(506, 554, f)); clear = .025 ** (1 - up)         # the foot of the shaft comes out of the dark as we get near: even steps for the eye, no switch
    if "below" in S:
        S["below"].energy = S["belowwatt"] * (.25 + .75 * up); S["lamp3"].data.energy = S["watt3"] * (.80 + .20 * up)
    e = S["watt2"] * (2.0 + .9 * float(sst(720, 860, f)) - .5 * float(sst(985, 1075, f))) * (.15 + .85 * up) * (1 + .22 * math.sin(t * 6.9) * float(1 - sst(560, 640, f)))
    if abs(S["lamp2"].data.energy / e - 1) > .002:
        S["lamp2"].data.energy = e
    e = S["watt"] * (1.5 + 1.6 * float(sst(545, 625, f))) * (.15 + .85 * up)      # deep down it is darker until we are there
    if abs(S["lamp"].data.energy / e - 1) > .002:
        S["lamp"].data.energy = e
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[1].default_value = .24 * (1 - .55 * float(sst(885, 985, f)))
    u = float(sst(780, 850, f)); w = bpy.context.scene.world.node_tree.nodes["Background"].inputs[0]; c = (1.0, .60 + .24 * u, .50 + .24 * u, 1.0)
    if max(abs(x - y) for x, y in zip(w.default_value, c)) > .001:
        w.default_value = c
    e = RUBY * (1 - float(sst(700, 735, f)))
    for x in S["ruby"]:
        if abs(x.default_value - e) > .001:
            x.default_value = e
    k, a, b = haze(t); n = mats.haze_group().nodes; n["k"].outputs[0].default_value = k; n["ambient"].outputs[0].default_value = (.48 + .52 * up if f <= SHOW["tunnel"][1] else OPENSKY + (.5 - OPENSKY) * float(sst(860, 985, f))); n["dry"].outputs[0].default_value = 1 - up; n["clear"].outputs[0].default_value = clear; n["dark"].outputs[0].default_value = (*a, 1); n["light"].outputs[0].default_value = (*b, 1)
    print(f"UPDATE {f} {time.time() - t0:.1f} s", flush=True)
