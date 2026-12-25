"""Hold Still: a falling sequoia tears its roots out of the ground. The stem models go 4 m on below the ground as smooth lobes (so they stand on every slope); when such a tree tips over, a mass of soil and torn roots sits around them.
    plates.sideways()      once, before the first picture: the giant right behind our tree falls across the picture, not straight away from us
    plates.put(F, year)    after green.place(), for every picture"""
import bpy, numpy as np, green
_mesh = []; _pool = []; _foot = {}
KIND = ("youngseq", "oldseq")


def sideways():
    T = green.trees(); i = int(np.argmin(np.hypot(T["x"] - 12.4, T["y"] - 27.0) + 99. * (np.abs(T["end"] - 1180) > 3))); assert np.hypot(T["x"][i] - 12.4, T["y"][i] - 27.) < .5, "the giant behind our tree is not there"
    r = np.hypot(T["x"], T["y"]); a = np.degrees(np.arctan2(T["x"], T["y"])) % 360; m = (T["end"] > 1919.) & (T["end"] < 2010.) & (T["kind"] != green.KINDS.index("youngfir")) & (r < 135) & ((a > 285) | (a < 50)); T["end"][m] = 9999.; print("left standing behind our tree:", int(m.sum()), flush=True)      # nothing else falls in the picture while the limb of 2006 comes down
    T["falldir"][i] = np.radians(150.); print("giant", i, "falls sideways, room %.1f m" % green._fall_free(T, i, np.radians([150.]))[0], flush=True)


def _noise(P, g, n=26, f=3.):
    W = g.normal(0, 1, (n, 3)) * f * g.uniform(.6, 2.4, (n, 1)); return np.sin(P @ W.T + g.uniform(0, 6.283, n)).sum(1) / np.sqrt(n)


def _material(name, a, b, scale):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; s = N["Principled BSDF"]; s.inputs["Roughness"].default_value = .95; s.inputs["Specular IOR Level"].default_value = .15
    c = N.new("ShaderNodeTexCoord"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 9.; n.inputs["Roughness"].default_value = .68; r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .34, .68; r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (*a, 1), (*b, 1)
    q = N.new("ShaderNodeBump"); q.inputs["Strength"].default_value = .9; q.inputs["Distance"].default_value = .12; L.new(c.outputs["Object"], n.inputs["Vector"]); L.new(n.outputs[0], r.inputs[0]); L.new(r.outputs[0], s.inputs["Base Color"]); L.new(n.outputs[0], q.inputs["Height"]); L.new(q.outputs[0], s.inputs["Normal"]); return m


def _build(k):
    """one root mass: the foot of the stem has radius 1, its lobes end at depth 1"""
    g = np.random.default_rng(700 + k); na, nr = 220, 64; a = np.arange(na) * 2 * np.pi / na; u = np.linspace(0, 1, nr)
    r = np.interp(u, [0, .10, .22, .45, .68, .84, .95, 1.], [.90, 1.06, 1.17, 1.19, 1.12, .80, .30, .0]); z = np.interp(u, [0, .10, .22, .45, .68, .84, .95, 1.], [.03, -.02, -.16, -.52, -.92, -1.10, -1.17, -1.18])
    A, U = np.meshgrid(a, np.arange(nr), indexing="ij"); P = np.stack([np.cos(A) * r[U], np.sin(A) * r[U], z[U]], -1).reshape(-1, 3); rim = np.clip(np.hypot(P[:, 0], P[:, 1]), 0, 1); deep = np.clip(-P[:, 2] / .25, 0, 1)
    d = .060 * _noise(P, g) + .042 * _noise(P, g, f=8.) + .030 * np.abs(_noise(P, g, f=18.)) + .016 * _noise(P, g, f=40.); an = np.arctan2(P[:, 1], P[:, 0]); way = an + .22 * _noise(P, g, f=1.6)
    for b in g.uniform(0, 6.283, 22): w = g.uniform(.03, .09); q = (way - b + np.pi) % (2 * np.pi) - np.pi; d += g.uniform(.05, .12) * np.exp(-(q / w) ** 2) * rim          # thick roots that run outwards through the soil
    out = P * np.array([1, 1, .8]) + np.array([0, 0, .3]); out /= np.maximum(np.linalg.norm(out, axis=1), 1e-3)[:, None]; P = P + out * (d * (.25 + .75 * deep))[:, None]; V = [P]; F = []; M = []
    i = np.arange(na)[:, None] * nr + np.arange(nr - 1)[None]; j = ((np.arange(na) + 1) % na)[:, None] * nr + np.arange(nr - 1)[None]; F.append(np.stack([i, i + 1, j + 1, j], -1).reshape(-1, 4)); M.append(np.zeros(len(F[0]), int)); n = len(P)
    for _ in range(120):          # torn ends
        b = g.uniform(0, 6.283); low = g.uniform(-1.05, -.12); rr = float(np.interp(-low, [.0, .16, .52, .92, 1.10], [1.02, 1.12, 1.14, 1.02, .70])); p = np.array([np.cos(b) * rr * .93, np.sin(b) * rr * .93, low]); v = np.array([np.cos(b), np.sin(b), g.uniform(-.75, .25) - .5 * (low < -.8)]); v /= np.linalg.norm(v); l = g.uniform(.12, .62) * g.uniform(.4, 1.); w = g.uniform(.006, .030) * (1.5 if _ < 14 else 1.); ring = []; m = 9; bend = g.normal(0, .30, 3) + np.array([0, 0, -.18])
        for s in range(m):
            v = v + bend / m + g.normal(0, .07, 3); v /= np.linalg.norm(v); p = p + v * (l + .10) / m; e1 = np.cross(v, [0, 0, 1.]); e1 /= max(np.linalg.norm(e1), 1e-3); e2 = np.cross(v, e1); c = np.arange(7) * 2 * np.pi / 7; ring.append(p + (np.cos(c)[:, None] * e1 + np.sin(c)[:, None] * e2) * w * (1 - .72 * (s / (m - 1)) ** 1.3))
        V.append(np.concatenate(ring)); i = n + np.arange(m - 1)[:, None] * 7 + np.arange(7)[None]; j = n + np.arange(m - 1)[:, None] * 7 + ((np.arange(7) + 1) % 7)[None]; F.append(np.stack([i, j, j + 7, i + 7], -1).reshape(-1, 4)); M.append(np.ones((m - 1) * 7, int)); n += m * 7
    V, F, M = np.concatenate(V), np.concatenate(F), np.concatenate(M); me = bpy.data.meshes.new(f"root_mass_{k}"); me.from_pydata(V.tolist(), [], F.tolist()); me.polygons.foreach_set("material_index", M); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(); return me


def _size(kind, model):
    """radius of the foot and depth of the lobes of a stem model, in its own metres"""
    if (kind, model) not in _foot:
        o = bpy.data.objects.get(f"green_{kind}_{model}_trunk"); v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); q = v[:, 2] < .3; w = float(np.percentile(np.hypot(v[q, 0], v[q, 1]), 99)); _foot[kind, model] = (w, max(float(-v[:, 2].min()), .7 * w))
    return _foot[kind, model]


def put(F, year):
    if not _mesh:
        m = [_material("root_soil", (.016, .0100, .0062), (.105, .064, .038), 1.6), _material("root_wood", (.045, .025, .015), (.155, .088, .052), 2.6)]
        for k in range(4): me = _build(k); [me.materials.append(q) for q in m]; _mesh.append(me)
    q = np.where((F["fall"] > .0004) & np.isin(F["kind"], [green.KINDS.index(k) for k in KIND]) & (F["h"] > 9) & (F["id"] < 10 ** 6))[0]; n = 0; z = green.early_ground(F["x"], F["y"], year) if len(q) else None; done = set()
    for i in q:
        if (int(F["id"][i])) in done: continue          # a tree between two models comes twice
        done.add(int(F["id"][i])); name = green.KINDS[F["kind"][i]]; r, deep = _size(name, int(F["model"][i])); sx = F["scale"][i] * F["wide"][i] * (.9 + .25 * ((F["rnd"][i] * 37.7) % 1))
        if n == len(_pool): o = bpy.data.objects.new(f"root_mass_{n:02d}", _mesh[n % 4]); bpy.context.scene.collection.objects.link(o); o.rotation_mode = "QUATERNION"; _pool.append(o)
        o = _pool[n]; o.data = _mesh[int(F["rnd"][i] * 977) % 4]; o.location = (F["x"][i], F["y"][i], z[i] - F["sink"][i]); o.rotation_quaternion = green._quat(F["spin"][i:i + 1], F["fall"][i:i + 1], F["falldir"][i:i + 1])[0]; o.scale = (r * sx, r * sx, deep * F["scale"][i]); o.hide_render = False; n += 1
    for o in _pool[n:]: o.hide_render = True
    return n
