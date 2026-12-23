"""What sits on the skin, as shapes for any pose. Everything hangs on point numbers of the body: give it the posed points V and their normals N (both in the body file's order) and it follows.
In Blender: from designc import hide_grow; o = hide_grow.dress(body, hide, V, N, name) makes one finished animal. Without Blender: hairs(), whiskers(), limpets() return plain arrays."""
import math, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
KNOTS = 7
def read(body, look=None): z = np.load(ROOT / "giant" / "cache" / f"body_{body}.npz", allow_pickle=True); f = ROOT / "giant" / "cache" / f"hide_{body}{'' if look in (None, body) else '_' + look}.npz"; q = np.load(f, allow_pickle=True); return {k: z[k] for k in z.files}, {k: q[k] for k in q.files}
def normals(V, F): n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); return unit(np.stack([np.bincount(F.ravel(), np.repeat(n[:, c], 4), len(V)) for c in range(3)], 1))
def ways(o, F):
    """For every point one neighbour on the mesh, so that a direction on the skin can be found again in any pose."""
    a = np.zeros(len(o["h"]), np.int64); a[F[:, 0]] = F[:, 1]; a[F[:, 1]] = F[:, 2]; a[F[:, 2]] = F[:, 3]; a[F[:, 3]] = F[:, 0]; return a
def hairs(V, N, rows, locks, stiff=0.0, size=1.0, sway=None):
    """Strands (n, KNOTS, 3): they leave the skin along its normal, give way to their weight and gather in locks. stiff 1: short hair that stands and leans back instead of hanging."""
    i, l = rows[:, 0].astype(int), rows[:, 1].astype(int); L = rows[:, 2:3] * size; r = rows[:, 3:6]; root, n, c = V[i], N[i], locks[l]; rc, nc = V[c], N[c]; g = np.array([0, 0, -1.0]); s = np.linspace(0, 1, KNOTS); out = np.zeros((len(rows), KNOTS, 3)); p = root - n * .010; out[:, 0] = p; lean = np.stack([np.sin(l * 12.9), np.cos(l * 7.7), 0 * l], 1) * .32; own = r; go = lambda q: q
    if rows.shape[1] > 7: A, B = rows[:, 6:8] - rows[:, 6:8].mean(0), root[:, :2] - root[:, :2].mean(0); w = math.atan2(float((A[:, 0] * B[:, 1] - A[:, 1] * B[:, 0]).sum()), float((A * B).sum())); cw, sw = math.cos(w), math.sin(w); go = lambda q: np.stack([q[:, 0] * cw - q[:, 1] * sw, q[:, 0] * sw + q[:, 1] * cw, q[:, 2]], 1); r, lean = go(r), go(lean)      # every hair keeps its own way when the animal turns
    for k in range(1, KNOTS): a = s[k] ** .55; d = unit(nc * (.95 * (1 - a * (1 - .75 * stiff))) + n * .25 * (1 - a) + g * (.35 + .9 * a) * (1 - .72 * stiff) + lean * (1 - .5 * a) * (1 + stiff) + r * (.10 + .12 * stiff)); p = p + d * L / (KNOTS - 1); t = s[k] ** 1.2 * (.72 - .30 * stiff); q = p * (1 - t) + (p - (root - rc)) * t; q = q + go(np.stack([np.sin(s[k] * 9 + own[:, 0] * 3 + l), np.cos(s[k] * 8 + own[:, 1] * 3 + l), 0 * l], 1)) * L * .030 * s[k]; out[:, k] = q + (0 if sway is None else sway * s[k] ** 1.6)
    return out
def whiskers(V, N, rest, RN, w, face, size=1.0, m=9):
    """Stiff bristles (n, m, 3) and their thickness. rest, RN: standing places and normals; the frame on the skin is carried from there by the head's own turn, found from the points round each root."""
    i = w[:, 0].astype(int); FH = np.asarray(face[2], float)
    A, B = rest[i] - rest[i].mean(0), V[i] - V[i].mean(0); U, _, Vt = np.linalg.svd(A.T @ B); Q = (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt).T      # the turn of the whole muzzle
    n = RN[i]; t = unit(FH - n * (n @ FH)[:, None]); b = np.cross(n, t); d = unit(n * w[:, 2:3] + t * w[:, 3:4] + b * w[:, 4:5]) @ Q.T; s = np.linspace(0, 1, m); L = w[:, 1:2] * size; g = np.array([0, 0, -1.0]); P = V[i][:, None] - (n @ Q.T)[:, None] * .004 + d[:, None] * (s[None, :, None] * L[:, None]) + g * ((w[:, 6:7] * L) * s[None] ** 2)[..., None]; return P, w[:, 5:6] * size * (1 - .86 * s[None] ** 1.2)
CUP = ((1.10, -.12), (1.0, .10), (.80, .36), (.52, .56), (.34, .60), (.20, .44)); RING = ((1.10, -.12), (1.0, .10), (.88, .30), (.70, .32), (.60, .10), (.30, .04))      # limpet: a low worn cone with a small pit; what a dead one leaves: a ring
def limpets(V, N, c, size=1.0):
    """Worn, chalky, no two of one outline. Points, quads, (pit, wear, one number each)."""
    i = c[:, 0].astype(int); R = c[:, 1] * size; n = N[i]; a = np.cross(n, [.31, .77, .55]) if c.shape[1] < 7 else V[c[:, 6].astype(int)] - V[i]; a = unit(a - n * (a * n).sum(1)[:, None]); b = np.cross(n, a); m = 12; k = len(c); w = np.linspace(0, 2 * math.pi, m, endpoint=False); r = np.random.default_rng(77); dead = r.random(k) < .22; prof = np.where(dead[:, None, None], np.array(RING)[None], np.array(CUP)[None]); ph = r.uniform(0, 6.283, (k, 4)); am = r.uniform(.03, .13, (k, 4)) * [1, .9, .6, .35]; one = r.random(k)
    out = 1 + sum(am[:, j:j + 1] * np.sin((j + 1 if j else 2) * w[None] + ph[:, j:j + 1]) for j in range(4)); tilt = r.normal(0, .16, (k, 2)); P, U = np.zeros((k, 6, m, 3)), np.zeros((k, 6, m, 3)); at = V[i] + a * (c[:, 4:5] * size) + b * (c[:, 5:6] * size)
    for q in range(6): rr = prof[:, q, 0:1] * R[:, None] * (1 + (out - 1) * (1 if q < 4 else .5)); hh = prof[:, q, 1:2] * c[:, 3:4] * R[:, None]; x, y = np.cos(w)[None] * rr, np.sin(w)[None] * rr; hh = hh + (x * tilt[:, :1] + y * tilt[:, 1:]) * (q > 0); P[:, q] = at[:, None] + a[:, None] * x[..., None] + b[:, None] * y[..., None] + n[:, None] * hh[..., None]; U[:, q] = np.stack([np.broadcast_to(np.where(dead, q >= 4, q == 5)[:, None], (k, m)) * 1.0, np.full((k, m), (0, .15, .55, 1.0, .9, .3)[q]), np.broadcast_to(one[:, None], (k, m))], -1)
    k_ = np.arange(k)[:, None, None] * 6 * m; y, x = np.meshgrid(np.arange(5), np.arange(m), indexing="ij"); x2 = (x + 1) % m; F = np.stack([k_ + y * m + x, k_ + y * m + x2, k_ + (y + 1) * m + x2, k_ + (y + 1) * m + x], -1).reshape(-1, 4); return P.reshape(-1, 3), F.astype(np.int32), U.reshape(-1, 3)
def leaves(V, N, c, size=1.0, sun=None):
    """Small young leaves on the back: a thin stalk, a cupped spade-shaped blade that looks where its row says and turns with the skin (sun: only for old files without that column), dead ones dry and hanging. Points, quads, leaf = (0 stalk .. 1 blade, across the blade 0 midrib .. 1 edge, dead + a fraction of its own)."""
    i = c[:, 0].astype(int); k = len(c); hgt, turn, lean, op, dead = (c[:, j] for j in range(1, 6)); hgt = hgt * size; r = np.random.default_rng(5); up0 = np.array([0, 0, 1.0]); s0 = np.array([1.0, .3, .5]) if sun is None else np.asarray(sun, float); s0 = unit(s0 * [1, 1, 0]); base = np.arctan2(s0[1], s0[0]) + (turn - turn.mean()) % .9 + r.normal(0, .35, k)
    if c.shape[1] > 7: q = V[c[:, 6].astype(int)] - V[i]; base = turn + np.arctan2(q[:, 1], q[:, 0]) - c[:, 7]
    f = np.stack([np.cos(base), np.sin(base), 0 * base], 1); a = np.cross(up0, f); tip = unit(up0 + N[i] * .35 + (f * r.normal(0, .5, (k, 1)) + a * r.normal(0, .5, (k, 1))) * lean[:, None] + f * dead[:, None] * r.uniform(.5, 1.6, (k, 1))); nb, nw = 9, 5; P, U, F = [], [], []
    t = np.linspace(0, 1, nb); w = np.sin(np.pi * np.clip(t * .93 + .07, 0, 1) ** .72) ** .85 * .36; v = np.linspace(-1, 1, nw); stalk = .34; bend = (.10 + .55 * dead)[:, None]; L = hgt[:, None]; q = stalk + (1 - stalk) * t; C = V[i][:, None] - N[i][:, None] * .006 + tip[:, None] * (q * L)[..., None] - f[:, None] * (bend * L * q ** 2 * -1)[..., None] - up0 * (dead[:, None] * L * .5 * q ** 2.5)[..., None]; roll = (1 - op)[:, None, None] * 2.3 + .25; ang = v[None, None] * roll; wd = (w * (1 - .45 * dead[:, None]) * L)[..., None]; rad = wd / roll; B = C[:, :, None] + a[:, None, None] * (rad * np.sin(ang))[..., None] + f[:, None, None] * (rad * (1 - np.cos(ang)))[..., None]; P.append(B.reshape(-1, 3)); own = r.random(k); U.append(np.stack([np.ones((k, nb, nw)), np.broadcast_to(np.abs(v), (k, nb, nw)), np.broadcast_to((dead + own * .5)[:, None, None], (k, nb, nw))], -1).reshape(-1, 3)); x, y = np.meshgrid(np.arange(nb - 1), np.arange(nw - 1), indexing="ij"); j = (x * nw + y).ravel(); F.append((np.stack([j, j + 1, j + nw + 1, j + nw], 1)[None] + np.arange(k)[:, None, None] * nb * nw).reshape(-1, 4)); n0 = k * nb * nw
    q = np.linspace(0, stalk + .1, 4); C = V[i][:, None] - N[i][:, None] * .010 + tip[:, None] * (q * L)[..., None]; h = np.arange(4) * math.pi / 2; T = C[:, :, None] + (a[:, None, None] * np.cos(h)[None, None, :, None] + f[:, None, None] * np.sin(h)[None, None, :, None]) * (L * .020 + .0008)[..., None, None]; P.append(T.reshape(-1, 3)); U.append(np.stack([np.zeros((k, 4, 4)), np.zeros((k, 4, 4)), np.broadcast_to((dead + own * .5)[:, None, None], (k, 4, 4))], -1).reshape(-1, 3)); x, y = np.meshgrid(np.arange(3), np.arange(4), indexing="ij"); y2 = (y + 1) % 4; F.append((np.stack([x * 4 + y, x * 4 + y2, (x + 1) * 4 + y2, (x + 1) * 4 + y], -1).reshape(-1, 4)[None] + np.arange(k)[:, None, None] * 16).reshape(-1, 4) + n0); return np.concatenate(P), np.concatenate(F).astype(np.int32), np.concatenate(U)
def fan(z, s, V=None):
    """The point values of an ear fan (s = "L" or "R"): ray = rib number, 0..1 to the edge, front sheet 1; plane = place in the fan's own plane from its root (outwards, up) in metres, and the side."""
    V = (z[f"ear{s}_V"] if V is None else V).astype(float); n = len(V); rib, q = z[f"ear{s}_rib"].astype(float).ravel(), z[f"ear{s}_place"].astype(float).ravel(); g = np.asarray(z[f"ear{s}_grid"]).ravel(); k = int(g[0] * g[1]); front = np.zeros(n); front[:k] = 1; root = V[q < q.min() + .02].mean(0); C = V - V.mean(0); _, _, Vt = np.linalg.svd(C[::7], full_matrices=False); nn = Vt[2]; sx = -1 if s == "L" else 1; u = np.array([0, 0, 1.0]); u = unit(u - nn * nn[2]); o = np.cross(u, nn); o = o if o[0] * sx > 0 else -o; d = V - root; return np.stack([rib, q, front], 1).astype(np.float32), np.stack([d @ o, d @ u, np.full(n, float(sx))], 1).astype(np.float32)
# ------------------------------------------------------------ in Blender
def mesh(V, F, name, **at):
    import bpy
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", np.ascontiguousarray(V, np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", np.ascontiguousarray(F, np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(calc_edges=True)
    for k, v in at.items(): q = me.attributes.new(k, "FLOAT_VECTOR" if v.shape[1] == 3 else "FLOAT_COLOR", "POINT"); q.data.foreach_set("vector" if v.shape[1] == 3 else "color", np.ascontiguousarray(v, np.float32).ravel())
    return me
def strands(P, name, width):
    """Hair curves. width: one number (thin at the tip) or one per knot."""
    import bpy
    h = bpy.data.hair_curves.new(name); h.add_curves([P.shape[1]] * len(P)); h.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(P, np.float32).ravel()); r = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); s = np.linspace(0, 1, P.shape[1]); w = np.tile(width * (1 - .72 * s ** 1.5), len(P)) if np.isscalar(width) else np.asarray(width).ravel(); r.data.foreach_set("value", w.astype(np.float32)); return h
def lids(z, face, degrees):
    """Standing pose with the upper lids lowered by so many degrees (the lid bones turn round the line between the corners of the eye). For studio pictures; in the film the movement does it."""
    V = z["V"].astype(float); names = [str(b) for b in z["bones"]]; X, FH, UH = (np.asarray(q, float) for q in face[1:4]); a = math.radians(degrees)
    for i, s in enumerate("LR"):
        w = (z["w"] * (z["W"] == names.index("lid" + s))).sum(1)[:, None]; c, d = z["eyes"][i, :3].astype(float), unit(z["eyes"][i, 4:7].astype(float)); t = FH * .96 + UH * .26; t = unit(t - d * (d @ t)); u = np.cross(t, d); u = u if u @ UH > 0 else -u; p = V - c; x, y, h = p @ t, p @ d, p @ u; V = V + w * ((c + t * x[:, None] + d * (y * math.cos(a) + h * math.sin(a))[:, None] + u * (h * math.cos(a) - y * math.sin(a))[:, None]) - V)
    return V
SKIN = ("rest", "wrap", "m1", "m2", "m3", "m4", "m5", "fold", "deep")
def places(z, q, V, N, size=1.0, rigid=None, grown=True, sun=None):
    """Where every point of one animal is in a pose, plain numpy: name of the part -> points (meshes) or strands (hair, n x knots x 3). The order of the points never changes."""
    move = rigid or (lambda p, b: p); P = V + N * q["h"][:, None] * size; o = {"skin": P}
    for s in "LR": o["ear " + s] = move((z[f"ear{s}_V"] + q.get(f"ear{s}_d", 0)).astype(float), "ear" + s)
    E = q["eye_V"].astype(float).copy()
    for j, s in enumerate("LR"): k = q["eye_side"] == j; E[k] = move(E[k], "eye" + s)
    o["eyes"] = E
    if grown:
        rest = z["V"].astype(float); N2 = normals(P, z["F"])
        if len(q["fringe"]): o["fringe"] = hairs(P, N2, q["fringe"], q["locks"], 0, size)
        if len(q["mane"]): o["mane"] = hairs(P, N2, q["mane"], q["manelocks"], 1, size)
        if len(q["whiskers"]): o["whiskers"] = whiskers(P, N2, rest, normals(rest, z["F"]) if "N" not in z else z["N"].astype(float), q["whiskers"], q["face"], size)[0]
        if len(q["crusts"]): o["limpets"] = limpets(P, N2, q["crusts"], size)[0]
        if len(q["seedlings"]): o["leaves"] = leaves(P, N2, q["seedlings"], size, sun)[0]
    return o
def dress(z, q, V=None, N=None, name="giant", size=1.0, rigid=None, grown=True, sun=None):
    """One animal. z, q: body and hide file. V, N: posed points and normals before the relief (standing pose if left out). rigid(points, bone) -> posed points for ears and eyes (bone: "earL" ...); left out = standing. Returns the skin object, everything else hangs on it. For the next pose: update()."""
    import bpy
    from designc import hide_mats as mats
    rest = z["V"].astype(float); RN = normals(rest, z["F"]); V = rest if V is None else V; N = RN if N is None else N; at = places(z, q, V, N, size, rigid, grown, sun)
    # the floor of the eye sockets is left out, it would stand in front of the dished iris; the faces on the lid's edge end exactly on the ball (material hide_lid, point value ball = distance / radius)
    e_ = z["eyes"].astype(float); ball = np.min([np.linalg.norm(rest - e[:3], axis=1) / e[3] for e in e_], 0); c_ = ball[z["F"]]; keep = c_.max(1) > .97; SF = z["F"][keep]; edge = (c_.min(1) < 1.0)[keep]
    me = mesh(at["skin"], SF, name, **{k: q[k] for k in SKIN}); a_ = me.attributes.new("ball", "FLOAT", "POINT"); a_.data.foreach_set("value", np.minimum(ball, 9).astype(np.float32)); me.materials.append(mats.get("hide")); me.materials.append(mats.get("hide_lid")); me.polygons.foreach_set("material_index", edge.astype(np.int32)); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    def child(d, nm, *ms): [d.materials.append(mats.get(m)) for m in ms]; c = bpy.data.objects.new(f"{name} {nm}", d); bpy.context.collection.objects.link(c); c.parent = o; c["part"] = nm; return c
    for s in "LR": ev = z[f"ear{s}_V"] + q.get(f"ear{s}_d", 0); ray, plane = fan(z, s, ev); child(mesh(at["ear " + s], z[f"ear{s}_F"], f"{name} ear {s}", rest=ev, ray=ray, plane=plane), "ear " + s, "ear")
    e = child(mesh(at["eyes"], q["eye_F"], f"{name} eyes", eye=q["eye_at"]), "eyes", "eye", "cornea"); e.data.polygons.foreach_set("material_index", q["eye_mat"].astype(np.int32)); e.data.update(); N2 = normals(at["skin"], z["F"]) if grown else None
    if "fringe" in at: child(strands(at["fringe"], f"{name} fringe", .0021), "fringe", "fringe")
    if "mane" in at: child(strands(at["mane"], f"{name} mane", .0017), "mane", "mane")
    if "whiskers" in at: child(strands(at["whiskers"], f"{name} whiskers", whiskers(at["skin"], N2, rest, RN, q["whiskers"], q["face"], size)[1]), "whiskers", "whisker")
    if "limpets" in at: _, F, U = limpets(at["skin"], N2, q["crusts"], size); C = limpets(rest, RN, q["crusts"], size)[0]; child(mesh(at["limpets"], F, f"{name} limpets", shell=U, rest=C), "limpets", "crust")          # rest: standing pose, so that the pattern stays on the shell
    if "leaves" in at: _, F, U = leaves(at["skin"], N2, q["seedlings"], size, sun); child(mesh(at["leaves"], F, f"{name} leaves", leaf=U), "leaves", "leaf")
    return o
def update(o, z, q, V, N, size=1.0, rigid=None, sun=None):
    """The next pose of an animal made by dress(): only points are written, no object and no material changes."""
    kids = {c["part"]: c for c in o.children if "part" in c}; at = places(z, q, V, N, size, rigid, any(k in kids for k in ("mane", "fringe", "whiskers", "limpets", "leaves")), sun)
    for k, P in at.items():
        d = (o if k == "skin" else kids[k]).data; P = np.ascontiguousarray(P, np.float32).ravel()
        if hasattr(d, "vertices"): d.vertices.foreach_set("co", P)
        else: d.attributes["position"].data.foreach_set("vector", P); d.update_tag(); continue
        d.update()
