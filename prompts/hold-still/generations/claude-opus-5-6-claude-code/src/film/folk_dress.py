"""Clothes for folk_human bodies: real cloth simulation in Blender, hats, belts, leggings, hair, faces."""
import bpy, numpy as np, os, math, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import folk_human as H, folk_lib as L
from folk_human import unit, axang, E
from folk_tack import tree, cast, near, smooth, ribbon, tube, ball, Bag


def subdivide(v, F, extra=()):
    """every face into quads; extra = per-vertex arrays carried along"""
    n = len(v); key = {}; ed = []
    def mid(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in key: key[k] = n + len(ed); ed.append(k)
        return key[k]
    G, own = [], []; base_f = [[int(x) for x in f] for f in F]; mids = [[mid(f[i], f[(i + 1) % len(f)]) for i in range(len(f))] for f in base_f]; m = n + len(ed)
    for q, (f, e) in enumerate(zip(base_f, mids)):
        for i in range(len(f)): G.append([f[i], e[i], m + q, e[i - 1]]); own.append((q, i))
    ed = np.array(ed); fc = lambda a: np.stack([a[f].mean(0) for f in base_f]); up = lambda a: np.concatenate([a, (a[ed[:, 0]] + a[ed[:, 1]]) / 2, fc(a)]); return up(np.asarray(v, float)), G, [up(np.asarray(a, float)) for a in extra], own


def loop_uv(vt, FT, own):
    out = []
    for q, i in own:
        f = FT[q]; c = vt[f].mean(0); a = vt[f[i]]; b, p = vt[f[(i + 1) % len(f)]], vt[f[i - 1]]; out += [a, (a + b) / 2, c, (a + p) / 2]
    return np.array(out)


def pc2(path, X):
    X = np.asarray(X, np.float32)
    with open(path, "wb") as f: f.write(b"POINTCACHE2\0" + np.array([1, X.shape[1]], np.int32).tobytes() + np.array([1, 1], np.float32).tobytes() + np.array([len(X)], np.int32).tobytes()); f.write(X.tobytes())


def cached(o, path):
    m = o.modifiers.new("move", "MESH_CACHE"); m.cache_format = "PC2"; m.filepath = os.path.abspath(path); m.frame_start = 1; m.frame_scale = 1; m.interpolation = "LINEAR"; m.play_mode = "SCENE"; m.time_mode = "FRAME"; return m


def drape(tag, garments, h, solids=(), move=26, rest=22, thick=.0045, tmp="tmp"):
    """garments: list of dict(v rest points, F, W weights, pin 0..1, grow, bend, mass, name); all hang on body h at once. h must be in its final pose. solids: [(v, F)] things around (saddle, horse), they rise into place.
    returns list of simulated points"""
    import hashlib
    t0 = time.time(); os.makedirs(tmp + "/keep", exist_ok=True); k_ = hashlib.md5(b"4" + (h.squash[::20].astype(np.float32).tobytes() if getattr(h, "squash", None) is not None else b"") + h.mats().astype(np.float32).tobytes() + h.v0[:13380:50].astype(np.float32).tobytes() + b"".join(g["v"].astype(np.float32).tobytes() + repr([(a, g[a]) for a in sorted(g) if a not in ("v", "F", "W", "pin", "growmap", "slide")]).encode() + g["pin"].astype(np.float32).tobytes() for g in garments) + b"".join(np.asarray(v, np.float32)[::40].tobytes() for v, F in solids) + str((move, rest, thick)).encode()).hexdigest()[:12]; keep = f"{tmp}/keep/{tag}_{k_}.npz"
    if os.environ.get("FOLK_DRAPE") == "last":                         # only the face is new: the cloth stays as it hung before
        import glob; keep = max(glob.glob(f"{tmp}/keep/{tag}_*.npz"), key=os.path.getmtime); assert [len(np.load(keep)[f"a{i}"]) for i in range(len(garments))] == [len(g["v"]) for g in garments]
    if os.path.exists(keep): d = np.load(keep); print("DRAPE", tag, "from", keep); return [d[f"a{i}"] for i in range(len(garments))]
    S = bpy.context.scene; S.frame_start, S.frame_end = 1, move + rest; S.gravity = (0, 0, -9.81); made = []; ease = lambda x: x * x * (3 - 2 * x); T = [ease(min(1, i / move)) for i in range(move + rest)]; b = h.b; A = [h.mats(t) if t < 1 else None for t in T]; full = h.mats(1.0); A = [full if a is None else a for a in A]
    sk = lambda v, W, a: (lambda q: np.einsum("nij,nj->ni", q[..., :3], v) + q[..., 3])(np.einsum("nb,bij->nij", W, a))
    far = b["W"][:13380][:, [i for n, i in h.I.items() if n in ("head", "foot_l", "foot_r", "ball_l", "ball_r") or n[:5] in ("thumb", "index", "middl", "ring_", "pinky")]].sum(1) > .7; bf = [b["F"][i] for i in b["body"] if not far[b["F"][i]].all()]; u = np.unique(np.concatenate([np.array(f) for f in bf])); q = np.full(13380, -1); q[u] = np.arange(len(u)); bf = [[int(q[x]) for x in f] for f in bf]; o = L.mesh("sim_body", h.v0[u], bf); bp = np.stack([sk(h.v0[u], b["W"][u], a) for a in A]); sq = getattr(h, "squash", None)
    if sq is not None: bp = bp + (np.array(T) ** 3)[:, None, None] * sq[u][None]
    pc2(f"{tmp}/{tag}_b.pc2", bp); cached(o, f"{tmp}/{tag}_b.pc2"); m = o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = .003; o.collision.thickness_inner = .02; o.collision.cloth_friction = 12; made.append(o)
    mid = h.P[h.I["pelvis"]]
    for k, (v, F) in enumerate(solids):                              # only what the clothes can reach
        ok = (np.abs(v - mid) < [.62, .62, .95]).all(1); F = [f for f in F if ok[f].all()]
        if not F: continue
        u = np.unique(np.concatenate([np.array(f) for f in F])); q = np.full(len(v), -1); q[u] = np.arange(len(u)); F = [[int(q[x]) for x in f] for f in F]; v = v[u]
        o = L.mesh("sim_solid", v, F); pc2(f"{tmp}/{tag}_s{k}.pc2", np.stack([v - [0, 0, 1.1 * (1 - t) ** 1.5] for t in T])); cached(o, f"{tmp}/{tag}_s{k}.pc2"); o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = .003; o.collision.thickness_inner = .02; o.collision.cloth_friction = 15; made.append(o)
    C = []
    for k, g in enumerate(garments):
        o = L.mesh("sim_cloth", g["v"], g["F"]); pc2(f"{tmp}/{tag}_c{k}.pc2", np.stack([sk(g["v"], g["W"], a) + (g["slide"] * t_ if "slide" in g else 0) for a, t_ in zip(A, T)])); cached(o, f"{tmp}/{tag}_c{k}.pc2"); vg = o.vertex_groups.new(name="pin")
        for i in np.flatnonzero(g["pin"] > .01): vg.add([int(i)], float(min(1, g["pin"][i])), "REPLACE")
        m = o.modifiers.new("cloth", "CLOTH"); s = m.settings; s.quality = g.get("quality", 7); s.mass = g.get("mass", .30); s.air_damping = 1.; s.tension_stiffness = s.compression_stiffness = g.get("stiff", 22); s.shear_stiffness = g.get("shear", 8); s.bending_stiffness = g.get("bend", .6); s.tension_damping = s.compression_damping = 8; s.shear_damping = 8; s.bending_damping = .6; s.vertex_group_mass = "pin"; s.pin_stiffness = 1.; s.shrink_min = -g.get("grow", .03); s.time_scale = 1.
        if "compress" in g: s.compression_stiffness = g["compress"]; s.compression_damping = 4
        if "growmap" in g:
            vg = o.vertex_groups.new(name="grow")
            for i, x in enumerate(g["growmap"]): vg.add([i], float(x), "REPLACE")
            s.vertex_group_shrink = "grow"; s.shrink_min = -g.get("grow", .03); s.shrink_max = -g.get("growmax", .1)
        c = m.collision_settings; c.use_collision = True; c.collision_quality = 4; c.distance_min = thick; c.friction = 6; c.use_self_collision = g.get("selfc", False); c.self_distance_min = .003; m.point_cache.frame_start, m.point_cache.frame_end = 1, move + rest; made.append(o); C.append(o)
        if g.get("solid"): o.modifiers.new("c", "COLLISION"); o.collision.thickness_outer = .002; o.collision.cloth_friction = 10
    for f in range(1, move + rest + 1): S.frame_set(f); print("DRAPE", tag, "picture", f, round(time.time() - t0, 1), "s", flush=True) if os.environ.get("FOLK_TIME") and f % 8 == 0 else 0
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in C: me = o.evaluated_get(dg).data; q = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", q); out.append(q.reshape(-1, 3).astype(float))
    for o in made: d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d)
    np.savez(keep, **{f"a{i}": a.astype(np.float32) for i, a in enumerate(out)}); S.frame_set(1); print("DRAPE", tag, [len(g["v"]) for g in garments], round(time.time() - t0, 1), "s", flush=True); return out


def relax(v, F, it, k=.5, keep=None):
    """evens a surface out without shrinking it (Taubin)"""
    if not it: return v
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))]); i, j = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]; n = len(v); d = np.bincount(i, minlength=n)[:, None]; w = np.ones((n, 1)) if keep is None else (1 - keep)[:, None]
    for q in range(it * 2): v = v + (k if q % 2 == 0 else -k * 1.03) * w * (np.stack([np.bincount(i, v[j, a], n) for a in range(3)], 1) / np.maximum(d, 1) - v)
    return v


def rim(F, n):
    """open edges of a mesh -> boolean per vertex"""
    c = {}
    for f in F:
        for i in range(len(f)): k = tuple(sorted((int(f[i]), int(f[(i + 1) % len(f)])))); c[k] = c.get(k, 0) + 1
    b = np.zeros(n, bool)
    for (a, d), x in c.items():
        if x == 1: b[a] = b[d] = True
    return b


def ride_along(v0, F0, new, pts, w=.0):
    """small loose parts (buttons, flaps): hold on to the nearest triangle of the simulated cloth. v0,F0 cloth at rest, new = simulated points, pts = rest points of the parts"""
    tri = np.array([[f[0], f[i], f[i + 1]] for f in F0 for i in range(1, len(f) - 1)]); T = tree(v0, tri); out = np.zeros_like(pts)
    for i, p in enumerate(pts):
        loc, n, k, d = T.find_nearest(Vector(p)); a, b, c = v0[tri[k]]; q = np.array(loc); m = np.stack([b - a, c - a], 1); uv, *_ = np.linalg.lstsq(m, q - a, rcond=None); n0 = unit(np.cross(b - a, c - a)); g = (p - q) @ n0; A, B_, C_ = new[tri[k]]; n1 = unit(np.cross(B_ - A, C_ - A)); out[i] = A + (B_ - A) * uv[0] + (C_ - A) * uv[1] + n1 * g
    return out


class Wear:
    """one garment of a person: loads the MakeHuman piece, cuts, loosens and refines it. keep(v) -> bool per vertex at rest"""
    def __init__(s, name, h, loose=.012, fine=1, keep=None, even=6, looser=None):
        c = H.Cloth(name, h); v, F, FT = c.v0, c.F, c.FT
        if keep is not None:
            ok = keep(v); idx = [i for i, f in enumerate(F) if all(ok[f])]; F, FT, c.M, c.G = [F[i] for i in idx], [FT[i] for i in idx], [c.M[i] for i in idx], [c.G[i] for i in idx]
        isl = H.islands(len(v), F); used = np.zeros(len(v), bool); used[np.concatenate([np.array(f) for f in F])] = True; ids, n = np.unique(isl[used], return_counts=True); big = ids[n >= max(.22 * n.max(), 60)]; main = np.isin(isl, big); s.c = c
        fm = [i for i, f in enumerate(F) if main[f[0]]]; fs = [i for i, f in enumerate(F) if not main[f[0]]]
        def pack(fi):
            u = np.unique(np.concatenate([np.array(F[i]) for i in fi])); m = np.full(len(v), -1); m[u] = np.arange(len(u)); return u, [[int(m[x]) for x in F[i]] for i in fi]
        u, G = pack(fm); p, W = v[u], c.W[u]; n0 = H.normals(p, G); r = rim(G, len(p)); q = relax(p, G, even, .5, r.astype(float)); lo = loose if looser is None else loose + looser(q); s.v = q + H.normals(q, G) * np.broadcast_to(lo, (len(q),))[:, None]; s.F, s.W = G, W; own = [(i, k) for i in range(len(G)) for k in [0]]; s.uv = None; ft = [FT[i] for i in fm]
        for k in range(fine):
            r = None; s.v, G2, (s.W,), own = subdivide(s.v, s.F, (s.W,)); luv = loop_uv(c.vt, ft, own); s.F = G2; c2 = luv; ft = [list(range(4 * i, 4 * i + 4)) for i in range(len(G2))]; c.vt = c2; s.uv = luv
        s.rim = rim(s.F, len(s.v)); s.W = s.W / np.maximum(s.W.sum(1, keepdims=True), 1e-6); s.small = None
        if fs: u, G = pack(fs); s.small = (v[u] + n0.mean(0) * 0, G, u); s.rest0 = relax(v, F, 0); s.lo = loose
        s.name = name

    def finish(s, new, human):
        """adds buttons and flaps -> v, F, part (0 cloth, 1 small)"""
        if s.small is None: return new, s.F, np.zeros(len(s.F), int)
        p, G, u = s.small; T = tree(s.v, np.array([[f[0], f[i], f[i + 1]] for f in s.F for i in (1, 2)])); q = p.copy(); isl = H.islands(len(p), G)
        for k in np.unique(isl):
            m = isl == k; c = q[m].mean(0); a, n, d = near(T, c); q[m] = q[m] + n * max(0, .003 - (c - a) @ n)
        w = ride_along(s.v, s.F, new, q); o = len(new); return np.concatenate([new, w]), s.F + [[x + o for x in f] for f in G], np.r_[np.zeros(len(s.F), int), np.ones(len(G), int)]


# ---- hats ---------------------------------------------------------------------------------------------------------
def head_box(h):
    """rest pose: middle of the skull at brow height, half width, half depth, brow height, top"""
    b = h.b; hd = np.flatnonzero(b["W"][:13380, h.I["head"]] > .6); v = h.v0[hd]; top = v[:, 2].max(); ez = h.v0[14598:14742, 2].mean(); br = ez + .052 * h.k / .1; m = np.abs(v[:, 2] - br) < .012; q = v[m]; ear = np.abs(q[:, 0]) < .085 * h.k / .1; q = q[ear]; return np.array([0, (q[:, 1].min() + q[:, 1].max()) / 2, br]), np.abs(q[:, 0]).max(), np.ptp(q[:, 1]) / 2, br, top


def campaign_hat(h, seed=0, tilt=0., brim=.076, high=.118, sat=.006, soft=1., peak=0.):
    """hat with four dents and a flat brim, on the head of h (rest pose, hangs on the head bone). Returns Bag"""
    c, rx, ry, br, top = head_box(h); r = np.random.default_rng(seed); rx, ry = rx + .008, ry + .008; n = 96; a = np.arange(n) * 2 * np.pi / n; hs = np.array([0, .06, .14, .24, .35, .46, .57, .67, .76, .84, .90, .95, .985, 1.0]); rr = np.array([1, 1, .992, .978, .958, .930, .895, .850, .790, .705, .600, .455, .245, .0]); wob = [r.normal(0, 1, 6) for _ in range(2)]; rings = []; dent = r.uniform(.94, 1.08, 4)
    dk = np.zeros(n)
    q4 = np.floor(a / (np.pi / 2)).astype(int) % 4; dk = dent[q4] * np.abs(np.sin(2 * a)) ** 1.25                       # four hollows with sharp ridges at front, back and sides
    wv = lambda k, h_: sum(w * np.sin((j + 1) * a + j * 2.1 + k) for j, w in enumerate(wob[k])) * .0016 * h_
    if peak:                                                           # the pointed crown of the army hat of 1911: four deep hollows between sharp ridges, narrower towards the top
        n = 144; a = np.arange(n) * 2 * np.pi / n; high = .130; hs = np.array([0, .06, .13, .20, .28, .36, .44, .52, .60, .68, .75, .82, .88, .93, .965, .987, 1.]); rr = np.array([1, 1, 1., .990, .960, .920, .872, .820, .758, .688, .612, .526, .434, .334, .235, .124, 0.]); ze = np.array([0, .06, .13, .20, .28, .36, .44, .52, .60, .68, .75, .818, .872, .915, .940, .952, .955]); q4 = np.floor(a / (np.pi / 2)).astype(int) % 4; dk = dent[q4] * np.sin(2 * a) ** 2 * (1.25 - .25 * np.sin(2 * a) ** 2)
    outer = []; zt = (top - br - sat + .004) / high
    for i_, (hh, q) in enumerate(zip(hs, rr)):
        if peak:
            kt = min(1., max(0., (q - .20) / .50)); kt = kt * kt * (3 - 2 * kt); w = np.exp(-((hh - .72) / .34) ** 2) * kt; f_ = 1 - .56 * peak * dk * w * (1 - .15 * np.cos(a)); sk = math.sqrt(max(0., 1 - (hh / zt) ** 2)) * .985; f_ = np.maximum(f_ * q, min(sk, q)); outer.append(np.stack([rx * f_ * np.sin(a), -ry * f_ * np.cos(a), high * ze[i_] * (1 - .13 * dk * hh ** 3 * kt - .055 * hh ** 3 * (1 - min(1., q / .42))) + wv(0, 1.)], 1)); continue
        dd = 1 - .46 * dk * np.exp(-((hh - .84) / .30) ** 2) * soft; outer.append(np.stack([rx * q * dd * np.sin(a) * (1 + 0 * a), -ry * q * dd * np.cos(a), high * hh * (1 - .13 * dk * hh ** 3) + wv(0, 1.)], 1))
    b_ = np.linspace(0, 1, 9)[1:]; phi = r.uniform(0, 6.28); br_ = []
    for q in b_[::-1]: R = 1 + 0 * a; z = .0022 * np.cos(2 * a + phi) * q ** 2 + .0025 * q ** 3 * np.sin(a + phi) + wv(1, q * .7) + .0035 * q ** 2 * np.abs(np.sin(a)); br_.append(np.stack([(rx + brim * q) * np.sin(a), -(ry + brim * q) * np.cos(a), z], 1))
    low = [p + [0, 0, -.0032] for p in br_[::-1]]; ins = [np.stack([(rx - .003) * np.sin(a), -(ry - .003) * np.cos(a), np.full(n, z)], 1) for z in (-.003, .045)]
    R_ = [ins[1], ins[0]] + low + [br_[0] + [0, 0, -.0016]] + br_ + outer; V = np.concatenate(R_); F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(R_) - 1) for j in range(n)]; T = E(tilt) ; o = c + np.array([0, .002, sat]); B = Bag(); f = lambda p: p @ T.T + o; B.add(f(V), F, "felt", np.repeat([0, 0] + [.25] * len(low) + [1] + [.6] * len(br_) + [1 - .5 * x for x in hs], n) if not peak else np.concatenate([np.repeat([0, 0] + [.25] * len(low) + [1] + [.6] * len(br_), n)] + [np.clip(.93 - .5 * x + .52 * dk * np.exp(-((x - .74) / .26) ** 2), 0, .99) for x in hs]))
    band = np.stack([(rx + .0015) * np.sin(a), -(ry + .0015) * np.cos(a), .012 + wv(0, 1.)], 1); B.add(*ribbon(f(band), (np.stack([np.sin(a), -np.cos(a), 0 * a], 1)) @ T.T, .022, .0018, True), "band"); cord = np.stack([(rx + .006) * np.sin(a), -(ry + .006) * np.cos(a), .009 + wv(0, 1.)], 1); B.add(*tube(f(cord), .0022, 6, True), "cord")
    for s_ in (-1, 1): e = f(np.array([[s_ * .008, -(ry + .008), .009], [s_ * .014, -(ry + .028), .010], [s_ * .017, -(ry + .046), .009]])); B.add(*tube(smooth(e, 8), [.0022] * 5 + [.004, .0045, .003], 6), "cord")
    return B


def hard_hat(h, seed=0, tilt=0., brim=.015, high=.150, strap=1):
    """full-brim helmet with three ridges, on the head of h (rest pose)"""
    c, rx, ry, br, top = head_box(h); rx, ry = rx + .029, ry + .026; high = max(high, top - br + .034); n = 120; a = np.arange(n) * 2 * np.pi / n; t = np.r_[0, .06, np.linspace(.12, 1, 22)]; rings = []; B = Bag(); T = E(tilt); o = c + np.array([0, .004, .002]); f = lambda p: p @ T.T + o
    for q in t:
        e = q * np.pi / 2; r = np.cos(e) ** .74; z = high * np.sin(e) ** .92; x, y = rx * r * np.sin(a), -ry * r * np.cos(a); up = np.clip((q - .30) / .25, 0, 1); rid = sum(np.exp(-((x - x0) / .0085) ** 2) * k for x0, k in ((0, 1.), (.036, .8), (-.036, .8))) * .0065 * up; k = 1 + rid / np.maximum(np.sqrt((rx * r) ** 2 + z * z), .05); rings.append(np.stack([x * k, y * k, z * k], 1))
    b_ = np.linspace(0, 1, 8)[1:]; bo = [np.stack([(rx + brim * q) * np.sin(a), -(ry + brim * (1.9 - .9 * np.abs(np.sin(a)) + .7 * np.clip(np.cos(a), 0, 1)) * q) * np.cos(a), -.022 * q ** 1.1 - .004 * np.cos(a) * q + .010 * q ** 4 * 0], 1) for q in b_[::-1]]; edge = [bo[0] + [0, 0, -.004]]; low = [p + [0, 0, -.0035] for p in bo[1:][::-1]]; ins = [np.stack([(rx - .003) * np.sin(a), -(ry - .003) * np.cos(a), np.full(n, z)], 1) for z in (-.003, .05)]
    R_ = [ins[1], ins[0]] + low + edge + bo + rings; V = np.concatenate(R_); F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(R_) - 1) for j in range(n)]; B.add(f(V), F, "helmet", 1.)
    if strap: b = np.stack([(rx + .003) * np.sin(a) * .992, -(ry + .003) * np.cos(a) * .992, .022 + 0 * a], 1); B.add(*ribbon(f(b), np.stack([np.sin(a), -np.cos(a), 0 * a], 1) @ T.T, .017, .0025, True), "goggle")
    return B


def cap(h, seed=0, tilt=0., high=.105, bill=.075):
    """baseball cap"""
    c, rx, ry, br, top = head_box(h); rx, ry = rx + .012, ry + .012; high = max(high, top - br + .012); n = 72; a = np.arange(n) * 2 * np.pi / n; B = Bag(); T = E(tilt); o = c + np.array([0, .002, .004]); f = lambda p: p @ T.T + o; R_ = [np.stack([rx * np.cos(q) ** .7 * np.sin(a), -ry * np.cos(q) ** .7 * np.cos(a), np.full(n, high * np.sin(q))], 1) for q in np.linspace(0, np.pi / 2 - .02, 12)]; R_ = [np.stack([(rx - .004) * np.sin(a), -(ry - .004) * np.cos(a), np.full(n, .03)], 1), R_[0] * [.985, .985, 1]] + R_; V = np.concatenate(R_); F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(R_) - 1) for j in range(n)]; B.add(f(V), F, "cap", 1.)
    u = np.linspace(-1.05, 1.05, 21); G = np.stack([np.stack([(rx + .001) * np.sin(u) * (1 - .06 * q), -(ry - .004) * np.cos(u) - bill * q * np.clip(np.cos(u * 1.25), 0, 1) ** .6, .004 - .010 * q - .012 * (u / 1.05) ** 2 * q], 1) for q in np.linspace(0, 1, 6)]); V = np.concatenate([G.reshape(-1, 3), G.reshape(-1, 3) - [0, 0, .003]]); m = 21; F = [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(5) for j in range(m - 1)]; F = F + [[x + 6 * m for x in g[::-1]] for g in F] + [[5 * m + j, 5 * m + j + 1, 5 * m + j + 1 + 6 * m, 5 * m + j + 6 * m] for j in range(m - 1)]; B.add(f(V), F, "cap", .8); return B


def sun_hat(h, seed=0, tilt=0., brim=.075, high=.10):
    """soft round hat"""
    return campaign_hat(h, seed, tilt, brim, high, .004, .25)


def hang_on(B, h, bone):
    """moves a Bag made in the rest pose with a bone of the posed person"""
    i = h.I[bone]; return B.moved(h.G[i], h.J[i], h.P[i])


# ---- face and hair --------------------------------------------------------------------------------------------------
def eyes(h, look=(0, 0)):
    """eyeballs with an 'iris' attribute (angle from the pupil)"""
    out = []
    for a, b in ((14598, 14670), (14670, 14742)):
        q = h.v0[a:b]; c = (q.min(0) + q.max(0)) / 2; r = np.ptp(q[:, 0]) / 2; V, F = ball(np.zeros(3), 1., 28, 20); g = E(look[0], 0, look[1]) @ np.array([0, -1., 0]); an = np.degrees(np.arccos(np.clip(V @ g, -1, 1))); out.append((c + V * r * (1 + .035 * np.exp(-(an / 26) ** 2))[:, None], F, an))
    V = np.concatenate([o[0] for o in out]); F = out[0][1] + [[i + len(out[0][0]) for i in f] for f in out[1][1]]; i = h.I["head"]; return (V - h.J[i]) @ h.G[i].T + h.P[i], F, np.concatenate([o[2] for o in out])


def face_tone(h, u):
    """per point u of the body: (red of nose, cheekbones and ears, 0..1; shadow of the shaved beard, 0..1)"""
    s = h.k / .1; v = h.v0; e = v[14598:14742].mean(0); mo = lips(h); x, y, z = np.abs(v[u, 0]) / s, (v[u, 1] - e[1]) / s, v[u, 2]; g = lambda a, w: np.exp(-(a / w) ** 2); zs = lambda a: (z - a) / s; st = lambda a, b, q: np.clip((q - a) / (b - a), 0, 1)
    red = np.maximum(g(x, .015) * g(zs(mo[2] + .030 * s), .021) * (y < .01), .8 * g(x - .043, .018) * g(zs(e[2] - .030 * s), .015) * (y < .06)); red = np.maximum(red, .6 * (x > .066) * g(zs(e[2] - .015 * s), .035) * (y > .05))
    low = st(.014, .004, zs(mo[2]) - 9. * np.maximum(x - .020, 0) ** 1.15); jaw = low * st(-.085, -.062, zs(mo[2])) * st(.105, .080, y) * st(.080, .070, x); jaw = jaw * (1 - g(x, .021) ** .5 * g(zs(mo[2]), .008)); return red, jaw


def lips(h):
    """middle of the mouth in the rest pose"""
    import json, gzip
    if "lips" not in H._c: d = json.load(gzip.open(H.D + "/uv_layers/lips_solid.json.gz")); H._c["lips"] = np.unique([h.b["F"][int(i)] for i in d if int(i) < len(h.b["F"]) and len(h.b["F"][int(i)]) == 4])
    q = h.v0[H._c["lips"]]; q = q[q[:, 1] < np.quantile(q[:, 1], .4)]; return q.mean(0)


def scalp_mask(h, cut=None, front=None):
    """0..1 per body point: skin under hair (for colouring)"""
    import json, gzip
    b = h.b; m = np.zeros(13380)
    if "scalpF" not in H._c: d = json.load(gzip.open(H.D + "/uv_layers/scalp_solid.json.gz")); H._c["scalpF"] = [int(i) for i in d]
    for i in H._c["scalpF"]: m[b["F"][i]] = 1
    if front is not None: m[h.v0[:13380, 1] < front] = 0            # bare forehead and temples under a hat
    return m


def soft(h, m, it=3):
    """hairline without a hard edge"""
    if "nb" not in H._c: e = np.unique(np.sort(np.array([(f[i], f[(i + 1) % len(f)]) for f in (h.b["F"][j] for j in h.b["body"]) for i in range(len(f))]), 1), axis=0); H._c["nb"] = np.r_[e, e[:, ::-1]]
    e = H._c["nb"]; c = np.maximum(np.bincount(e[:, 0], minlength=len(m)), 1); q = m.astype(float)
    for _ in range(it): q = q * .4 + np.bincount(e[:, 0], q[e[:, 1]], len(m)) / c * .6
    return q * np.clip(q * 1.4 - .1, 0, 1)


def face_strands(h, seed=0, mous=0, brow=1., side=1., stubble=0., hair=.018, cut=None, beard=0., k=6, front=None):
    """short hair in the rest pose of the head -> dict of strands already on the posed head. cut(z) limits the hair (under a hat)"""
    fro = front; r = np.random.default_rng(seed); b = h.b; v = h.v0; T = tree(v[:13380], [b["F"][i] for i in b["body"]]); s = h.k / .1; eL, eR = v[14598:14670], v[14670:14742]; cl, cr = eL.mean(0), eR.mean(0); mo = lips(h); out = {}
    def lay(P, D, Ln, lift, bend=.25):
        n = len(P); X = np.zeros((n, k, 3)); X[:, 0] = P; d = unit(D); st = (Ln / (k - 1))[:, None]
        for j in range(1, k):
            d = unit(d + np.array([0, 0, -1.]) * bend * .3); q = X[:, j - 1] + d * st
            for i in range(n):
                c, m, dd = near(T, q[i]); g = (q[i] - c) @ m
                if g < lift[i]: q[i] += m * (lift[i] - g)
            X[:, j] = q
        return X
    def front(x, z):
        p, n = cast(T, (x, -.4, z), (0, 1, 0)); return (p, n) if p is not None else (np.array([x, -.1, z]), np.array([0, -1., 0]))
    if brow:
        n = int(900 * brow); P, D = [], []; thin = .55 + .45 * min(1, brow)
        for c in (cl, cr):
            sg = np.sign(c[0])
            for _ in range(n // 2): u = r.random(); x = c[0] + sg * (-.017 + .040 * u) * s; z = c[2] + (.0185 - .0050 * (brow < 1) + (.006 - .0025 * (brow < 1)) * math.sin(u * 2.6) + r.normal(0, .0021 * thin ** 2) * (1.25 - .6 * u)) * s; p, m = front(x, z); P.append(p + m * .0004); D.append(np.array([sg * (.4 + .6 * u), 0, .5 - .9 * u]) + m * .35)
        P, D = np.array(P), np.array(D); out["brow"] = lay(P, D, .0085 * s * r.uniform(.6, 1.2, len(P)), np.full(len(P), .0012), 0)
    if mous:
        n = int(1000 * mous); P, D = [], []
        for _ in range(n): u = r.uniform(-1, 1); x = u * (.027 + .006 * mous) * s; z = mo[2] + (.0075 + .0055 * (1 - abs(u) ** 1.5) + r.normal(0, .0024) * (1 - .55 * abs(u))) * s; p, m = front(x, z); P.append(p + m * .0005); D.append(np.array([u * 1.3, 0, -.75 - .3 * abs(u)]) + m * .55)
        P, D = np.array(P), np.array(D); out["mous"] = lay(P, D, (.009 + .006 * mous) * s * r.uniform(.5, 1.15, n), r.uniform(.0008, .0040, n) * (.6 + mous * .5), .6)
    if beard:
        n = int(5200 * beard); P, D = [], []; i = 0
        while len(P) < n and i < n * 6:
            i += 1; x = r.uniform(-.075, .075) * s; z = mo[2] + r.uniform(-.075, .035) * s; p, m = front(x, z)
            if abs(x) < .02 * s and -.004 * s < z - mo[2] < .010 * s: continue
            if z - mo[2] > (-.03 + 11. * x * x / s) * 1.0 + .0 and abs(x) < .055 * s: continue
            P.append(p); D.append(np.array([x * 3, -.1, -.8]) + m * .6)
        P, D = np.array(P), np.array(D); out["beard"] = lay(P, D, beard * .035 * s * r.uniform(.4, 1.2, len(P)), r.uniform(.002, .012, len(P)), .4)
    if hair:
        ok = scalp_mask(h) > .5; F = [b["F"][i] for i in H._c["scalpF"]]; Q = np.array([f for f in F if len(f) == 4]); a = np.linalg.norm(np.cross(v[Q[:, 1]] - v[Q[:, 0]], v[Q[:, 3]] - v[Q[:, 0]]), axis=1); cen = v[Q].mean(1); w = a.copy()
        if cut is not None: w = w * (cen[:, 2] < cut)
        if fro is not None: w = w * (cen[:, 1] > fro) * (cen[:, 2] > cen[:, 2].max() - .165 * s)
        n = int(9000 * side); j = r.choice(len(Q), n, p=w / w.sum()); u, t = r.random((2, n, 1)); P = (v[Q[j, 0]] * (1 - u) + v[Q[j, 1]] * u) * (1 - t) + (v[Q[j, 3]] * (1 - u) + v[Q[j, 2]] * u) * t; top = v[:13380][:, 2].max(); ce = np.array([0, cen[:, 1].mean() + .01, top - .10 * s]); m = unit(P - ce); D = m * .45 + np.array([0, .55, -.65]) + np.stack([np.sign(P[:, 0]) * .2, 0 * P[:, 0], 0 * P[:, 0]], 1) + r.normal(0, .12, (n, 3)); up = np.clip((P[:, 2] - (top - .09 * s)) / (.06 * s), 0, 1)[:, None]; D = D * (1 - up) + up * (np.array([.45, -.35, .15]) + m * .35 + r.normal(0, .15, (n, 3))); Ln = hair * (.55 + 1.3 * up[:, 0]) * r.uniform(.6, 1.2, n); out["hair"] = lay(P, D, Ln, .001 + r.uniform(0, .5, n) * hair * (.35 + .5 * up[:, 0]), .4)
    i = h.I["head"]; return {q: (x - h.J[i]) @ h.G[i].T + h.P[i] for q, x in out.items()}


def body_part(h, keep):
    """faces of the body that stay visible: keep = names of bones; -> v, F, loop uvs, mask attr"""
    b = h.b; W = b["W"][:13380]; m = W[:, [h.I[k] for k in keep]].sum(1) > .5; F, FT = [], []
    for i in b["body"]:
        f = b["F"][i]
        if m[f].any(): F.append(f); FT.append(b["FT"][i])
    u = np.unique(np.concatenate([np.array(f) for f in F])); q = np.full(13380, -1); q[u] = np.arange(len(u)); return u, [[int(q[x]) for x in f] for f in F], np.concatenate([b["VT"][f] for f in FT])


def limb_ring(h, bone, end, t0, t1, n=14, k=40, off=.006, v=None, F=None):
    """rings round a posed limb between two shares of a bone, measured by casting rays on mesh v,F (the body or a sleeve) -> (n, k, 3) points and outward directions"""
    a, b_ = h.P[h.I[bone]], h.P[h.I[end]]; ax = unit(b_ - a); x = unit(np.cross(ax, [0, 1., .1])); y = np.cross(ax, x); th = np.arange(k) * 2 * np.pi / k; T = v if isinstance(v, BVHTree) else tree(v, F); P, N = np.zeros((n, k, 3)), np.zeros((n, k, 3))
    for i, t in enumerate(np.linspace(t0, t1, n)):
        c = a + (b_ - a) * t
        for j, q in enumerate(th):
            d = x * math.cos(q) + y * math.sin(q); p, m = cast(T, c, d, .35); r = np.linalg.norm(p - c) if p is not None else .05; P[i, j] = c + d * (r + off); N[i, j] = d
    return P, N


def sleeve_mesh(P, th=.003):
    """closed shell from rings (n, k, 3), thickness inwards"""
    n, k = P.shape[:2]; c = P.mean(1, keepdims=True); I = P - unit(P - c) * th; V = np.concatenate([P.reshape(-1, 3), I.reshape(-1, 3)]); o = n * k; F = []
    for i in range(n - 1):
        for j in range(k): q = [i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j]; F += [q, [x + o for x in q[::-1]]]
    for i, fl in ((0, 1), (n - 1, 0)):
        for j in range(k): q = [i * k + j, i * k + j + o, i * k + (j + 1) % k + o, i * k + (j + 1) % k]; F.append(q if fl else q[::-1])
    a = P[0]; nrm = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]); flip = nrm @ (P[0, 0] - c[0, 0]) < 0; return V, [f[::-1] for f in F] if flip else F
