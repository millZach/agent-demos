"""The jungle from above: land, treetops, mist, lights, the maloca. Everything sits at P.EARTH in the scene; numbers here are room metres."""
import math, os
import bpy
import numpy as np
import look
import spkit as kit
import sppath as P
import spsky as S
import spcircle
from spkit import N

GROUND = [p for p in P.GROUND]
_c = np.stack([(P.R.p + P.O)[:, 0], (P.R.p + P.O)[:, 1]], 1)[:int(P.R.lift) + 200]
_cz = (P.R.p + P.O)[:int(P.R.lift) + 200, 2]


def to_river(xy):
    """Distance to the middle of the river minus its half width (0 at the bank), in blocks to stay small."""
    c = _c[::9]; w = P.R.w[:len(_c)][::9]; out = np.empty(len(xy))
    for i in range(0, len(xy), 20000):
        q = xy[i:i + 20000]; d = np.sqrt(((q[:, None] - c[None]) ** 2).sum(-1)) - w[None]; out[i:i + 20000] = d.min(1)
    q = np.c_[xy, np.zeros(len(xy))]; r = np.linalg.norm(xy, axis=1); far = np.clip((r - 22) / 30, 0, 1); return out + np.clip((r - 13) / 9, 0, 1) * (1 - far) * (2.2 * look.noise(q / 7, 34) + 1.0 * look.noise(q / 2.6, 35)) + far * (9.0 * look.noise(q / 46, 31) + 4.5 * look.noise(q / 17, 32) + 1.5 * look.noise(q / 6, 33) + 1.0)


def land(xy, d=None):
    """Height of the ground."""
    d = to_river(xy) if d is None else d; r = np.linalg.norm(xy, axis=1); q = np.c_[xy, np.zeros(len(xy))]
    h = 17 * look.noise(q / 420, 3) + 7 * look.noise(q / 150, 4) + 2 * look.noise(q / 50, 5); far = np.clip((r - 1200) / 5000, 0, 1); h = h + far * (70 * look.noise(q / 1300, 6) + 60 * np.maximum(0, look.noise(q / 2600, 7)))
    k = np.clip(d / 130, 0, 1); k = k * k * (3 - 2 * k); near = np.clip((r - 14) / 90, 0, 1); return P.WATER + .9 + (h + 13) * k * near + np.clip(d, -8, 0) * .5 - r * r / 9.0e6 * 1.0


def heave_nodes(n, g0):
    """The breath of the jungle: a slow swell that rolls outwards, and a lift with every ring of light."""
    pos = n.t.nodes.new("GeometryNodeInputPosition").outputs[0]; x, y, z = n.xyz(pos); r = n.length(n.join(x, y, 0.0)); t = n.t.nodes.new("GeometryNodeInputSceneTime").outputs["Seconds"]
    w = n.mul(n.sin(n.sub(n.mul(t, 2 * math.pi / 3.5036), n.div(r, 62.0))), n.ramp(r, 25, 260), 5.5); h = n.add(w, n.mul(S.rings(n, r, t), n.ramp(r, 12, 120), 5.0)); h = n.mul(h, kit.named(n, "loose"))
    sp = n.t.nodes.new("GeometryNodeSetPosition"); n.set(sp.inputs["Geometry"], g0); n.set(sp.inputs["Offset"], n.join(0.0, 0.0, h)); return sp.outputs[0]


def haze(n, sh, k=1.0):
    """Air between us and it: soft violet and rose with distance (instead of a true volume)."""
    d = n("ShaderNodeCameraData", out="View Distance"); dr = n.vec("NORMALIZE", n("ShaderNodeNewGeometry", out="Incoming")); x, y, z = n.xyz(dr); s = n.pow(n.add(n.mul(n.dot(n.join(n.mul(x, -1.0), n.mul(y, -1.0), 0.0), tuple(S.SUN)), .5), .5), 3.5)
    a = n.inv(n.math("EXPONENT", n.mul(n.div(n.max(n.sub(d, 120.0), 0.0), 7600.0 / k), -1.0))); return n.shmix(n.mul(a, .97), sh, n.emit(n.mix(s, (.046, .056, .130), (.33, .160, .185)), 1.0))


def leaf_material():
    def fn(n):
        oi = n.t.nodes.new("ShaderNodeObjectInfo"); rnd = oi.outputs["Random"]; loc = oi.outputs["Location"]; tint = S.instance_attr(n, "tint", "Color"); gl = S.instance_attr(n, "glow"); up = n.attr("up"); l = n.attr("leaf"); c = S.clock(n); e = P.EARTH; rel = n.vec("SUBTRACT", loc, tuple(e)); x, y, z = n.xyz(rel); r = n.length(n.join(x, y, 0.0))
        col = n.mix(n.min(n.mul(l, 1.15), 1.0), n.vscale(tint, .55), n.vscale(tint, 1.75)); col = n.mix(n.mul(n.inv(up), .75), col, (.004, .008, .006)); ring = S.rings(n, r, c[0])
        d = n("ShaderNodeBsdfDiffuse", col); tr = n("ShaderNodeBsdfTranslucent", n.vscale(col, 1.2)); g = n("ShaderNodeBsdfGlossy", (1, 1, 1), .42); b = n.shmix(.35, d, tr); b = n.shmix(.045, b, g)
        lit = n.mix(n.ramp(rnd, .34, .40), (.30, 1.0, .52), (1.0, .70, .24)); lit = n.mix(n.ramp(rnd, .70, .74), lit, (1.0, .34, .52)); lit = n.mix(n.ramp(rnd, .90, .92), lit, (.46, .56, 1.0)); lamp = n.ramp(l, .90, .97)
        wave = n.vec("MULTIPLY", col, (15.0, 7.6, 3.6)); own = n.mul(n.pow(up, 1.3), n.add(.10, l)); e1 = n.emit(wave, n.mul(own, n.add(CALM, n.mul(ring, SWELL)))); e2 = n.emit(lit, n.mul(lamp, n.add(.16, n.mul(gl, 1.2)), n.add(1.0, n.mul(ring, .5)))); e3 = n.emit(lit, n.mul(gl, own, n.add(.09, n.mul(ring, .06)))); return haze(n, n.shadd(n.shadd(b, e1), n.shadd(e2, e3)))
    return kit.material("space leaves", fn)


SHORE = .48          # how much of the forest's own light the open ground round the lake has


def land_material():
    def fn(n):
        p = n.vec("SUBTRACT", n("ShaderNodeNewGeometry", out="Position"), tuple(P.EARTH)); v = n.t.nodes.new("ShaderNodeTexVoronoi"); n.set(v.inputs["Vector"], n.vec("MULTIPLY", p, (1, 1, 0))); v.inputs["Scale"].default_value = 1 / 13.; k = v.outputs["Distance"]; rr = n.xyz(v.outputs["Color"])[0]; big = n.noise(p, .006, 4, .6); x, y, z = n.xyz(p); r = n.length(n.join(x, y, 0.0)); c = S.clock(n)
        col = n.mix(rr, (.012, .030, .012), (.034, .062, .018)); col = n.mix(n.mul(n.ramp(k, 0, .75), .8), col, (.003, .006, .005)); col = n.mix(n.ramp(big, .4, .7), col, n.vscale(col, 1.7)); g1 = n.noise(p, 1.3, 6, .7); g2 = n.noise(p, .16, 3, .5); grass = n.mix(g1, (.012, .034, .010), (.085, .150, .036)); grass = n.mix(n.ramp(g2, .48, .62), grass, n.vec("MULTIPLY", grass, (1.5, 1.15, .9))); col = n.mix(n.ramp(n.add(r, n.mul(g2, 14.0)), 26, 40), grass, col); ring = S.rings(n, r, c[0]); on = n.pow(rr, 5.0)
        open_ = n.mul(n.inv(n.ramp(r, 330, 640)), n.ramp(r, 34, 60)); moss = n.mix(n.ramp(n.add(n.mul(n.noise(p, .55, 5, .65), .5), n.mul(n.noise(p, .11, 4, .55), .5)), .36, .64), (.014, .042, .014), (.070, .160, .040)); moss = n.mix(n.mul(n.ramp(k, .25, .8), .55), moss, (.012, .026, .012)); col = n.mix(open_, col, moss)          # the open ground round the lake: moss and fern in the light of the forest, not a black strip
        em = n.emit(n.mix(n.xyz(v.outputs["Color"])[1], (.12, .95, .60), (1.0, .72, .24)), n.mul(n.add(n.add(.006, n.mul(on, .16)), n.mul(ring, n.add(.003, n.mul(on, .08)))), n.inv(n.ramp(k, .1, .6)), n.ramp(n("ShaderNodeCameraData", out="View Distance"), 900, 1700))); em = n.shadd(em, n.emit(n.vec("MULTIPLY", col, (15.0, 7.6, 3.6)), n.mul(open_, SHORE, n.add(CALM, n.mul(ring, SWELL))))); nm = n.bump(n.inv(k), .9, 5.0); return haze(n, n.shadd(n("ShaderNodeBsdfDiffuse", col, Normal=nm), em))
    return kit.material("space land", fn)


def ground(c):
    """Round land, finer near us."""
    r = np.r_[0, np.linspace(8, 60, 80), np.geomspace(61, 9000, 180)]; a = np.linspace(0, 2 * np.pi, 361)[:-1]; A, Q = np.meshgrid(a, r); xy = np.stack([Q * np.sin(A), Q * np.cos(A)], -1).reshape(-1, 2); d = to_river(xy); z = land(xy, d); rr = np.linalg.norm(xy, axis=1); z = z + np.clip((rr - 1900) / 700, 0, 1) * np.clip(d / 30, 0, 1) * 17 * (1 + .35 * look.noise(np.c_[xy, z * 0] / 25, 9))
    o = kit.mesh("space land", np.c_[xy, z], kit.grid(len(r), 360, True)[:, ::-1], land_material(), c=c, loose=np.clip(d / 60, 0, 1)); o.location = P.EARTH; kit.geo(o, "heave", lambda n, gi: heave_nodes(n, gi.outputs[0])); return o


# ------------------------------------------------------------------ treetops
def crown(rng, kind, q):
    """One treetop: boughs that carry clumps, every clump covered with rosettes of folded leaves, a dark heart inside so that no sky shows through. Returns points, quads, height in the crown 0..1, leaf shade."""
    R_, H, clumps, ros, leaf, wide = {"dome": (7.5, 6.5, 64, 19, .62, .44), "giant": (15, 7, 150, 17, .72, .40), "tall": (5.5, 9, 56, 19, .50, .36), "lace": (9, 4.5, 110, 15, .40, .30), "bloom": (6.5, 5, 80, 20, .40, .62), "big": (10, 9, 90, 15, .95, .52)}[kind]
    ros = ros if q == "final" else max(8, int(ros * .7)); m = 7
    th = np.pi * (3 - np.sqrt(5)) * np.arange(clumps) + rng.normal(0, .35, clumps); ph = np.sqrt((np.arange(clumps) + .5) / clumps) ** .92; lob = 1 + .18 * np.sin(th * 3 + rng.uniform(0, 6)) + .11 * np.sin(th * 5 + rng.uniform(0, 6)); rad = R_ * ph * (1 + rng.normal(0, .10, clumps)) * lob
    zc = H * np.sqrt(np.maximum(0, 1 - (ph * .97) ** 2)) * (1 + rng.normal(0, .10, clumps)) - H * .42 * np.clip((ph - .80) / .20, 0, 1) ** 1.3; C = np.stack([rad * np.cos(th), rad * np.sin(th), zc], 1); size = R_ * rng.uniform(.16, .31, clumps) * (1.15 - .3 * ph); tone = rng.normal(0, .13, clumps)
    n = clumps * ros; k = np.repeat(np.arange(clumps), ros); d = P.unit(rng.normal(0, 1, (n, 3)) + np.array([0, 0, .85])); d[:, 2] = np.abs(d[:, 2]) * .9 - .18; c = C[k] + d * (size[k] * rng.uniform(.80, 1.10, n))[:, None] * np.array([1, 1, .74]); nn = P.unit(d * .8 + np.array([0, 0, .55]) + rng.normal(0, .28, (n, 3))); ax = P.unit(np.cross(nn, rng.normal(0, 1, (n, 3)))); ay = np.cross(nn, ax)
    A = (np.arange(m) * 2 * np.pi / m)[None] + rng.uniform(0, 6.28, n)[:, None] + rng.normal(0, .16, (n, m)); out = np.cos(A)[..., None] * ax[:, None] + np.sin(A)[..., None] * ay[:, None]; tilt = np.radians(rng.normal(24, 13, (n, m)))[..., None]; N_ = nn[:, None]; dr = out * np.cos(tilt) + N_ * np.sin(tilt); L = (leaf * rng.uniform(.72, 1.22, (n, m)))[..., None]; side = np.cross(dr, N_); side = P.unit(side); up_ = np.cross(side, dr); base = c[:, None] + dr * L * .06; W = L * wide * .5
    mid = base + dr * L * .48 - up_ * L * .035; tip = base + dr * L - N_ * L * .20; l1, r1 = mid + side * W + up_ * L * .075, mid - side * W + up_ * L * .075; v = np.stack([base, l1, mid, r1, tip], 2).reshape(-1, 3); i = np.arange(n * m)[:, None] * 5; f = np.concatenate([i + [0, 2, 4, 1], i + [0, 3, 4, 2]])
    up = np.clip((v[:, 2] / H) * .5 + np.repeat(d[:, 2], m * 5) * .55 + .14, 0, 1); shade = np.clip(np.repeat(rng.normal(.45, .17, n * m), 5) + np.repeat(tone[k], m * 5) + np.tile([-.10, .02, -.04, .02, .12], n * m), 0, .86); lamp = np.repeat(rng.random(n * m) < .012, 5); shade = np.where(lamp, 1.0, shade)
    a, b = np.meshgrid(np.linspace(0, np.pi * .50, 9), np.linspace(0, 2 * np.pi, 19)[:-1], indexing="ij"); lo = np.interp(b.ravel() % 6.2832, np.sort(th % 6.2832), lob[np.argsort(th % 6.2832)]); hv = np.stack([np.sin(a).ravel() * np.cos(b).ravel() * lo * R_ * .74, np.sin(a).ravel() * np.sin(b).ravel() * lo * R_ * .74, np.cos(a).ravel() * H * .80 - .2], 1); hv = hv * (1 + .20 * look.noise(hv / R_ * 5.0 + 3, 41))[:, None]
    return np.r_[v, hv], np.r_[f, kit.grid(9, 18, True) + len(v)], np.r_[up, np.full(len(hv), .30)], np.r_[shade, np.full(len(hv), .12)]


def palm(rng, q):
    n = 17; V, F, U, Sh = [], [], [], []; c = 0
    for i in range(n):
        a = i * 2.39996 + rng.normal(0, .1); L = rng.uniform(3.2, 4.3); tilt = math.radians(rng.uniform(5, 55) * (1 - i / n * .7) + 5 * (i < 5)); m = 22 if q == "final" else 14; u = np.linspace(.08, 1, m); r = L * u * math.cos(tilt * .6); z = L * (u * math.sin(tilt) - .75 * u ** 2.2); sp = np.stack([r * math.cos(a), r * math.sin(a), z], 1); side = np.array([-math.sin(a), math.cos(a), 0])
        for sgn in (-1, 1):
            l = 1.05 * np.sin(np.pi * np.clip(u * .9 + .08, 0, 1)) ** .7 * rng.uniform(.85, 1.1, m); tip = sp + side * (sgn * l)[:, None] * .82 + np.array([math.cos(a), math.sin(a), 0]) * l[:, None] * .45 - np.array([0, 0, 1]) * (l * .42)[:, None]; w = L / m * .36; al = np.array([math.cos(a), math.sin(a), 0]) * w
            q0 = np.stack([sp - al, sp + al, tip + al * .25, tip - al * .25], 1).reshape(-1, 3); V.append(q0); F.append(np.arange(4 * m).reshape(m, 4) + c); c += 4 * m; U.append(np.repeat(.55 + .45 * u, 4)); Sh.append(np.repeat(rng.uniform(.3, .9, m), 4))
    return np.concatenate(V), np.concatenate(F), np.concatenate(U), np.concatenate(Sh)


CALM, SWELL = float(os.environ.get("CALM", .115)), float(os.environ.get("SWELL", .075))          # light of the forest between the swells, and what a swell adds
KINDS = ["dome", "dome", "big", "tall", "lace", "bloom", "giant", "palm", "palm"]


MAP = (-1580., -640., 3160., 2680., 2.0)          # the piece of land the canopy map covers: west, south, width, depth, metres to a pixel


def canopy(p, base, sc, kind):
    """How high the leaves reach at every place, as a picture the mist can look up: it thins out softly before it touches a treetop (a sheet that cuts through crowns shows torn edges)."""
    x0, y0, w, d, cell = MAP; nx, ny = int(w / cell), int(d / cell); R_, H = np.array([7.5, 7.5, 10, 5.5, 9, 6.5, 15, 4.3, 4.3])[kind] * sc * 1.12, np.array([6.5, 6.5, 9, 9, 4.5, 5, 7, 4, 4])[kind] * sc; Z = np.full(nx * ny, P.WATER + .3, np.float32); i, j = np.floor((p[:, 0] - x0) / cell).astype(int), np.floor((p[:, 1] - y0) / cell).astype(int); m = int(R_.max() / cell) + 1; o = np.argsort(-R_); p, base, R_, H, i, j = p[o], base[o], R_[o], H[o], i[o], j[o]          # the large ones first: far from a trunk only they count
    for a in range(-m, m + 1):
        for b in range(-m, m + 1):
            k = int(np.searchsorted(-R_, -max(0., (math.hypot(a, b) - 1.5) * cell)))
            if not k: continue
            I, J = i[:k] + a, j[:k] + b; r = np.hypot((I + .5) * cell + x0 - p[:k, 0], (J + .5) * cell + y0 - p[:k, 1]) / R_[:k]; ok = (r < 1) & (I >= 0) & (I < nx) & (J >= 0) & (J < ny); np.maximum.at(Z, (J * nx + I)[ok], (base[:k] + H[:k] * np.sqrt(np.maximum(0, 1 - r * r)))[ok].astype(np.float32))
    Z = Z.reshape(ny, nx)
    for _ in range(2): Z[1:-1, 1:-1] = (Z[1:-1, 1:-1] * 2 + Z[:-2, 1:-1] + Z[2:, 1:-1] + Z[1:-1, :-2] + Z[1:-1, 2:]) / 6
    old = bpy.data.images.get("space canopy")
    if old: bpy.data.images.remove(old)
    im = bpy.data.images.new("space canopy", nx, ny, alpha=False, float_buffer=True, is_data=True); im.pixels.foreach_set(np.stack([Z, Z, Z, Z * 0 + 1], -1).ravel()); im.update(); return im


def trees(c, q):
    src = kit.hidden("space trees"); m = leaf_material()
    for i, k in enumerate(KINDS):
        rng = np.random.default_rng(60 + i); v, f, u, s = palm(rng, q) if k == "palm" else crown(rng, k, q); kit.mesh(f"space tree {i:02d} {k}", v, f, m, c=src, smooth=False, up=u, leaf=s)
    rng = np.random.default_rng(8); far = 2300 if q == "final" else 1700; P_, step = [], 9.0
    # closer together near us, wider apart (and larger) further out
    for lo, hi, st in ((21, 95, 4.5), (95, 420, 7.6), (420, 1000, 9.4), (1000, far, 12.5)):
        g = np.arange(-hi, hi, st); X, Y = np.meshgrid(g, g); p = np.stack([X.ravel(), Y.ravel()], 1) + rng.uniform(-.42, .42, (X.size, 2)) * st; r = np.linalg.norm(p, axis=1); ang = np.abs(np.arctan2(p[:, 0], p[:, 1])); p = p[(r >= lo) & (r < hi) & ((r < 420) | (ang < 1.25)) & ((r < 700) | (ang < .95))]; P_.append(np.c_[p, np.full(len(p), st / 8.4)])
    p = np.concatenate(P_); d = to_river(p[:, :2]); keep = d > 2.5; p, d = p[keep], d[keep]; n = len(p); z = land(p[:, :2], d); kind = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8])[np.searchsorted(np.cumsum([.20, .20, .155, .12, .10, .035, .035, .08, .075]), rng.random(n) * .999)]; kind[(d < 9) & (rng.random(n) < .45)] = 7
    big = np.array([1, 1, 1, 1, 1, 1, 1.0, 1, 1])[kind]; h = np.where(kind == 6, 27, np.where(kind >= 7, 12, 15)) * rng.uniform(.75, 1.2, n) * np.clip(.55 + d / 40, .55, 1); sc = p[:, 2] * rng.uniform(.75, 1.2, n) * big * np.clip(.7 + d / 60, .7, 1)
    base = np.array([(.050, .118, .030), (.034, .096, .040), (.026, .080, .036), (.072, .135, .034), (.090, .150, .055), (.50, .20, .34), (.040, .092, .032), (.080, .145, .040), (.058, .125, .046)])[kind]; bl = kind == 5; pick = np.array([(.80, .56, .10), (.78, .30, .46), (.46, .30, .78), (.82, .78, .70), (.84, .40, .20)])[rng.integers(0, 5, n)]; base[bl] = pick[bl]; tint = base * rng.uniform(.65, 1.4, (n, 1)) * rng.uniform(.88, 1.12, (n, 3)); glow = (rng.random(n) < .16) * rng.uniform(.3, 1.0, n)
    # bushes and young palms that hang over the banks
    m_ = 60000; g2 = np.random.default_rng(12); bp = g2.uniform(-1, 1, (m_, 2)) * np.array([620, 620]) + np.array([0, 380]); bd = to_river(bp); br_ = np.linalg.norm(bp, axis=1); ok = (bd > -2.2) & (bd < 5) & (br_ > 15.5); bp, bd = bp[ok], bd[ok]; nb = len(bp); bz = land(bp, bd); bs = g2.uniform(.20, .46, nb) * np.where(np.linalg.norm(bp, axis=1) < 45, .7, 1); bk = np.array([0, 1, 3, 4, 7])[g2.integers(0, 5, nb)]; bt = np.array([(.050, .118, .030), (.034, .096, .040), (.026, .080, .036), (.072, .135, .034), (.090, .150, .055)])[g2.integers(0, 5, nb)] * g2.uniform(.6, 1.3, (nb, 1))
    p = np.r_[p, np.c_[bp, bs]]; d = np.r_[d, bd]; z = np.r_[z, np.maximum(bz, P.WATER)]; h = np.r_[h, np.where(bk == 7, g2.uniform(1.0, 3.5, nb), g2.uniform(-.6, .5, nb))]; sc = np.r_[sc, np.where(bk == 7, bs * 1.7, bs)]; kind = np.r_[kind, bk]; tint = np.r_[tint, bt]; glow = np.r_[glow, (g2.random(nb) < .22) * g2.uniform(.3, 1, nb)]; n += nb; print("bushes", nb)
    # undergrowth in the clearing: ferns, tufts and flowering shrubs, knee to shoulder high, thicker towards the trees
    g3 = np.random.default_rng(14); u_ = g3.uniform(-1, 1, (5200, 2)) * 34; ur = np.linalg.norm(u_, axis=1); ud = to_river(u_); clump = look.noise(np.c_[u_, 0 * ur] / 5.5, 36); ok = (ud > .3) & (ur > 9.5) & (ur < 33) & (g3.random(len(u_)) < np.clip((ur - 8) / 16, .12, 1) * np.clip(.45 + 1.5 * clump, 0, 1)); u_, ud, ur = u_[ok], ud[ok], ur[ok]; nu = len(u_); uk = np.array([0, 3, 4, 5, 7, 8, 7])[g3.integers(0, 7, nu)]; us = g3.uniform(.05, .15, nu) * np.where(uk >= 7, 3.2, 1); ut = np.array([(.055, .125, .030), (.040, .105, .040), (.085, .150, .040), (.105, .150, .050)])[g3.integers(0, 4, nu)] * g3.uniform(.6, 1.3, (nu, 1)); fl = uk == 5; ut[fl] = pick[:nu][fl]
    p = np.r_[p, np.c_[u_, us]]; d = np.r_[d, np.zeros(nu)]; z = np.r_[z, land(u_, ud)]; h = np.r_[h, np.where(uk >= 7, us * 2.2, -us * .8)]; sc = np.r_[sc, us]; kind = np.r_[kind, uk]; tint = np.r_[tint, ut]; glow = np.r_[glow, (g3.random(nu) < .1) * .5]; n += nu; print("undergrowth", nu)
    # nothing may brush our eyes: no crown nearer than its own size to the way we fly, unless it stays well under us
    W = np.array([P._old_pos(t) + P.O for t in np.arange(29.3, 34.0, .006)]); tall = z + h + sc * np.array([6.5, 6.5, 9, 9, 4.5, 5, 7, 4, 4])[kind]; reach = sc * np.array([7.5, 7.5, 10, 5.5, 9, 6.5, 15, 4.3, 4.3])[kind] + 7; bad = np.zeros(n, bool)
    for w in W: bad |= (np.hypot(p[:, 0] - w[0], p[:, 1] - w[1]) < reach) & (tall > w[2] - 9)
    # and nothing may stand between us and the open roof while it lies below us (31.5 to 32.6 s), not even when the swell and the rings lift it: a glade of low shrubs opens towards us there
    low = np.zeros(n, bool); loose = np.clip(d / 40, .1, 1); lifted = tall + 11 * loose
    for t in np.arange(31.5, 32.62, .02):
        w = P._pos(t) + P.O; far = math.hypot(w[0], w[1]); a = -w[:2] / far; u = (p[:, :2] - w[:2]) @ a; side = np.abs((p[:, 0] - w[0]) * a[1] - (p[:, 1] - w[1]) * a[0]); low |= (u > 0) & (u < far - 13) & (side < reach - 4 + 9.5 * u / far) & (lifted > w[2] + (1.5 - w[2]) * u / far)
    # nor may a crown pop up beside us for two or three frames while we race over the land (up to 25 m a frame): what would reach up to our horizon within 110 m becomes low there
    quick = np.zeros(n, bool)
    for t in np.arange(33.0, 33.95, .004): w = P._pos(t) + P.O; off = np.hypot(p[:, 0] - w[0], p[:, 1] - w[1]); quick |= (off < 110) & (tall + 5 * loose > w[2] - .03 * off)
    print("made low beside the fast way", int((quick & ~low & ~bad).sum())); low |= quick
    low &= sc > .16; loose[low] = .12; sc[low] = sc[low] * .30; h[low] = .4; kind[low & (kind == 6)] = 4; print("made low before the house", int(low.sum()))
    keep = ~bad; nu = int(keep[n - nu:].sum()); p, d, z, h, sc, kind, tint, glow, loose = (v[keep] for v in (p, d, z, h, sc, kind, tint, glow, loose)); print("trees taken out of our way", int(bad.sum())); n = len(p)
    canopy(p, z + h, sc, kind)
    o = kit.scatter("space forest", src, np.c_[p[:, :2], z + h], np.c_[rng.normal(0, .07, (n, 2)), rng.uniform(0, 6.28, n)], np.c_[sc, sc, sc * rng.uniform(.8, 1.2, n)], kind, c=c, extra=heave_nodes, tint=np.c_[tint, np.ones(n)], glow=glow, loose=loose); o.location = P.EARTH; print("trees", n); return o, np.c_[p[:, :2], z + h][:n - nu], sc[:n - nu]


def fireflies(c, cam, tops, q):
    """Lights in and over the treetops. They swell as the rings of light pass."""
    def fn(n):
        k = n.math("ABSOLUTE", n.dot(n("ShaderNodeNewGeometry", out="Normal"), n("ShaderNodeNewGeometry", out="Incoming"))); t = S.clock(n)[0]; r = n.attr("far"); ph = n.attr("phase"); own = n.add(.35, n.mul(n.sin(n.add(n.mul(t, 5.2), n.mul(ph, 6.283))), .28)); return n.shadd(n.clear(), n.emit(n.attr("col", "Color"), n.mul(n.pow(k, 3.0), n.attr("pow"), n.add(n.add(own, .20), n.mul(S.rings(n, r, t), .40)))))
    m = kit.material("space firefly", fn, shadow=False); g = np.random.default_rng(21); r = np.linalg.norm(tops[:, :2], axis=1); w = (np.exp(-r / 900) + .1) * np.exp(g.normal(0, 1.35, len(r))); n = 700000 if q == "final" else 350000; i = g.choice(len(tops), n, p=w / w.sum()); a = g.uniform(0, 6.28, n); rr = np.sqrt(g.random(n)) * 8.5; p = tops[i] + np.stack([rr * np.cos(a), rr * np.sin(a), g.normal(3.5, 3.2, n) - (rr / 8) ** 2 * 3], 1)
    kind = g.random(n); col = np.where(kind[:, None] < .62, (1.0, .74, .22), np.where(kind[:, None] < .86, (.32, 1.0, .55), (1.0, .36, .66))); lum = .0042 * (1 - g.random(n) * .995) ** -.9; far = np.linalg.norm(p[:, :2], axis=1); o = kit.points("space fireflies", p, .02, m, c, col=np.c_[col, np.ones(n)], lum=np.minimum(lum, .6) * (1 + far / 250), size=np.full(n, .035), phase=g.random(n), far=far, loose=np.ones(n)); o.location = P.EARTH; S.star_nodes(o, "flies", cam); return o


# ------------------------------------------------------------------ the maloca from above (stand-in until the real roof is there)
def maloca(c):
    def thatch(n):
        p = n("ShaderNodeTexCoord", out="Object"); x, y, z = n.xyz(p); a = n.math("ARCTAN2", y, x); f = n.noise(n.join(n.mul(a, 90.0), n.mul(z, 1.3), 0.0), 1.0, 5, .65); row = n.math("FRACT", n.mul(z, 2.6)); col = n.mix(f, (.050, .034, .022), (.20, .150, .095)); col = n.mix(n.mul(n.ramp(row, .0, .3), .6), n.vscale(col, .35), col); return n("ShaderNodeBsdfDiffuse", col, Normal=n.bump(n.add(f, row), .8, .12))
    m = kit.material("space thatch", thatch); a = np.linspace(0, 2 * np.pi, 121)[:-1]; r = np.r_[np.linspace(3.1, 8.3, 30), 8.35, 8.2]; z = np.r_[np.interp(np.linspace(3.1, 8.3, 30), [.75, 8.2], [8.55, 2.35]), 2.0, 2.0]; j = np.random.default_rng(3); A, Q = np.meshgrid(a, r); Z = np.repeat(z[:, None], 120, 1) + j.normal(0, .035, A.shape); v = np.stack([Q * np.sin(A), Q * np.cos(A), Z], -1).reshape(-1, 3); o = kit.mesh("space roof", v, kit.grid(len(r), 120, True), m, c=c); o.location = P.EARTH
    wood = kit.material("space rafter", lambda n: n("ShaderNodeBsdfDiffuse", (.15, .080, .040))); V, F = [], []
    for k in range(28):                                # the rafters, swept open like the folds of an iris
        b = 2 * np.pi * k / 28; u = np.linspace(0, 1, 9); rad = 8.1 - u * 5.4; tw = b + u ** 2 * .55; zz = np.interp(rad, [.75, 8.2], [8.35, 2.15]); q = np.linspace(0, 2 * np.pi, 7)[:-1]; ring = np.stack([rad[:, None] * np.sin(tw)[:, None] + .07 * np.cos(q)[None] * np.cos(tw)[:, None], rad[:, None] * np.cos(tw)[:, None] - .07 * np.cos(q)[None] * np.sin(tw)[:, None], zz[:, None] + .07 * np.sin(q)[None]], -1); V.append(ring.reshape(-1, 3)); F.append(kit.grid(9, 6, True) + k * 54)
    o2 = kit.mesh("space rafters", np.concatenate(V), np.concatenate(F), wood, c=c); o2.location = P.EARTH
    fire = kit.material("space gold", lambda n: n.emit((1.0, .56, .20), n.mul(n.add(1.0, n.mul(n.noise(n("ShaderNodeTexCoord", out="Object"), .7, 3), 1.6)), 2.4)), sample="FRONT_BACK"); b = np.linspace(0, 2 * np.pi, 49)[:-1]; o3 = kit.mesh("space floor glow", np.r_[np.c_[7.2 * np.cos(b), 7.2 * np.sin(b), np.zeros(48)], [[0, 0, 0]]], np.c_[np.arange(48), np.roll(np.arange(48), -1), np.full(48, 48)], fire, c=c); o3.location = P.EARTH; return [o, o2, o3]


MIST = (-1.0, 11.0, float(os.environ.get("MIST", .30)))          # it begins this far over the leaves, is full this far over them, and hides this much


def mist(c, cam):
    """Mist lying in the hollows and along the river: flat soft sheets with torn edges, the treetops stand out of it."""
    def fn(n):
        o = n("ShaderNodeTexCoord", out="Object"); r = n.length(o); t = S.clock(n)[0]; rnd = n.t.nodes.new("ShaderNodeObjectInfo").outputs["Random"]; p = n.vec("ADD", n.vscale(o, 2.1), n.join(n.mul(rnd, 91.0), n.mul(t, .05), n.mul(rnd, 37.0))); f = n.noise(p, 1.0, 4, .52, .7); X, Y, Z = n.xyz(n.vec("SUBTRACT", n("ShaderNodeNewGeometry", out="Position"), tuple(P.EARTH)))
        im = n.t.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images["space canopy"]; im.extension = "EXTEND"; im.interpolation = "Cubic"; n.set(im.inputs[0], n.join(n.div(n.sub(X, MAP[0]), MAP[2]), n.div(n.sub(Y, MAP[1]), MAP[3]), 0.0)); lift = n.sub(n.sub(n.xyz(n.t.nodes.new("ShaderNodeObjectInfo").outputs["Location"])[2], float(P.EARTH[2])), S.instance_attr(n, "z0")); over = n.sub(n.sub(Z, lift), n.xyz(im.outputs[0])[0])          # metres of air between the mist and the leaves (or water) under it, before the swell lifts both
        a = n.mul(n.ramp(n.sub(f, n.mul(n.pow(r, 2.0), .42)), .20, .80), n.ramp(n("ShaderNodeCameraData", out="View Distance"), 20, 150), n.ramp(over, MIST[0], MIST[1]), n.ramp(n.noise(n.join(n.div(X, 95.0), n.div(Y, 150.0), n.mul(t, .03)), 1.0, 3, .5), .40, .68), MIST[2])          # the last but one: it lies in banks with clear water between them, not as one flat sheet
        x, y, z = n.xyz(n("ShaderNodeNewGeometry", out="Incoming")); s = n.pow(n.add(n.mul(n.dot(n.join(n.mul(x, -1.0), n.mul(y, -1.0), 0.0), tuple(S.SUN)), .5), .5), 3.0); ring = S.rings(n, n.length(n.join(X, Y, 0.0)), t)
        col = n.mix(s, (.058, .120, .390), (.300, .165, .470)); return n.shmix(a, n.clear(), n.emit(n.vec("ADD", col, n.vscale((.40, .13, .30), n.add(.05, n.mul(ring, .16)))), 1.0))
    m = kit.material("space mist", fn, shadow=False); src = kit.hidden("space mist sheets"); g = np.random.default_rng(51)
    for i in range(4):                                  # each a little domed and wavy, so that no straight cuts show where trees go through
        u = np.linspace(-1, 1, 15); X, Y = np.meshgrid(u, u, indexing="ij"); Z = .035 * look.noise(np.stack([X.ravel() * 2 + i * 9, Y.ravel() * 2, X.ravel() * 0], 1), 4); kit.mesh(f"space mist {i}", np.c_[X.ravel(), Y.ravel(), Z], kit.grid(15, 15), m, c=src)
    p = g.uniform(-1, 1, (2600, 2)) * np.array([1500, 1250]) + np.array([0, 700]); d = to_river(p); h = land(p, d); low = h + 9 * np.exp(-np.maximum(d, 0) / 60) * -1; ok = np.argsort(low)[:330]; ok = ok[np.linalg.norm(p[ok], axis=1) > 120]; p, h, n = p[ok], h[ok], len(ok); sz = g.uniform(45, 150, n)
    T = np.sort(g.uniform(32.62, 33.62, 34)); w = np.array([(P._old_pos(t) + P.O) for t in T]); side = np.where(g.random(34) < .5, -1, 1) * g.uniform(16, 75, 34); p = np.r_[p, w[:, :2] + np.stack([side, g.uniform(-20, 20, 34)], 1)]; h = np.r_[h, np.clip(w[:, 2] - g.uniform(12, 34, 34), 20, 80) - 13]; n += 34; sz = np.r_[sz, g.uniform(28, 64, 34)]        # shreds that hang over the treetops where we race along the river: they pass close by
    zm = h + g.uniform(9, 17, n) + 3; o = kit.scatter("space mist", src, np.c_[p, zm], np.c_[g.normal(0, .03, (n, 2)), g.uniform(0, 6.28, n)], np.c_[sz, sz * g.uniform(.5, 1, n), sz], g.integers(0, 4, n), c=c, extra=heave_nodes, loose=np.ones(n), z0=zm); o.location = P.EARTH; return o


def real_maloca(c, q):
    """The round house of the film, swept open. From above we see the roof, and gold light in its middle."""
    import parts
    m = parts.get("maloca") if hasattr(parts, "get") else None; before = set(bpy.data.objects); h = m.load("rough", parts=("roof", "frame")); new = [o for o in bpy.data.objects if o not in before]; top = bpy.data.objects.new("space house", None); kit.put(top, c); top.location = P.EARTH
    for o in new:
        if o.parent is None: o.parent = top
    for name, z, e, r, col in (("space hearth", 3.6, 2100, .9, (1.0, .56, .24)), ("space hearth low", .55, 90, .25, (1.0, .55, .22)), ("space hearth up", 17.0, 10000, 2.5, (1.0, .62, .36))):
        L = bpy.data.lights.new(name, "POINT"); L.energy = e; L.shadow_soft_size = r; L.color = col; l = bpy.data.objects.new(name, L); l.parent = top; l.location = (0, 0, z); kit.put(l, c); l.visible_camera = False
    return m, h, spcircle.build(c)


def build(cam, q):
    c = kit.coll("space earth"); ground(c); o, tops, sc = trees(c, q); fireflies(c, cam, tops, q); mist(c, cam)
    try: house = real_maloca(c, q)
    except Exception as e:
        if not os.environ.get("SPACE_STANDIN"): raise
        print("STAND-IN ROOF:", e); maloca(c); house = None
    return c, house
