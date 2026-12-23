"""One coat from the shoulder to the wrist. The alien's own hairs end a little below the elbow; here they go on down my forearm, just as dense and nearly as long, and pass into my velvet at the wrist.
Nothing is designed here: every hair is a copy of one of theirs from the last centimetres above the end, at the same side of the arm, so length, shade, dust and fringe always match, whatever alien/coat.py does.
Blender only. Made by api.follow for a copy that has a coat (the image in the water)."""
import bpy
import numpy as np
CM = .01; A = lambda *v: np.array(v, float)
def smooth(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def lines_of(us):
    """The points the copy's body hairs hang on (three per hair), or None."""
    for o in bpy.data.objects:
        if o.name.split(".")[0].endswith("fur_body_lines") and not o.name.startswith("low_") and any(m.type == "ARMATURE" and m.object == us.rig for m in o.modifiers): return o
def _co(me): v = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", v); return v.reshape(-1, 3).astype(float) * 100
def _val(me, k): a = me.attributes[k].data; v = np.empty(len(a), "f4"); a.foreach_get("value", v); return v
class Place:
    """Where a point sits on the resting right arm: cm along it (the elbow at UPPER), angle round it, height z in the hand's frame, and the frame there."""
    def __init__(s, X, S):
        s.f = smooth(-5, 5, (X - S.ELBOW) @ unit(S.D1 + S.Z_H)); s.z = ((X - S.WRIST) @ S.R_H.T)[:, 2]; t = (X - S.SHOULDER) @ S.D1; s.u = t * (1 - s.f) + (S.UPPER + S.FORE + s.z) * s.f; f = s.f[:, None]
        s.a = unit(S.D1 * (1 - f) + S.Z_H * f); foot = (S.SHOULDER + t[:, None] * S.D1) * (1 - f) + (S.WRIST + s.z[:, None] * S.Z_H) * f; r = X - foot; r = r - (r * s.a).sum(1, keepdims=True) * s.a; s.r = np.linalg.norm(r, axis=1); s.out = unit(r); y = unit(S.Y_H - (s.a @ S.Y_H)[:, None] * s.a); s.ang = np.arctan2((r * np.cross(s.a, y)).sum(1), (r * y).sum(1))
def ground(us, n, hand, S, to=-2.0):
    """The skin under the coat goes on without a seam: my forearm takes dust and pale places of the alien's skin just above the cut, laid on as a mirror image down the arm, and has its own again towards the wrist (attribute join: how much theirs, pale, dust)."""
    me = us.parts["body"].data; F = A(1 if n == "R" else -1, 1, 1); a = {q.name: q for q in me.attributes}
    if "mark" not in a or "life" not in a: return False
    def vec(k): v = np.empty(len(me.vertices) * 3, "f4"); a[k].data.foreach_get("vector", v); return v.reshape(-1, 3)
    q = (_co(me) * F - S.WRIST) @ S.R_H.T; k = (np.abs(q[:, 0]) < 12) & (np.abs(q[:, 1]) < 12) & (q[:, 2] > -56.5) & (q[:, 2] < -46.8); q = q[k]; val = np.stack([vec("mark")[k, 0], vec("life")[k, 0]], 1); NA, NZ, z0, z1 = 60, 18, -56.0, -47.0
    ia = ((np.arctan2(q[:, 0], q[:, 1]) + np.pi) / (2 * np.pi) * NA).astype(int) % NA; iz = np.clip(((q[:, 2] - z0) / (z1 - z0) * NZ).astype(int), 0, NZ - 1); cnt = np.bincount(ia * NZ + iz, minlength=NA * NZ).reshape(NA, NZ).astype(float); G = np.stack([np.bincount(ia * NZ + iz, val[:, j], NA * NZ).reshape(NA, NZ) for j in (0, 1)], 2)
    for _ in range(6):                                                                 # empty cells take their neighbours
        m = cnt == 0
        if not m.any(): break
        c2 = sum(np.roll(cnt, r, 0) for r in (-1, 1)); G2 = sum(np.roll(G, r, 0) for r in (-1, 1)); G[m], cnt[m] = G2[m], c2[m]
    G /= np.maximum(cnt, 1)[..., None]; V = (hand.flesh.V.astype(float) * F - S.WRIST) @ S.R_H.T; out = np.zeros((len(V), 3), "f4"); i = np.where(V[:, 2] < to)[0]; p = V[i]; w = 1 - smooth(-17, to, p[:, 2]); L = z1 - z0; t = (z1 - p[:, 2]) % (2 * L); t = np.where(t > L, 2 * L - t, t); fz = np.clip((L - t) / L * NZ - .5, 0, NZ - 1.001); fa = ((np.arctan2(p[:, 0], p[:, 1]) + np.pi) / (2 * np.pi) * NA - .5) % NA; a0, k0 = fa.astype(int) % NA, fz.astype(int); u, v = (fa - fa.astype(int))[:, None], (fz - k0)[:, None]; a1, k1 = (a0 + 1) % NA, np.minimum(k0 + 1, NZ - 1)
    out[i, 0] = w; out[i, 1:] = (G[a0, k0] * (1 - u) + G[a1, k0] * u) * (1 - v) + (G[a0, k1] * (1 - u) + G[a1, k1] * u) * v; at = hand.parts["skin"].data.attributes; x = at.get("join") or at.new("join", "FLOAT_VECTOR", "POINT"); x.data.foreach_set("vector", out.ravel()); return True
class Sleeve:
    def __init__(s, us, n, hand, S, to=None, seed=5):
        """n: R or L. hand: the api.Hand of that side. to: z where the last long hair stands."""
        to = (-6.2 if n == "R" else -3.0) if to is None else to; s.hand, s.left = hand, n == "L"; o = lines_of(us); F = A(1 if n == "R" else -1, 1, 1); rng = np.random.default_rng(seed + (n == "L")); P = _co(o.data).reshape(-1, 3, 3) * F; look, rad = (_val(o.data, k).reshape(-1, 3) for k in ("look", "radius")); near = (P[:, 0, 0] > 38) & (P[:, 0, 2] > 105); P, look, rad = P[near], look[near], rad[near]; q = Place(P[:, 0], S); k = q.r < 12; P, look, rad = P[k], look[k], rad[k]; q = Place(P[:, 0], S)
        bins = 24; b = ((q.ang + np.pi) / (2 * np.pi) * bins).astype(int) % bins; end = np.array([np.quantile(q.u[b == i], .985) if (b == i).sum() > 20 else np.nan for i in range(bins)]); end = np.where(np.isnan(end), np.nanmedian(end), end); end = (np.roll(end, 1) + 2 * end + np.roll(end, -1)) / 4          # where their coat stops, all round the arm
        def stop(ang): x = (ang + np.pi) / (2 * np.pi) * bins - .5; i = np.floor(x).astype(int); t = x - i; return end[i % bins] * (1 - t) + end[(i + 1) % bins] * t
        back = stop(q.ang) - q.u; m = (back > .5) & (back < 39); L2 = look[m]; cell = lambda a, d: ((a + np.pi) / (2 * np.pi) * 60).astype(int) % 60 * 40 + np.clip(d, 0, 39).astype(int); c2 = cell(q.ang[m], back[m]); by = np.argsort(c2, kind="stable"); first = np.searchsorted(c2[by], np.arange(2401))
        def shade(a, u):
            """Which of their hairs lends its colour to one of mine: the arm below the seam is the mirror image of the arm above it, so their light and dark places run on and never repeat as stripes."""
            d = np.maximum(u - stop(a), 0) % 76; d = np.where(d > 38, 76 - d, d); c = cell(a, np.maximum(d, .5)); n = first[c + 1] - first[c]
            for r in (60 - 1, 1, 60 - 2, 2, 60 - 3, 3): m = n == 0; c[m] = cell(a[m] + r * 2 * np.pi / 60, np.maximum(d[m], .5)); n = first[c + 1] - first[c]
            return by[np.minimum(first[c] + (rng.random(len(a)) * np.maximum(n, 1)).astype(int), len(by) - 1)]
        m = (back > .5) & (back < 12); dens = m.sum() / (11.5 * 2 * np.pi * q.r[m].mean()); P, look, rad = P[m], look[m], rad[m]; q = Place(P[:, 0], S); off = P - P[:, :1]; side = np.cross(q.a, q.out); off = np.stack([(off * w[:, None]).sum(2) for w in (q.a, q.out, side)], 2); o_ = np.argsort(q.ang); off, look, rad, ang = off[o_], look[o_], rad[o_], q.ang[o_]          # their hairs near the end, in the frame of the arm, sorted round it
        # the skin they go on growing from: the alien's own round the elbow, mine from there on
        me = us.parts["body"].data; V = _co(me) * F; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, "i4"); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); c = V[T[:, 0]]; T = T[(c[:, 0] > 45) & (c[:, 2] > 120)]; g = Place(V[T].mean(1), S); T = T[(g.r < 12) & (g.z < -47) & (g.u > end.min() - 3)]
        V2 = hand.flesh.V.astype(float) * F; Q = hand._z[2]; T2 = np.concatenate([Q[:, :3], Q[Q[:, 2] != Q[:, 3]][:, [0, 2, 3]]]); z2 = ((V2[T2[:, 0]] - S.WRIST) @ S.R_H.T)[:, 2]; T2 = T2[(z2 >= -47) & (z2 < to)]
        X, N, who, on = [], [], [], []
        for j, (v, t) in enumerate(((V, T), (V2, T2))):
            if not len(t): continue
            p = v[t]; nn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); area = np.linalg.norm(nn, axis=1) / 2; nn = unit(nn); g = Place(p.mean(1), S); nn = nn * np.where((nn * g.out).sum(1) < 0, -1, 1)[:, None]; want = dens * area * smooth(-.8, .4, g.u - stop(g.ang)) * (1 - smooth(to - 7, to, g.z)); m = rng.poisson(want); i = np.repeat(np.arange(len(t)), m); r1, r2 = np.sqrt(rng.random(len(i))), rng.random(len(i)); X.append(p[i, 0] * (1 - r1)[:, None] + p[i, 1] * (r1 * (1 - r2))[:, None] + p[i, 2] * (r1 * r2)[:, None]); N.append(nn[i]); who.append(np.where(j == 0, t[i, 0], -1)); on.append(np.where(j == 0, -1, i))
        # size: the long fringe of the elbow gets shorter down the arm, the other hairs hardly
        X, N, who, on = np.concatenate(X), np.concatenate(N), np.concatenate(who), np.concatenate(on); o_ = np.argsort(on >= 0, kind="stable"); X, N, who, on = X[o_], N[o_], who[o_], on[o_]; g = Place(X, S); pick = np.searchsorted(ang, (g.ang + rng.uniform(-.2, .2, len(X)) + np.pi) % (2 * np.pi) - np.pi) % len(ang); L = np.maximum(np.linalg.norm(off[pick][:, -1], axis=1), .05); far = smooth(-49, -18, g.z); size = (L * (1 - far) + np.minimum(L, .60) * far) / L * (1 - .62 * smooth(-31, -5, g.z)); a = unit(g.a - (g.a * N).sum(1, keepdims=True) * N); side = np.cross(a, N); w = off[pick] * (size * rng.uniform(.88, 1.12, len(X)))[:, None, None]
        P = X[:, None] - N[:, None] * .02 + w[..., :1] * a[:, None] + w[..., 1:2] * N[:, None] + w[..., 2:] * side[:, None]; n_ = len(X); m = on >= 0; s.own = int((~m).sum()); s.P = P[~m] * F
        t = T2[on[m]]; p0 = V2[t[:, 0]]; e1, e2 = V2[t[:, 1]] - p0, V2[t[:, 2]] - p0; nn = unit(np.cross(e1, e2)); Y = P[m] - p0[:, None]; g11, g12, g22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1); det = np.maximum(g11 * g22 - g12 * g12, 1e-14); x1, x2 = np.einsum("nkj,nj->nk", Y, e1), np.einsum("nkj,nj->nk", Y, e2); s.on = type(hand.coat)(t, (x1 * g22[:, None] - x2 * g12[:, None]) / det[:, None], (x2 * g11[:, None] - x1 * g12[:, None]) / det[:, None], np.einsum("nkj,nj->nk", Y, nn)) if m.any() else None          # on my forearm they hang in the triangles of my skin and go with every bend of it
        who, g_ = who[:s.own], Place(X[:s.own], S)
        # on the alien's own skin near the elbow they hang on the weights of that skin
        groups = {i: v.name for i, v in enumerate(us.parts["body"].vertex_groups)}; s.names = [f"{q}_{n}" for q in ("arm1", "arm2", "fore1", "fore2", "fore3")]; at = {q: i for i, q in enumerate(s.names)}; s.W = np.zeros((s.own, 5)); u1, u2 = smooth(-50, -28, g_.z), smooth(-28, -7, g_.z); s.W[:, 2], s.W[:, 3], s.W[:, 4] = 1 - u1, np.minimum(u1, 1 - u2), u2; own = {}
        for v in np.unique(who[who >= 0]):
            w = np.zeros(5)
            for e in me.vertices[int(v)].groups:
                if groups.get(e.group) in at: w[at[groups[e.group]]] = e.weight
            own[v] = w
        if own: key = np.array(sorted(own)); tab = np.stack([own[v] for v in key]); m = who >= 0; s.W[m] = tab[np.searchsorted(key, who[m])]
        s.W /= np.maximum(s.W.sum(1, keepdims=True), 1e-6); s.S = S
        h = bpy.data.hair_curves.new(f"{us.name}.sleeve_{n}"); h.add_curves([3] * n_); ra = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", rad[pick].ravel().astype("f4")); lo = h.attributes.new("look", "FLOAT", "POINT"); lo.data.foreach_set("value", L2[shade(g.ang, g.u)].ravel().astype("f4")); h.materials.append(us.parts["fur_body"].data.materials[0]); s.obj = bpy.data.objects.new(f"{us.name}.sleeve_{n}", h); s.coat(hand, L2[:, 0], shade); s.say = f"sleeve {n}: {n_:,} hairs down to z {to}, {dens:.0f} per square cm where the alien's coat ends (u {end.min():.0f} to {end.max():.0f} cm, elbow {S.UPPER:.0f})"
    def coat(s, hand, look, shade):
        """My own velvet takes their shade at the elbow, each side of the arm the shade of that side (the pale fringe runs on), and has its own again at the wrist."""
        if "coat" not in hand.parts: return
        cu = hand.parts["coat"].data; t = np.empty(len(cu.points) * 3, "f4"); cu.attributes["tone"].data.foreach_get("vector", t); t = t.reshape(-1, 3); k = len(t) // len(hand.coat.tri); F = np.array([1 if hand.side == "R" else -1, 1, 1.]); g = Place(hand.flesh.V[hand.coat.tri[:, 0]].astype(float) * F, s.S); z = g.z; f = smooth(-15, -1, z); q = look[shade(g.ang, g.u)] + .004; pale, dust = np.clip(np.floor(q) / 15 * 1.25 - .25, 0, 1), q % 1
        t[:, 0] = np.repeat(pale * (1 - f), k) + t[:, 0] * np.repeat(f, k); cu.attributes["tone"].data.foreach_set("vector", t.ravel()); d = cu.attributes.get("dust") or cu.attributes.new("dust", "FLOAT", "POINT"); d.data.foreach_set("value", np.repeat(dust * (1 - f), k).astype("f4"))
    def set(s, M):
        """M(bone) = how that bone moved (4x4, centimetres, in the rig's space)."""
        m = np.stack([M(b)[:3] for b in s.names]); H = np.einsum("nb,bij->nij", s.W, m); P = np.einsum("nij,nkj->nki", H[..., :3], s.P) + H[:, None, :, 3]; P = P if s.on is None else np.concatenate([P, s.on.points(s.hand.skin_now, s.left)]); cu = s.obj.data; cu.attributes["position"].data.foreach_set("vector", (P * CM).astype("f4").ravel()); cu.update_tag()
