"""Blender side of the stranger's body: clothes and bare skin as baked by man.py, one shape per 1/30 s, only for the frames of this run.
  b = load(collection)            b[scene] = dict(objects by name, times)
  animate(b, f0, f1) ; head(t), neck(t), chest(t) = 4x4 matrices in the room (origin between the eyes)"""
import math, os
import numpy as np
import bpy, mathutils
import look, acting, folds
from build import G, material

HERE = "/root/work/wideopen"; SPLIT = 45.; SWAP = 64.5; _d = {}
LATER = dict(sit=.20, late=0.)                                               # the morning is performed this much later than it was baked, since our turn to him became slow (18:00)
CALM = ([2.8, 3.05, 4.30, 4.62, 5.25, 6.3], [2.6, 3.35, 3.95, 4.35, 4.85, 5.5])       # film time and bake time of his head in the morning
MOVED = dict(sit=(-.05, .07, 0.), late=(0., 0., 0.))                          # and he sits a hand further forward on his mat, so that he stands more in the picture


def scene(t):
    return "sit" if t < SPLIT else "late"


def data(s):
    if s not in _d:
        _d[s] = np.load(f"{HERE}/out/face/man_{s}.npz")
        _d[s] = {k: _d[s][k] for k in ("T", "T6", "head", "neck", "chest", "names")} | dict(file=_d[s]); q = _d[s]; q["T"], q["T6"] = q["T"] + LATER[s], q["T6"] + LATER[s]
        if s == "sit":                                                         # his head comes round to us more slowly than it was baked, and goes back later: on the chest of film time sits the head of bake time
            C, T = q["chest"], q["T6"]; u = np.clip((np.interp(T, *CALM) - (T[0] - LATER[s])) * 60, 0, len(T) - 1.001); i = u.astype(int); f = (u - i)[:, None, None]; mix = lambda A: A[i] * (1 - f) + A[i + 1] * f; back = np.linalg.inv(mix(C))
            for k in ("head", "neck"):
                q[k] = C @ back @ mix(q[k])
        for k in ("head", "neck", "chest"):
            q[k] = q[k].copy(); q[k][:, :3, 3] += MOVED[s]
    return _d[s]


def frame(t, part="head"):
    d = data(scene(t)); T = d["T6"]; x = min(max((t - T[0]) * 60, 0), len(T) - 1); i = min(int(x), len(T) - 2); f = x - i; A, B = d[part][i], d[part][i + 1]; M = A * (1 - f) + B * f; u, _, v = np.linalg.svd(M[:3, :3]); M[:3, :3] = u @ v; n, z = (0, 0) if part == "chest" else (acting.nod(t), 0) if t < SPLIT else acting.moves(t); w = 1. if part == "head" else .4; return M @ _nod(n * w, z * w) if n or z else M


def _nod(deg, right=0.):
    """a turn about a point in the neck, in the space of the head: down, and to his right"""
    a = -math.radians(deg); c, s = math.cos(a), math.sin(a); R = np.eye(4); R[1:3, 1:3] = [[c, -s], [s, c]]; a = -math.radians(right); c, s = math.cos(a), math.sin(a); Z = np.eye(4); Z[:2, :2] = [[c, -s], [s, c]]; R = Z @ R; p = np.array([0, -.075, -.085]); R[:3, 3] = p - R[:3, :3] @ p; return R


HEART = np.array([-.012, -.040, -.336])                                      # the heart in the chest (origin between the eyes); the front of his shirt is 80 mm before it (ray cast, 58.6 to 62.9 s)


def heartplace(t, out=.083):
    """the heart in the room at film time t, metres. out = metres in front of its middle; .083 is 3 mm before the shirt"""
    M = frame(t, "chest"); return M[:3, :3] @ (HEART + [0, out, 0]) + M[:3, 3]


# ---------------------------------------------------------------- what he wears
def _woven(g, b, p, scale, depth, c, rough, sheen, sub):
    """threads both ways, worn and uneven"""
    s = g.node("ShaderNodeSeparateXYZ"); g.l.new(p, s.inputs[0]); wob = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(p, 90, 2), .5), .004); x, y = g.math("ADD", s.outputs[0], wob), g.math("ADD", g.math("ADD", s.outputs[2], g.math("MULTIPLY", s.outputs[1], .6)), wob)
    w = g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", x, scale)), g.math("SINE", g.math("MULTIPLY", y, scale))); h = g.math("ADD", g.math("MULTIPLY", w, .5), g.math("MULTIPLY", g.noise(p, scale * .12, 3), 1.3)); bm = g.node("ShaderNodeBump"); bm.inputs["Distance"].default_value = depth; bm.inputs["Strength"].default_value = .9; g.l.new(h, bm.inputs["Height"]); g.l.new(bm.outputs[0], b.inputs["Normal"])
    g.l.new(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = .25; b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = .45; b.inputs["Subsurface Weight"].default_value = sub; b.inputs["Subsurface Radius"].default_value = (1, .8, .7); b.inputs["Subsurface Scale"].default_value = .004


def shirt():
    """linen: threads of uneven thickness both ways, paler where it is worn, a hem with its stitches, a seam at the sleeves"""
    m, g, b = material("face_man_shirt"); p = g.attr("rest").outputs["Vector"]; big = g.noise(p, 7, 4); fine = g.noise(p, 260, 3); c = g.mix(g.ramp(big, .30, .72), (.118, .200, .312, 1), (.190, .288, .395, 1)); c = g.mix(g.math("MULTIPLY", fine, .30), c, (.33, .41, .48, 1)); s = g.node("ShaderNodeSeparateXYZ"); g.l.new(p, s.inputs[0]); c = g.mix(g.ramp(s.outputs[2], 1.36, 1.50, 0, .35), c, (.30, .375, .44, 1))
    x = g.math("ADD", s.outputs[0], s.outputs[1]); run = lambda a, b_: (lambda n: (g.l.new(a, n.inputs[0]), g.l.new(b_, n.inputs[1]), n.outputs[0])[2])(g.node("ShaderNodeCombineXYZ")); warp = g.noise(run(g.math("MULTIPLY", x, 620), g.math("MULTIPLY", s.outputs[2], 16)), 1, 3); weft = g.noise(run(g.math("MULTIPLY", x, 14), g.math("MULTIPLY", s.outputs[2], 620)), 1, 3); th = g.math("ADD", g.math("MULTIPLY", warp, .5), g.math("MULTIPLY", weft, .5))
    c = g.mix(g.ramp(th, .50, .66, 0, .42), c, (.38, .47, .55, 1)); c = g.mix(g.ramp(th, .48, .36, 0, .45), c, (.055, .100, .175, 1)); e, q = g.attr("edge").outputs["Fac"], g.attr("seam").outputs["Fac"]; line = lambda v, at, w: g.math("SUBTRACT", 1, g.ramp(g.math("ABSOLUTE", g.math("SUBTRACT", v, at)), 0, w)); st = g.math("MAXIMUM", line(e, .0175, .0013), line(q, .0045, .0016)); c = g.mix(g.math("MULTIPLY", st, .55), c, (.060, .105, .180, 1)); _woven(g, b, p, 5200, .00022, c, .88, .16, .05)
    h = g.math("ADD", g.math("MULTIPLY", th, .28), g.math("SUBTRACT", g.ramp(e, .0200, .0180, 0, .8), g.math("MULTIPLY", st, .9))); bm = g.node("ShaderNodeBump"); bm.inputs["Distance"].default_value = .0011; bm.inputs["Strength"].default_value = .8; g.l.new(h, bm.inputs["Height"]); last = b.inputs["Normal"].links[0].from_node; g.l.new(bm.outputs[0], last.inputs["Normal"]); return m


def trousers():
    m, g, b = material("face_man_trousers"); p = g.attr("rest").outputs["Vector"]; big = g.noise(p, 6, 4); c = g.mix(g.ramp(big, .3, .7), (.150, .115, .080, 1), (.215, .170, .120, 1)); c = g.mix(g.math("MULTIPLY", g.noise(p, 200, 3), .4), c, (.28, .235, .18, 1)); _woven(g, b, p, 3400, .0003, c, .9, .12, .1); return m


def blanket():
    """hand-woven wool: undyed cream and grey-brown with bands of madder, indigo and a thin yellow line, never quite the same twice"""
    m, g, b = material("face_man_blanket"); p = g.attr("rest").outputs["Vector"]; s = g.node("ShaderNodeSeparateXYZ"); g.l.new(p, s.inputs[0]); wob = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(p, 30, 3), .5), .006); x = g.math("ADD", s.outputs[0], wob); u = g.math("FRACT", g.math("DIVIDE", g.math("ADD", x, 5.0), .27)); n = g.node("ShaderNodeValToRGB"); g.l.new(u, n.inputs[0]); r = n.color_ramp; r.interpolation = "CONSTANT"; e = r.elements
    cream, brown, madder, indigo, gold = (.56, .47, .34), (.120, .080, .055), (.300, .062, .040), (.050, .080, .135), (.50, .30, .080); C = [(0, cream), (.22, brown), (.255, cream), (.30, madder), (.44, gold), (.462, madder), (.50, cream), (.545, brown), (.58, cream), (.70, indigo), (.80, cream), (.825, indigo), (.86, cream)]
    e[0].position, e[0].color = 0, (*C[0][1], 1); e[1].position, e[1].color = C[1][0], (*C[1][1], 1)
    for q, c in C[2:]:
        e.new(q).color = (*c, 1)
    c = g.mix(g.math("MULTIPLY", g.noise(p, 150, 3), .55), n.outputs[0], (.20, .15, .11, 1)); c = g.mix(g.ramp(g.noise(p, 11, 3), .45, .8, 0, .35), c, (.30, .23, .16, 1)); _woven(g, b, p, 2600, .0007, c, .92, .55, .2); return m


def skin():
    """arms, hands, feet, the top of the chest: sun-worn, freckled, veined"""
    m, g, b = material("face_man_skin"); p = g.attr("rest").outputs["Vector"]; big, mid = g.noise(p, 22, 4), g.noise(p, 130, 3); c = g.mix(g.ramp(big, .3, .7), (.40, .215, .135, 1), (.49, .285, .190, 1)); c = g.mix(g.ramp(mid, .42, .75, 0, .5), c, (.45, .195, .130, 1)); v = g.node("ShaderNodeTexVoronoi"); g.l.new(p, v.inputs["Vector"]); v.inputs["Scale"].default_value = 330; big2 = g.ramp(g.noise(p, 40, 2), .40, .62); c = g.mix(g.math("MULTIPLY", g.ramp(g.math("ADD", v.outputs["Distance"], g.math("MULTIPLY", g.math("SUBTRACT", mid, .5), .5)), .30, .10), g.math("MULTIPLY", big2, .50)), c, (.255, .118, .062, 1)); pa, cr = g.attr("palm").outputs["Fac"], g.attr("crease").outputs["Fac"]; c = g.mix(g.math("MULTIPLY", pa, .72), c, g.mix(g.ramp(big, .35, .65), (.50, .245, .180, 1), (.575, .335, .255, 1))); c = g.mix(g.math("MULTIPLY", cr, .62), c, (.330, .125, .085, 1)); g.l.new(c, b.inputs["Base Color"])
    vo = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE"); g.l.new(p, vo.inputs["Vector"]); vo.inputs["Scale"].default_value = 900; h = g.math("SUBTRACT", g.math("ADD", g.math("MINIMUM", vo.outputs[0], .25), g.math("MULTIPLY", g.noise(p, 420, 3), .4)), g.math("MULTIPLY", cr, 2.4)); bm = g.node("ShaderNodeBump"); bm.inputs["Distance"].default_value = .00028; bm.inputs["Strength"].default_value = .8; g.l.new(h, bm.inputs["Height"]); g.l.new(bm.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = .50; b.inputs["IOR"].default_value = 1.42; b.subsurface_method = "RANDOM_WALK_SKIN"; b.inputs["Subsurface Weight"].default_value = 1; b.inputs["Subsurface Radius"].default_value = (1, .36, .17); b.inputs["Subsurface Scale"].default_value = .0021; b.inputs["Subsurface Anisotropy"].default_value = .75; return m


LOOK = dict(shirt=shirt, trousers=trousers, blanket=blanket)
THICK = dict(shirt=.0016, trousers=.0020, blanket=.0042)


def load(col):
    r = look.RANGE or (0, 4200); out = {}; made = {}
    for s in [q for q in ("sit", "late") if (q == "sit" and r[0] / 60 < SPLIT) or (q == "late" and r[1] / 60 > SPLIT)]:
        d = data(s); T = d["T"]; f = d["file"]; i0 = max(0, int(np.searchsorted(T, (r[0] - 2) / 60, "right")) - 1); i1 = min(len(T) - 1, int(np.searchsorted(T, (r[1] + 2) / 60))); i1 = max(i1, min(i0 + 1, len(T) - 1)); i0 = min(i0, i1 - 1); idx = np.arange(i0, i1 + 1); o = {}
        for n in [str(x) for x in d["names"] if str(x) != "bust"]:
            X = f[n + "_x"][idx].astype("f4") * 1e-4 + np.array(MOVED[s], "f4"); F = f[n + "_f"]; rest = f[n + "_r"].astype("f4")
            more = {}
            if n[:4] == "hand" and os.path.exists(f"{HERE}/out/face/palm.npz"):
                q = np.load(f"{HERE}/out/face/palm.npz"); q = q[f"{s}_{n}"] if f"{s}_{n}" in q.files else []
                if len(q) == len(rest):                                        # another bake, other points: then without
                    more["palm"], more["crease"] = q.T
            if n == "shirt" or n[:6] == "sleeve":
                if n == "shirt":
                    more["edge"], more["seam"] = folds.rims(rest, F)
                else:
                    v = np.clip((1.47 - rest[:, 2]) / .165, 0, 1); more["edge"], more["seam"] = .165 * (1 - v), .165 * v
                more = dict(zip(more, folds.finer(np.stack([more["edge"], more["seam"], 0 * more["seam"]], 1)[None].astype("f4"), F)[0][0].T))
                if s == "late":                                                # where the light of the heart falls: the place the cloth has at 60 s
                    j = int(np.argmin(np.abs(T - 60.))); M = frame(float(T[j]), "chest"); H = folds.finer(f[n + "_x"][j:j + 1].astype("f4") * 1e-4, F)[0][0]; more["heart"] = (H - M[:3, 3]) @ M[:3, :3] - HEART
            if n in THICK or n[:6] == "sleeve":                                # one round of smoothing here: Blender's own costs 1 GB on this cloth
                X, F2 = folds.finer(X, F); rest, F = folds.finer(rest[None], F)[0][0], F2
            if n == "shirt" and s == "late":
                X = folds.shirt(X, F, rest, T[idx], *folds.poses(f, idx), more["seam"])
            me = bpy.data.meshes.new(f"face_man_{s}_{n}"); me.vertices.add(X.shape[1]); me.vertices.foreach_set("co", X[0].ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype("i4")); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, F.shape[1], dtype="i4")); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(calc_edges=True); a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", rest.ravel())
            for k, v in more.items():
                a = me.attributes.new(k, "FLOAT_VECTOR" if k == "heart" else "FLOAT", "POINT"); a.data.foreach_set("vector" if k == "heart" else "value", np.ascontiguousarray(v, "f4").ravel())
            key = "shirt" if n[:6] == "sleeve" else n if n in LOOK else "skin"; made[key] = made.get(key) or LOOK.get(key, skin)(); me.materials.append(made[key]); ob = bpy.data.objects.new(me.name, me); col.objects.link(ob); o[n] = ob
            for j, x in enumerate(X):
                k = ob.shape_key_add(name=f"m{j}", from_mix=False); k.data.foreach_set("co", x.ravel())
            me.shape_keys.use_relative = False
            if key in THICK:
                q = ob.modifiers.new("thick", "SOLIDIFY"); q.thickness = THICK[key]; q.offset = 0
        out[s] = dict(o=o, T=T[idx])
    if "late" in out and r[0] / 60 < 63.3:
        out["late"]["heart"] = _heart(col, made["shirt"])
    return out


def _heart(col, *mats):
    """the light in the chest that everybody has, made by the code of `people`"""
    import parts
    a = parts.get("people", "asset"); [a.lit(m) for m in mats]; L = bpy.data.lights.new("face_man_heartlamp", "POINT"); L.color = (1., .45, .18); L.energy = 0.; L.shadow_soft_size = .05; o = bpy.data.objects.new("face_man_heartlamp", L); col.objects.link(o); return dict(mats=list(mats), lamp=o)


def upshine(col):
    """the lamps that light the roof from 1.95 m up (river_up, river_ripple) stand between his raised hands: they burn them white. They leave him out"""
    for n in ("river_up", "river_ripple"):
        L = bpy.data.objects.get(n)
        if not L:
            continue
        c = L.light_linking.receiver_collection
        if not c:
            c = L.light_linking.receiver_collection = bpy.data.collections.new("not_lit_by_" + n)
        have = {o.name for o in c.objects}
        for o in col.all_objects:
            if o.type in ("MESH", "CURVES") and o.name not in have:
                c.objects.link(o)
        for o, k in zip(c.objects, c.collection_objects):
            if o.name.startswith("face_"):
                k.light_linking.link_state = "EXCLUDE"


def heartskin(h):
    """the same on neck and chest of the head"""
    q = h["body"].get("late", {}).get("heart")
    if q:
        import parts
        me = h["skin"].data; V = np.empty(len(me.vertices) * 3, "f4"); me.attributes["rest"].data.foreach_get("vector", V); V = V.reshape(-1, 3) / 1000 - HEART; a = me.attributes.new("heart", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", V.astype("f4").ravel()); q["mats"].append(parts.get("people", "asset").lit(me.materials[0]))


def animate(b, f0, f1):
    F = np.arange(f0 - 1, f1 + 2); t = F / 60.
    for s, q in b.items():
        x = np.interp(t, q["T"], np.arange(len(q["T"])) * 10.)
        for ob in q["o"].values():
            look.keys(ob.data.shape_keys, "eval_time", f0 - 1, x)
        if "heart" in q:
            import parts
            c = parts.get("people").cast; v = np.array([c.heart(x) for x in t])
            for m in q["heart"]["mats"]:
                look.keys(m.node_tree, 'nodes["Heart"].outputs[0].default_value', f0 - 1, v * 1.5)
            look.keys(q["heart"]["lamp"].data, "energy", f0 - 1, v * 1.5); look.keys(q["heart"]["lamp"], "location", f0 - 1, [heartplace(x, .165) for x in t])
        if s == "late":                                                        # from SWAP on his left arm is the one from the hands folder, which holds ours. Both arms are out of the picture then
            z = lambda off: np.where(off[:, None], np.array([[0., 0., -60.]]), 0.); S = [o for o in bpy.data.objects if o.name.startswith("hands_S_bones")]
            if S:
                for n in ("armL", "handL"):
                    look.keys(q["o"][n], "location", f0 - 1, z(t >= SWAP + .05))
                for o in S:
                    look.keys(o, "location", f0 - 1, z(t < SWAP - .05))
