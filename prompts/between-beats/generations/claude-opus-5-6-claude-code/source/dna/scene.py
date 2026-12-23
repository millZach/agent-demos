"""The nucleus, the DNA, the atoms (film frames 1272 to 1974). Unit: nanometres. See make.py for the shapes, NOTES.md for what is what."""
import math
import numpy as np
import bpy, mathutils
import look, zoom
UNIT = 1e-9
O = f"{look.HERE}/out/dna"
A0 = math.radians(33)                          # slope of the loose stretch in the picture
GONE = int(__import__("os").environ.get("GONE", 1700))      # from this film frame on the haze has swallowed everything but the stretch itself. Its warm light goes with it: 1664 to 1699 are drawn once more with GONE=1664 and faded in by tools/soften.py, else the shadows step at 1700
WET, VEIL = 1638, 1836                         # from these film frames on the water and the mist inside the atoms, and the veils and the warm point, are in the picture
# A picture must not depend on the run it is drawn in: build() may leave out only what update() hides in every frame of that run, never load something else instead.
HL = 21.5                                      # half its length


# ------------------------------------------------ small tools
def sm(a, b, x):
    return zoom.smooth(a, b, x)


def rotm(ax, a):
    return np.array(mathutils.Matrix.Rotation(a, 3, mathutils.Vector(ax)))


def onto(a, b):
    """Rotation that turns direction a into b."""
    return np.array(mathutils.Vector(a).rotation_difference(mathutils.Vector(b)).to_matrix())


def mesh(name, d, mat, v=None, extra=None):
    v = d["v"] if v is None else v; f = d["f"]; m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); m.loops.add(f.size); m.loops.foreach_set("vertex_index", f.ravel())
    m.polygons.add(len(f)); m.polygons.foreach_set("loop_start", np.arange(0, f.size, 3)); m.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); m.update()
    for k in ("cav", "warm", "kind"):
        m.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", d[k])
    for k, a in (extra or {}).items():
        if a.ndim == 1:
            m.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", a.astype(np.float32))
        else:
            m.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.astype(np.float32).ravel())
    m.materials.append(mat); return m


def put(name, data, coll, parent=None, loc=(0, 0, 0), R=None):
    o = bpy.data.objects.new(name, data); coll.objects.link(o); o.rotation_mode = "QUATERNION"; o.location = loc
    if R is not None:
        o.rotation_quaternion = mathutils.Matrix(np.asarray(R).tolist()).to_quaternion()
    o.parent = parent; return o


def load(n):
    return dict(np.load(f"{O}/{n}.npz"))


class Tree:
    """Short way to write nodes: t("ShaderNodeMath", a, b, operation="ADD") gives the first output."""
    def __init__(s, nt):
        s.nt = nt

    def n(s, kind, *ins, **kw):
        n = s.nt.nodes.new(kind); named = {k: kw.pop(k) for k in list(kw) if k.startswith("i_")}
        for k, v in kw.items():
            setattr(n, k, v)
        en = [i for i in n.inputs if i.enabled]
        for i, v in list(zip(en, ins)) + [(next(x for x in n.inputs if x.enabled and x.name.replace(" ", "_") == k[2:]), v) for k, v in named.items()]:
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                s.nt.links.new(v, i)
            elif isinstance(v, bpy.types.Node):
                s.nt.links.new(next(o for o in v.outputs if o.enabled), i)
            else:
                i.default_value = v
        return n

    def __call__(s, *a, **k):
        return next(o for o in s.n(*a, **k).outputs if o.enabled)

    def m(s, op, *a, **k):
        return s("ShaderNodeMath", *a, operation=op, **k)

    def v(s, op, *a):
        return s("ShaderNodeVectorMath", *a, operation=op)

    def sc(s, a, x):
        n = s.nt.nodes.new("ShaderNodeVectorMath"); n.operation = "SCALE"
        for k, v in (("Vector", a), ("Scale", x)):
            if isinstance(v, bpy.types.NodeSocket):
                s.nt.links.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n.outputs[0]

    def val(s, name, x=0.0):
        n = s.nt.nodes.new("ShaderNodeValue"); n.name = name; n.outputs[0].default_value = x; return n.outputs[0]

    def attr(s, name):
        n = s.nt.nodes.new("ShaderNodeAttribute"); n.attribute_name = name; return n.outputs["Fac"]

    def ramp(s, x, a, b, lo=0.0, hi=1.0):
        return s("ShaderNodeMapRange", x, a, b, lo, hi, interpolation_type="SMOOTHSTEP")

    def mix(s, f, a, b):
        n = s.nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket):
                s.nt.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[2]

    def rgb(s, a, b, x):
        return s.mix(x, (*a, 1), (*b, 1))


# ------------------------------------------------ air and disappearing, shared by every material
def air():
    g = bpy.data.node_groups.new("air", "ShaderNodeTree"); g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader"); g.interface.new_socket("Solid", in_out="INPUT", socket_type="NodeSocketFloat"); g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    t = Tree(g); i = g.nodes.new("NodeGroupInput"); o = g.nodes.new("NodeGroupOutput"); cam = g.nodes.new("ShaderNodeCameraData"); lp = g.nodes.new("ShaderNodeLightPath")
    near, deep, gain = t.val("near", 60), t.val("deep", 130), t.val("gain", 1); geo = g.nodes.new("ShaderNodeNewGeometry")
    f = t.m("SUBTRACT", 1.0, t.m("EXPONENT", t.m("MULTIPLY", t.m("DIVIDE", t.m("MAXIMUM", t.m("SUBTRACT", cam.outputs["View Distance"], near), 0.0), deep), -1.0)))
    sep = t.n("ShaderNodeSeparateXYZ", cam.outputs["View Vector"]); side = t.m("ADD", t.m("MULTIPLY", sep.outputs[0], -.75), t.m("MULTIPLY", sep.outputs[1], .45))
    no = t("ShaderNodeTexNoise", t.v("ADD", t.sc(geo.outputs["Incoming"], 1.0), (3.1, 1.7, .4)), i_Scale=3.2, i_Detail=2.0)
    x = t.m("ADD", side, t.m("MULTIPLY", t.m("SUBTRACT", no, .5), .9)); col = t.mix(t.m("POWER", t.ramp(x, -.75, .95), 2.4), t.mix(t.val("silver", 0), (.020, .022, .027, 1), (.0075, .0065, .0070, 1)), t.mix(t.nt.nodes["silver"].outputs[0], t.mix(t.val("gate", 0), (.88, .755, .605, 1), (.96, .60, .455, 1)), (.062, .082, .106, 1))); em = t("ShaderNodeEmission", col, gain)
    s = t("ShaderNodeMixShader", t.m("MAXIMUM", t.m("MULTIPLY", f, lp.outputs["Is Camera Ray"]), i.outputs["Solid"]), i.outputs["Shader"], em)
    # the hole: from the middle of the picture outwards
    r = t.v("LENGTH", t.v("MULTIPLY", t.v("DIVIDE", cam.outputs["View Vector"], t("ShaderNodeCombineXYZ", sep.outputs[2], sep.outputs[2], sep.outputs[2])), (1, 1, 0))); hole, soft = t.val("hole", -1), t.val("soft", .3)
    a = t.m("MULTIPLY", t("ShaderNodeMapRange", t.m("DIVIDE", t.m("SUBTRACT", r, hole), soft), 0.0, 1.0, 1.0, 0.0, interpolation_type="SMOOTHERSTEP"), lp.outputs["Is Camera Ray"])
    s = t("ShaderNodeMixShader", a, s, t("ShaderNodeBsdfTransparent")); g.links.new(s, o.inputs[0]); return g


def close(t, sh, solid=0.0):
    g = t.nt.nodes.new("ShaderNodeGroup"); g.node_tree = bpy.data.node_groups["air"]; t.nt.links.new(sh, g.inputs[0]); g.inputs[1].default_value = solid; out = next((n for n in t.nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or t.nt.nodes.new("ShaderNodeOutputMaterial"); t.nt.links.new(g.outputs[0], out.inputs[0])
    next(m for m in bpy.data.materials if m.node_tree == t.nt).cycles.emission_sampling = "NONE"          # the haze is no lamp (else every triangle becomes one: 6 GB)


def solid(t, sub, radius):
    """Matt pearl, warm in the crevices. kind 0 protein, 1 backbone, 2 base."""
    kind, warm, cav = t.attr("kind"), t.attr("warm"), t.attr("cav"); prot = t.rgb((.60, .455, .37), (.70, .53, .41), warm); back = t.rgb((.74, .70, .655), (.82, .76, .68), warm); base = t.rgb((.62, .615, .615), (.72, .665, .60), warm)
    col = t.mix(t.ramp(kind, 1.2, 1.8), t.mix(t.ramp(kind, .2, .8), prot, back), base); deep = t("ShaderNodeVectorMath", col, (.27, .185, .165), operation="MULTIPLY"); oi = t.nt.nodes.new("ShaderNodeObjectInfo")
    c = t.sc(t.mix(t.ramp(cav, .04, .68), deep, col), t("ShaderNodeMapRange", oi.outputs["Random"], 0.0, 1.0, .86, 1.06))
    p = t.n("ShaderNodeBsdfPrincipled", i_Base_Color=c, i_Roughness=.30, i_IOR=1.45, i_Subsurface_Weight=sub, i_Subsurface_Radius=(1.0, .62, .45), i_Subsurface_Scale=radius, i_Coat_Weight=.55, i_Coat_Roughness=.12, i_Coat_IOR=1.4, i_Sheen_Weight=.12, i_Sheen_Roughness=.4); p.name = "P"; return p.outputs[0]


def pearl(name, sub=.25, radius=.35):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); t = Tree(m.node_tree); close(t, solid(t, sub, radius)); return m


COOL, HONEY, NIGHT = (.375, .432, .500), (.520, .335, .180), (.006, .007, .010)


def moon(t, n, lit, cav, shift=0.0):
    """Moonstone: silver blue where the window's light is thrown back, honey where it has come through."""
    k = t("ShaderNodeVectorMath", n, tuple(zoom.KEY.tolist()), operation="DOT_PRODUCT"); k = t.m("ADD", k, shift); front = t.m("MULTIPLY", t.ramp(k, -.45, 1.0), t.m("ADD", .10, t.m("MULTIPLY", lit, 1.05))); through = t.m("MULTIPLY", t.ramp(k, .45, -.75), t.m("ADD", .16, t.m("MULTIPLY", t.m("POWER", lit, .5), .62)))
    c = t.v("ADD", t.v("ADD", t.sc(COOL, front), t.sc(HONEY, through)), NIGHT); return t.sc(c, t("ShaderNodeMapRange", cav, .0, .75, .30, 1.0))


def cloud(name, inner=False, sub=.48, radius=.30):
    """An atom: a solid pearl from afar, a ball of fog from near. The way of the light through a ball is proportional to the facing ratio, so the fog needs no volume: only `thick` falls as we come closer."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); t = Tree(nt); geo = nt.nodes.new("ShaderNodeNewGeometry"); P, N = geo.outputs["Position"], geo.outputs["Normal"]; time = t.val("time")
    face = t.m("ABSOLUTE", t("ShaderNodeVectorMath", geo.outputs["Incoming"], N, operation="DOT_PRODUCT"))
    rim = t.m("MULTIPLY", t.m("POWER", t.m("SUBTRACT", 1.0, face), 7.0), t.val("rim", 0))          # the skin itself, a thin film: a fine bright line where we look along it
    # slow standing waves, like breath on a soap film
    no = nt.nodes.new("ShaderNodeTexNoise"); no.noise_dimensions = "4D"; nt.links.new(P, no.inputs["Vector"]); nt.links.new(t.m("MULTIPLY", time, .22), no.inputs["W"]); no.inputs["Scale"].default_value = 4.2; no.inputs["Detail"].default_value = 1.6; no.inputs["Roughness"].default_value = .42
    wave = t.m("SINE", t.m("ADD", t.m("MULTIPLY", no.outputs[0], 22.0), t.m("MULTIPLY", time, .9))); crest = t.m("MULTIPLY", t.m("EXPONENT", t.m("DIVIDE", t.m("SUBTRACT", wave, 1.0), .016)), t.val("crest", 0)); wave = t.m("MULTIPLY", wave, t.val("fine", 0))          # crest: thin sharp lines of light where a wave stands highest
    vv = nt.nodes.new("ShaderNodeCameraData"); sx = t.n("ShaderNodeSeparateXYZ", vv.outputs["View Vector"]); lean = t.m("ADD", t.m("MULTIPLY", sx.outputs[0], -1.5), t.m("MULTIPLY", sx.outputs[1], .7)); fog = moon(t, N, t.attr("lit"), t.attr("cav"), t.m("ADD", t.m("MULTIPLY", wave, .07), t.m("MULTIPLY", lean, t.val("lean", 0)))); fog = t.sc(fog, t.val("gain", 1.0)); em = t("ShaderNodeEmission", fog, t.m("ADD", t.m("ADD", 1.0, t.m("MULTIPLY", wave, .10)), t.m("ADD", t.m("MULTIPLY", crest, .55), t.m("MULTIPLY", rim, .50))))
    sh = em if inner else t("ShaderNodeMixShader", t.val("fog", 0), solid(t, sub, radius), em)
    way = t.m("MULTIPLY", t.m("POWER", face, 1.65), t.m("ADD", 1.0, t.m("MULTIPLY", wave, .30)))
    if inner:         # a slightly denser shell
        x = t.m("DIVIDE", t.m("SUBTRACT", face, .62), .30); way = t.m("MULTIPLY", t.m("MULTIPLY", way, face), t.m("ADD", .7, t.m("MULTIPLY", 1.0, t.m("EXPONENT", t.m("MULTIPLY", t.m("MULTIPLY", x, x), -1.0)))))
    tau = t.m("ADD", t.m("MULTIPLY", way, t.val("thick", 60)), t.m("ADD", t.m("MULTIPLY", crest, .30), t.m("MULTIPLY", rim, 1.1))); a = t.m("EXPONENT", t.m("MULTIPLY", tau, -1.0)); a = t.m("MAXIMUM", t.m("MAXIMUM", a, geo.outputs["Backfacing"]), t.val("off", 0))
    tint = t.mix(t.m("MULTIPLY", t.ramp(tau, 0.0, 2.2), t.m("SUBTRACT", 1.0, geo.outputs["Backfacing"])), (1, 1, 1, 1), (1.0, .90, .77, 1)); close(t, t("ShaderNodeMixShader", a, sh, t("ShaderNodeBsdfTransparent", tint))); return m


def ball(r):
    import bmesh
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=48, v_segments=24, radius=r); m = bpy.data.meshes.new("ball"); b.to_mesh(m); b.free(); return m


def heart(S):
    """The one warm point deep in the chosen atom: the same small light as in the place `atom`, which lies behind. Only adds light."""
    m = bpy.data.materials.new("heart"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); t = Tree(nt); geo = nt.nodes.new("ShaderNodeNewGeometry"); off = t.m("DIVIDE", t.v("LENGTH", t("ShaderNodeVectorMath", geo.outputs["Position"], geo.outputs["Incoming"], operation="CROSS_PRODUCT")), t.val("dist", 1))
    g = lambda x, w: t.m("DIVIDE", x, w); q = g(off, .0011); e = t.m("ADD", t.m("MULTIPLY", 14.0, t.m("EXPONENT", t.m("MULTIPLY", t.m("MULTIPLY", q, q), -1.0))), t.m("ADD", t.m("DIVIDE", .22, t.m("ADD", 1.0, t.m("POWER", g(off, .0042), 2.0))), t.m("MULTIPLY", .07, t.m("EXPONENT", g(off, -.030)))))
    em = t("ShaderNodeEmission", (1, .84, .64, 1), t.m("MULTIPLY", t.m("MULTIPLY", e, t.val("on", 0)), t.m("SUBTRACT", 1.0, geo.outputs["Backfacing"]))); close(t, t("ShaderNodeAddShader", em, t("ShaderNodeBsdfTransparent"))); S["heart"] = m; return m


def veils(coll, n=140, k=16):
    """Folded veils that stand round the way in and pass us on all sides."""
    rng = np.random.default_rng(404); m = bpy.data.materials.new("veil"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); t = Tree(nt); geo = nt.nodes.new("ShaderNodeNewGeometry"); face = t.m("ABSOLUTE", t("ShaderNodeVectorMath", geo.outputs["Incoming"], geo.outputs["Normal"], operation="DOT_PRODUCT"))
    kk = t("ShaderNodeVectorMath", geo.outputs["Normal"], tuple(zoom.KEY.tolist()), operation="DOT_PRODUCT"); l = t.m("ABSOLUTE", kk); c = t.v("ADD", t.v("ADD", t.sc(COOL, t.m("MULTIPLY", t.m("POWER", l, 1.6), 1.15)), t.sc(HONEY, t.m("MULTIPLY", t.ramp(l, .55, .0), .30))), NIGHT)
    tau = t.m("DIVIDE", .15, t.m("ADD", face, .13)); a = t.m("SUBTRACT", 1.0, t.m("MULTIPLY", t.m("SUBTRACT", 1.0, t.m("EXPONENT", t.m("MULTIPLY", tau, -1.0))), t.attr("edge"))); close(t, t("ShaderNodeMixShader", a, t("ShaderNodeEmission", c), t("ShaderNodeBsdfTransparent"))); end = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0]; hazy = end.links[0].from_socket; nt.links.new(t("ShaderNodeMixShader", t.val("on", 0), t("ShaderNodeBsdfTransparent"), hazy), end)
    g = bpy.data.node_groups.new("breath", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g.is_modifier = True; q = Tree(g); i, o = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    no = g.nodes.new("ShaderNodeTexNoise"); no.noise_dimensions = "4D"; g.links.new(q("GeometryNodeInputPosition"), no.inputs["Vector"]); g.links.new(q.val("time"), no.inputs["W"]); no.inputs["Scale"].default_value = 7; no.inputs["Detail"].default_value = 0
    sp = g.nodes.new("GeometryNodeSetPosition"); g.links.new(i.outputs[0], sp.inputs["Geometry"]); g.links.new(q.sc(q.v("SUBTRACT", no.outputs["Color"], (.5, .5, .5)), .10), sp.inputs["Offset"]); g.links.new(sp.outputs[0], o.inputs[0])
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij"); u, v = u.ravel(), v.ravel(); ix = np.arange(n * n).reshape(n, n); f = np.concatenate([np.stack([ix[:-1, :-1], ix[1:, :-1], ix[1:, 1:]], -1).reshape(-1, 3), np.stack([ix[:-1, :-1], ix[1:, 1:], ix[:-1, 1:]], -1).reshape(-1, 3)])
    for j in range(k):
        an = j * 2.39996 + rng.normal(0, .2); z = -.28 + .86 * (j + .5) / k; r = rng.uniform(.10, .26) + .20 * max(z, 0); ph = rng.uniform(0, 6.28, 6); w = rng.uniform(.7, 1.3, 6); wide, long = rng.uniform(.16, .30), rng.uniform(.18, .32)
        d = .030 * np.sin(u * 5.5 * w[0] + 1.6 * np.sin(v * 1.7 + ph[1]) + ph[0]) + .016 * np.sin(u * 11 * w[1] + 2.0 * v * w[2] + ph[2]) + .024 * np.sin(v * 2.6 * w[3] + ph[3]) + .05 * u * u; rad, tan = np.array([np.cos(an), np.sin(an), 0]), np.array([-np.sin(an), np.cos(an), 0]); tilt = rng.normal(0, .35)
        P = rad * (r + d)[:, None] + tan * (u * wide + tilt * v * .1)[:, None] + np.array([0, 0, 1.0]) * (z + v * long)[:, None]; e = np.clip((1 - np.maximum(np.abs(u), np.abs(v))) / .55, 0, 1); e = e * e * (3 - 2 * e); one = np.ones(len(P)); ob = put(f"veil{j}", mesh(f"veil{j}", dict(f=f, cav=one, warm=one, kind=one), m, P, dict(edge=e)), coll); ob.modifiers.new("breath", "NODES").node_group = g
    return m


def light_in(P, R, sets):
    """How much of the window reaches each point of the stretch through its own atoms (0 to 1), softly. Kept on disk."""
    import hashlib, os
    f = f"{O}/lit_{hashlib.md5(P.tobytes() + b''.join(x.tobytes() for x in sets)).hexdigest()[:12]}.npz"
    if not os.path.exists(f):
        h, o = .075, P.min(0) - 1.2; n = np.ceil((P.max(0) + 1.2 - o) / h).astype(int); g = np.zeros(n, np.float32); b = np.arange(-5, 6); B = np.stack(np.meshgrid(b, b, b, indexing="ij"), -1).reshape(-1, 3)
        for p, r in zip(P, R):
            i = np.rint((p - o) / h).astype(int) + B; d = i * h + o - p; np.maximum.at(g, tuple(i.T), np.exp(-(d * d).sum(1) / (2 * (.5 * r) ** 2)))
        rng = np.random.default_rng(3); D = zoom.KEY + rng.normal(0, .26, (6, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True); st = np.array([.09, .18, .29, .42, .58, .80, 1.1]); w = np.diff(np.r_[.02, st]); out = []
        for v in sets:
            l = np.zeros(len(v), np.float32)
            for d in D:
                tau = 0
                for a, c in zip(st, w):
                    i = np.clip(np.rint((v + d * a - o) / h).astype(int), 0, n - 1); tau = tau + g[i[:, 0], i[:, 1], i[:, 2]] * c
                l += np.exp(-tau * 5.5) / len(D)
            out.append(l)
        tmp = f"{O}/.lit{os.getpid()}.npz"; np.savez(tmp, *out); os.replace(tmp, f)
    q = np.load(f); return [q[k] for k in q.files]


# ------------------------------------------------ the line of the loose stretch
def line():
    """Points, tangents and normals along the loose stretch, s from -26 to 26. At s = 0 the normal is +z and the target lies on it."""
    s = np.linspace(-26, 26, 2081); a = A0 + .42 * np.sin(s / 10.5 + .25) - .42 * math.sin(.25) + .10 * np.sin(s / 4.1); b = -.62 * np.tanh(s / 13) + .10 * np.sin(s / 5.3)
    T = np.stack([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)], 1); C = np.cumsum((T + np.roll(T, 1, 0)) / 2 * (s[1] - s[0]), 0); C -= C[1040]; N = np.zeros_like(T); N[1040] = (0, 0, 1); N[1040] -= T[1040] * T[1040, 2]; N[1040] /= np.linalg.norm(N[1040])
    for r in (range(1041, 2081), range(1039, -1, -1)):
        q = 1040
        for i in r:
            n = N[q] - T[i] * (N[q] @ T[i]); N[i] = n / np.linalg.norm(n); q = i
    return s, C, T, N


def on(S, x, tab):
    return np.stack([np.interp(x, S, tab[:, k]) for k in range(3)], 1)


# ------------------------------------------------ strings of spools
class Spool:
    def __init__(s, R, o, d):
        s.R, s.o = R, o; s.e = [R @ d["e0"] + o, R @ d["e1"] + o]; s.t = [R @ d["t0"], R @ d["t1"]]


def herm(a, ta, b, tb, n=60):
    """A smooth line from a (leaving along ta) to b (arriving at the end that points out along tb)."""
    L = np.linalg.norm(b - a); k = L * 1.05; u = np.linspace(0, 1, n)[:, None]; return (2 * u ** 3 - 3 * u ** 2 + 1) * a + (u ** 3 - 2 * u ** 2 + u) * ta * k + (-2 * u ** 3 + 3 * u ** 2) * b - (u ** 3 - u ** 2) * tb * k


def bend_of(c):
    d = np.diff(c, axis=0); l = np.linalg.norm(d, axis=1); d /= l[:, None]; return np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1)) / l[1:]).max(), l.sum()


def grow(rng, first, side, n, d, ok, tries=1500):
    """grow_ with a memory on disk: the search takes seconds, its result never changes."""
    import hashlib, inspect, os, pickle
    k = hashlib.md5(repr((first.R.round(9).tolist(), first.o.round(9).tolist(), side, n, tries, rng.bit_generator.state, inspect.getsource(grow_), inspect.getsource(ok))).encode()).hexdigest()[:16]; f = f"{O}/grown/{k}.pkl"
    if not os.path.exists(f):
        out, lines = grow_(rng, first, side, n, d, ok, tries); os.makedirs(f"{O}/grown", exist_ok=True); tmp = f"{f}.{os.getpid()}"
        with open(tmp, "wb") as h:
            pickle.dump(([(x.R, x.o) for x in out], lines, rng.bit_generator.state), h)
        os.replace(tmp, f); return out, lines
    out, lines, rng.bit_generator.state = pickle.load(open(f, "rb")); return [Spool(R, o, d) for R, o in out], lines


def grow_(rng, first, side, n, d, ok, tries=1500):
    """Adds n spools to the free end `side` (0 or 1) of the spool `first`. ok(centre, line) may refuse a place."""
    out, lines, all_ = [], [], [first]; cur = first
    for k in range(n):
        best = None
        for _ in range(tries):
            q = rng.normal(size=4); q /= np.linalg.norm(q); R = np.array(mathutils.Quaternion(q).to_matrix()); L = rng.uniform(8, 17); e = cur.e[side] + cur.t[side] * L + rng.normal(0, 4.5, 3); s = Spool(R, e - R @ d[f"e{1 - side}"], d)
            if any(np.linalg.norm(s.o - x.o) < 11.3 for x in all_):
                continue
            c = herm(cur.e[side], cur.t[side], s.e[1 - side], s.t[1 - side]); b, l = bend_of(c)
            if l > 26 or any((np.linalg.norm(c[6:-6] - x.o, axis=1) < 7.0).any() for x in all_ + [s]) or not ok(s.o, c):
                continue
            score = b + rng.uniform(0, 3)
            if best is None or score < best[0]:
                best = (score, s, c)
        if best is None:
            break
        out.append(best[1]); lines.append(best[2]); all_.append(best[1]); cur = best[1]
    return out, lines


def bend(name, d, c, mat, thin=0):
    """A straight piece (along z from 0) laid along the line c, cut to its length."""
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; L = l[-1]; v = d["v"]; keep = (v[:, 2] > .0) & (v[:, 2] < L); fk = keep[d["f"]].all(1); f = d["f"][fk]; use = np.unique(f); re = np.full(len(v), -1); re[use] = np.arange(len(use)); v = v[use]; f = re[f]
    x = np.linspace(0, L, 160); P = np.stack([np.interp(x, l, c[:, k]) for k in range(3)], 1); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.zeros_like(T); h = np.cross(T[0], [.3, .5, .81]); N[0] = h / np.linalg.norm(h)
    for i in range(1, len(x)):
        n = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = n / np.linalg.norm(n)
    if thin:         # a thread: slender, and frayed to nothing at both ends
        e = np.clip(np.minimum(v[:, 2], L - v[:, 2]) / 9, 0, 1); v = v.copy(); v[:, :2] *= (thin * (.12 + .88 * e * (2 - e)))[:, None]
    B = np.cross(T, N); w = on(x, v[:, 2], P) + on(x, v[:, 2], N) * v[:, :1] + on(x, v[:, 2], B) * v[:, 1:2]; return mesh(name, dict(f=f, **{k: d[k][use] for k in ("cav", "warm", "kind")}), mat, w)


# ------------------------------------------------ everything
def build(q):
    import time as tm; t_0 = tm.time(); lap = lambda n: print(f"  build {n}: {tm.time() - t_0:.1f} s", flush=True); r0, r1 = look.RANGE or (1272, 1974); sc = bpy.context.scene; rng = np.random.default_rng(11); air(); S = dict(q=q, move=[], loc={}); crowd = r0 < GONE
    prot_m = pearl("protein", .42, .6); hero_m = cloud("hero"); core_m = cloud("core", True); wat_m = cloud("water", True); S["mats"] = (hero_m, wat_m, core_m)
    near = bpy.data.collections.new("near"); sc.collection.children.link(near); far = bpy.data.collections.new("crowd"); sc.collection.children.link(far)
    # ---- backdrop: only the haze
    bm = bpy.data.materials.new("haze"); bm.use_nodes = True; bm.node_tree.nodes.clear(); t = Tree(bm.node_tree); close(t, t("ShaderNodeEmission", (0, 0, 0, 1), 0.0), 1.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=3000); b = bpy.context.object; b.name = "Backdrop"; b.data.materials.append(bm)
    for k in ("diffuse", "glossy", "transmission", "shadow", "volume_scatter"):
        setattr(b, f"visible_{k}", False)
    # ---- the loose stretch
    s, C, T, N = line(); at = dict(np.load(f"{O}/hero_atoms.npz")); rt = at["target"][0]; C = C - np.array([0, 0, 1.0]) * rt; bi = np.cross(T, N)
    names = ("hero_far", "hero_near", "hero_core"); data = {n: load(n) for n in names}; pos = {}; where = lambda p: on(s, p[:, 2], C) + on(s, p[:, 2], N) * p[:, :1] + on(s, p[:, 2], bi) * p[:, 1:2]; lits = light_in(where(at["p"]), at["R"], [where(data[n]["v"]) for n in names])
    for n, lit in zip(names, lits):
        if n == "hero_core" and r1 < WET:
            continue
        d = data[n]; v = d["v"]; z = v[:, 2]; c = on(s, z, C); off = on(s, z, N) * v[:, :1] + on(s, z, bi) * v[:, 1:2]; tt = on(s, z, T); seeds = at["p"][d["ai"]] * 41.3; e = dict(lit=lit, c=c, off=off, tan=tt, turn=np.exp(-(z / 13.5) ** 4), sw=np.sin(np.clip(np.abs(z) / HL, 0, 1) * np.pi) ** 2 * np.sign(z))
        still = d["ai"] == int(at["tg"]); w = np.where(still, 0, d["aw"])
        for k in range(3):
            e[f"p{k}"] = seeds[:, k]; e[f"w{k}"] = w[:, k]
        o = put(n, mesh(n, d, core_m if n == "hero_core" else hero_m, c + off, e), near); m = o.modifiers.new("move", "NODES"); m.node_group = bpy.data.node_groups.get("alive") or alive(rt, T[1040])
    S["alive"] = bpy.data.node_groups["alive"]; S["inner"] = [o for o in near.objects if o.name == "hero_core"]
    d = load("spool_b"); da, db = load("dna_a"), load("dna_b")
    if crowd:
        sb = mesh("spool_b", d, prot_m); sa = mesh("spool_a", load("spool_a"), prot_m)
        # ---- the two spools it hangs from, and their neighbours on the same string
        free = lambda o, c=None: not (o[2] > -9 and math.hypot(o[0], o[1]) < 17 + .26 * max(o[2], 0)) and o[2] < 88 and (c is None or not ((c[:, 2] > -5) & (np.hypot(c[:, 0], c[:, 1]) < 6 + .22 * np.maximum(c[:, 2], 0))).any()); main, mid = [], []
        for end, side in ((-1, 1), (1, 0)):
            e = on(s, np.array([end * HL]), C)[0]; tt = on(s, np.array([end * HL]), T)[0]; out = tt if end < 0 else -tt; best = None
            for a in np.linspace(0, 2 * np.pi, 48, endpoint=False):
                R = rotm(out, a) @ onto(d[f"t{side}"], out); p = Spool(R, e - R @ d[f"e{side}"], d); ax = R @ np.array([0, 0, 1.0]); sc_ = p.o[2] * .5 + abs(ax[2] - .45) * 4 + (0 if end > 0 else 2) * abs(ax[1])      # behind the stretch, seen at a slant
                if best is None or sc_ < best[0]:
                    best = (sc_, p)
            p = best[1]; print("holding spool", end, np.round(p.o, 1)); g, l = grow(rng, p, 1 - side, 4, d, free); main += [(p, side)] + [(x, side) for x in g]; mid += l
        for i, (p, side) in enumerate(main):
            o = put(f"spool{i}", sa, near, None, p.o, p.R); S["move"].append((o, p.o, p.R, p.e[side], .045 if i % 5 == 0 else .03, 0, i))
        for i, c in enumerate(mid):
            put(f"link{i}", bend(f"link{i}", da, c, prot_m), near)
        lap("main string")
        # ---- strings of spools as building stones for the crowd
        stones = []
        for k in range(4):
            c = bpy.data.collections.new(f"string{k}"); p = Spool(rotm((0, 1, 0), k), np.zeros(3), d); g, l = grow(rng, p, k % 2, 8, d, lambda o, c: np.linalg.norm(o) < 34); g = [p] + g; mean = np.mean([x.o for x in g], 0)
            for i, x in enumerate(g):
                o = put(f"s{k}_{i}", sb, c, None, x.o - mean, x.R); S["move"].append((o, x.o - mean, x.R, x.o - mean, .03, 0, 100 + 10 * k + i))
            for i, x in enumerate(l):
                put(f"l{k}_{i}", bend(f"l{k}_{i}", db, x - mean, prot_m), c)
            stones.append((c, np.array([x.o - mean for x in g])))
        lap("stones"); taken = [np.array(x.o) for x, _ in main]; n = 0; full = 210; print("strings of", [len(x[1]) for x in stones])
        for _ in range(9000):
            z = rng.uniform(-420, 72); h = 60 + (110 - z) * .72; o = np.array([rng.uniform(-1, 1) * h * 1.25, rng.uniform(-1, 1) * h * .85, z]); k = int(rng.integers(4)); q4 = rng.normal(size=4); R = np.array(mathutils.Quaternion(q4 / np.linalg.norm(q4)).to_matrix()); c = stones[k][1] @ R.T + o
            if z > -120 and any(np.linalg.norm(c - x, axis=1).min() < 12 for x in taken):
                continue
            if z <= -120 and sum(np.linalg.norm(o - x) < 19 for x in taken) > 0:
                continue
            if not all(free(x) and np.linalg.norm(x) > 24 for x in c):
                continue
            e = put(f"c{n}", None, far, None, o, R); e.instance_type = "COLLECTION"; e.instance_collection = stones[k][0]; S["move"].append((e, o, R, o, .10, 1.6, 200 + n)); taken += list(c) if z > -140 else [o]; n += 1
            if n >= full:
                break
        print("strings in the crowd", n)
        lap("crowd")
        # ---- small proteins everywhere between them
        pm = [mesh(f"prot{i}", load(f"prot{i}"), prot_m) for i in range(6)]; T_ = np.array(taken); n = 0
        for _ in range(6000):
            z = rng.uniform(-150, 100) if rng.random() < .8 else rng.uniform(-60, 30); h = 40 + (110 - z) * .62; o = np.array([rng.uniform(-1, 1) * h * 1.2, rng.uniform(-1, 1) * h * .8, z])
            if np.linalg.norm(T_ - o, axis=1).min() < 7.5 or not (math.hypot(o[0], o[1]) > 9 + .2 * max(z, 0) or z < -14) or (abs(o[2]) < 12 and abs(-math.sin(A0) * o[0] + math.cos(A0) * o[1]) < 5):
                continue
            q4 = rng.normal(size=4); R = np.array(mathutils.Quaternion(q4 / np.linalg.norm(q4)).to_matrix()); x = put(f"p{n}", pm[int(rng.integers(6))], far, None, o, R); S["move"].append((x, o, R, o, .5, 2.4, 600 + n)); n += 1
            if n >= 420:
                break
        lap("proteins")
        # ---- the fringe of the gate, and a few loose threads further in
        th = [load(f"thread{i}") for i in range(3)]
        for i in range(13):
            a = i / 13 * 2 * np.pi + rng.normal(0, .12); u = np.linspace(0, 1, 40); w = rng.uniform(0, 6.28, 4); Lz = rng.uniform(40, 78); ra = 31 - 9 * u ** 1.4 + 2.2 * np.sin(u * 5 + w[0]); an = a + .28 * np.sin(u * 3.2 + w[1]) + .12 * np.sin(u * 8 + w[2]); c = np.stack([ra * np.cos(an), ra * np.sin(an), 119 - Lz * u], 1); put(f"fringe{i}", bend(f"fringe{i}", th[i % 3], c, prot_m, .62), near)
        for i in range(16):
            o = np.array([rng.uniform(-90, 90), rng.uniform(-60, 60), rng.uniform(-110, -25)]); u = np.linspace(-1, 1, 60)[:, None]; a, b_, c_ = rng.normal(0, 1, (3, 3)); a /= np.linalg.norm(a); c = o + a * u * 38 + b_ * np.sin(u * 2.4 + i) * 9 + c_ * np.sin(u * 5.2 + 2 * i) * 3.5; x = put(f"loose{i}", bend(f"loose{i}", th[i % 3], c - o, prot_m, .72), far, None, o); S["move"].append((x, o, np.eye(3), o, .10, 2.0, 1200 + i))
    lap("threads")
    S["crowd"] = [o for o in [*near.objects, *far.objects] if not o.name.startswith("hero")]
    # ---- water round the atoms
    if r1 >= WET:
        wd = load("water"); wm = mesh("water", wd, wat_m, None, dict(lit=np.ones(len(wd["v"])))); P = at["p"]; c = on(s, P[:, 2], C) + on(s, P[:, 2], N) * P[:, :1] + on(s, P[:, 2], bi) * P[:, 1:2]; c = c[np.linalg.norm(c, axis=1) < 6]; n = 0; got = np.zeros((0, 3)); rng = np.random.default_rng(77)          # its own numbers: the same water whether the crowd is loaded or not
        for _ in range(40000):
            o = rng.normal(0, 1, 3); o *= rng.uniform(.3, 3.6) / np.linalg.norm(o)
            if o[2] > .75 or np.linalg.norm(c - o, axis=1).min() < .29 or math.hypot(o[0], o[1]) < .30 + .55 * max(o[2], 0) or abs(-math.sin(A0) * o[0] + math.cos(A0) * o[1]) < 1.18 + .25 * max(o[2], 0) or (len(got) and np.linalg.norm(got - o, axis=1).min() < .36):
                continue
            q4 = rng.normal(size=4); R = np.array(mathutils.Quaternion(q4 / np.linalg.norm(q4)).to_matrix()); x = put(f"w{n}", wm, near, None, o, R); x.visible_shadow = False; S["move"].append((x, o, R, o, 1.1, .10, 3000 + n)); S.setdefault("water", []).append(x); got = np.vstack([got, o]); n += 1
            if n >= 38:
                break
    lap("water")
    if r1 >= VEIL:
        S["veils"] = veils(near); x = put("heart", ball(.13), near); x.data.materials.append(heart(S)); S["late"] = [x] + [o for o in near.objects if o.name.startswith("veil")]
    lap("all"); L = look.window(1500, size=900, strength=1.75, fill=.055, cool=(.97, .98, 1.0), warm=(.80, .88, 1.0)); link(L, [o for o in near.objects if o.name.startswith(("hero", "w"))])
    if r0 < 1490:
        S["gate"] = gate()
    return S


def gate():
    """The warm light of the cell falls in through the opening behind us and dies away on the first coils."""
    d = bpy.data.lights.new("Gate", "AREA"); d.shape = "DISK"; d.size = 90; d.color = (1.0, .62, .47); d.energy = 0; o = bpy.data.objects.new("Gate", d); bpy.context.scene.collection.objects.link(o); o.location = (0, 0, 150); o.visible_camera = False; return d


def link(L, own):
    """The crowd throws no shadow on the stretch and its water (it is taken away at frame GONE and nobody may see that): they get a window of their own that only they can block."""
    c = bpy.data.collections.new("stretch"); x = bpy.data.collections.new("not the stretch")
    for o in own:
        c.objects.link(o); x.objects.link(o)
    for k in x.collection_objects:
        k.light_linking.link_state = "EXCLUDE"
    M = bpy.data.objects.new("Window2", L.data.copy()); M.data.energy *= .78; bpy.context.scene.collection.objects.link(M); M.matrix_world = L.matrix_world.copy(); M.location = L.location; M.rotation_euler = L.rotation_euler; L.light_linking.receiver_collection = x; M.light_linking.receiver_collection = c; M.light_linking.blocker_collection = c


def alive(rt, t0):
    """Geometry nodes: turn round its own line, swing, and every atom's own tremble."""
    g = bpy.data.node_groups.new("alive", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); g.is_modifier = True; t = Tree(g); i = g.nodes.new("NodeGroupInput"); o = g.nodes.new("NodeGroupOutput")
    def at(n, vec=False):
        x = g.nodes.new("GeometryNodeInputNamedAttribute"); x.data_type = "FLOAT_VECTOR" if vec else "FLOAT"; x.inputs[0].default_value = n; return next(k for k in x.outputs if k.enabled and k.name == "Attribute")
    turn, sx, sy, sz, time, amp = (t.val(n) for n in ("turn", "sx", "sy", "sz", "time", "amp")); fall = at("turn")
    def rot(v, ax, a):
        n = g.nodes.new("ShaderNodeVectorRotate"); n.rotation_type = "AXIS_ANGLE"
        for k, x in (("Vector", v), ("Axis", ax), ("Angle", a)):
            if isinstance(x, bpy.types.NodeSocket):
                g.links.new(x, n.inputs[k])
            else:
                n.inputs[k].default_value = x
        return n.outputs[0]
    p = t.v("ADD", at("c", 1), rot(at("off", 1), at("tan", 1), t.m("MULTIPLY", turn, fall))); shift = t.v("SUBTRACT", rot((0, 0, float(rt)), tuple(map(float, t0)), turn), (0, 0, float(rt))); p = t.v("SUBTRACT", p, t.sc(shift, fall))
    p = t.v("ADD", p, t.sc(t("ShaderNodeCombineXYZ", sx, sy, sz), at("sw")))
    for k in range(3):
        n = g.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"; g.links.new(at(f"p{k}", 1), n.inputs["Vector"]); g.links.new(time, n.inputs["W"]); n.inputs["Scale"].default_value = 1; n.inputs["Detail"].default_value = 1
        p = t.v("ADD", p, t.sc(t.v("SUBTRACT", n.outputs["Color"], (.5, .5, .5)), t.m("MULTIPLY", at(f"w{k}"), amp)))
    sp = g.nodes.new("GeometryNodeSetPosition"); g.links.new(i.outputs[0], sp.inputs["Geometry"]); g.links.new(p, sp.inputs["Position"]); g.links.new(sp.outputs[0], o.inputs[0]); return g


def turning(t):
    """Angle of the double spiral round its own line: it comes to rest with the chosen atom towards us, and keeps breathing a little."""
    u = min(max((t - 21.0) / (29.2 - 21.0), 0), 1); return -4.6 * (1 - u) ** 1.9 + .05 * math.sin(t * 1.7) * sm(27, 29, t) * (1 - sm(30.4, 31.4, t))


def way(t, *p):
    """A value that goes smoothly through the points (time, value), in steps of the same factor."""
    from math import exp, log
    for (a, u), (b, v) in zip(p, p[1:]):
        if t < b:
            return exp(log(u) + (log(v) - log(u)) * min(max((t - a) / (b - a), 0), 1))
    return p[-1][1]


def animate(S, f0, f1):
    import time as tm; t0 = tm.time(); animate_(S, f0, f1); print(f"animate {f0}-{f1}: {tm.time() - t0:.1f} s", flush=True)


def animate_(S, f0, f1):
    fr = np.arange(f0 - 1, f1 + 2); T = fr / 60; k = lambda o, p, v, i=-1: look.keys(o, p, f0 - 1, v, i); val = lambda nt, n, fn: k(nt, f'nodes["{n}"].outputs[0].default_value', [fn(x) for x in T]); D = lambda t: zoom.distance(t) / UNIT
    g = S["alive"]; val(g, "turn", turning); val(g, "time", lambda t: t * 2.3); val(g, "amp", lambda t: .075 * sm(26.5, 28.6, t) + .02)
    val(g, "sx", lambda t: .9 * math.sin(t * .9 + .3)); val(g, "sy", lambda t: 2.2 * math.sin(t * .8 + 1.1)); val(g, "sz", lambda t: 1.6 * math.sin(t * .7 + 2.0))
    a = bpy.data.node_groups["air"]; val(a, "near", lambda t: D(t) * 1.06 + 8 * sm(23, 26, t) * (1 - sm(26, 28, t))); val(a, "deep", lambda t: way(t, (22, 220), (24.5, 200), (26.6, 85), (28.25, 1.9), (29.6, 2.8), (31, 2.4))); val(a, "hole", lambda t: -9); val(a, "soft", lambda t: .9 - .47 * sm(31.6, 32.4, t)); val(a, "silver", lambda t: sm(27.0, 28.6, t))
    hero, wat, core = S["mats"]; h = hero.node_tree; val(h, "fog", lambda t: .75 * sm(27.4, 29.3, t) + .25 * sm(29.0, 30.2, t)); val(h, "thick", lambda t: way(t, (27.0, 90), (27.6, 34), (28.33, 5), (28.9, 2.3), (29.6, 1.45), (30.4, 1.05), (31.2, .80), (31.9, .55))); val(h, "gain", lambda t: 1 - .10 * sm(31.3, 32.2, t)); k(h, 'nodes["P"].inputs["Subsurface Weight"].default_value', [.48 * (1 - sm(27.6, 28.6, t)) for t in T])
    val(core.node_tree, "thick", lambda t: way(t, (28.2, 5), (29.2, 1.7), (30.2, 1.0), (31.2, .70), (31.9, .45))); val(core.node_tree, "gain", lambda t: 1.35 - .25 * sm(31.3, 32.2, t)); val(wat.node_tree, "thick", lambda t: 1.0 * sm(27.35, 28.4, t) * (1 - sm(31.0, 31.7, t))); val(wat.node_tree, "gain", lambda t: 1.15)
    for m in S["mats"]:
        val(m.node_tree, "time", lambda t: t); val(m.node_tree, "lean", lambda t: .9 * sm(30.9, 32.2, t)); val(m.node_tree, "crest", lambda t: .45 * sm(30.2, 31.4, t)); val(m.node_tree, "rim", lambda t: sm(27.6, 28.8, t) * (1 - .5 * sm(31.0, 32.0, t))); val(m.node_tree, "fine", lambda t: sm(28.6, 30.8, t))
    val(wat.node_tree, "rim", lambda t: 1.3 * sm(27.3, 27.8, t) * (1 - .5 * sm(31.0, 32.0, t)))
    if "veils" in S:
        val(S["veils"].node_tree, "on", lambda t: sm(30.7, 31.5, t)); val(bpy.data.node_groups["breath"], "time", lambda t: 31.9 * .55 + (t - 31.9) * .55 / 7); q = S["heart"].node_tree; val(q, "dist", D); val(q, "on", lambda t: sm(30.6, 32.1, t) ** 2)
    glow = lambda t: 1 - sm(1398 / 60, 1482 / 60, t); val(a, "gate", lambda t: .55 * glow(t))
    if "gate" in S:
        k(S["gate"], "energy", [6.0e4 * glow(t) for t in T])
    for o, p, R, pivot, ra, la, seed in S["move"]:
        if seed >= 3000 and f1 < 1620:
            continue
        rr = np.random.default_rng(seed); w = rr.uniform(.6, 1.5, (2, 6)) * (2.2 if seed >= 3000 else 1); ph = rr.uniform(0, 6.28, (2, 6)); q = np.array([(np.sin(T * w[0, j] + ph[0, j]) + .5 * np.sin(T * w[1, j] * 1.9 + ph[1, j])) / 1.3 for j in range(6)]).T; Q0 = mathutils.Matrix(np.asarray(R).tolist()).to_quaternion(); qs, ls = [], []
        for row in q:
            v = mathutils.Vector(row[:3] * ra); dq = mathutils.Quaternion(v, v.length) if v.length > 1e-9 else mathutils.Quaternion(); qs.append(tuple(dq @ Q0)); ls.append(np.array(dq @ mathutils.Vector(p - pivot)) + pivot + row[3:] * la)
        k(o, "rotation_quaternion", qs); k(o, "location", ls)


def update(S, f):
    g = f >= GONE
    if S.get("gone", False) != g:
        S["gone"] = g
        for x in S["crowd"]:
            x.hide_render = g
    for key, first, what in (("dry", WET, S.get("water", []) + S["inner"]), ("clear", VEIL, S.get("late", []))):
        h = f < first
        if S.get(key) != h:
            S[key] = h
            for x in what:
                x.hide_render = h


def opening(t):
    return zoom.OPEN * (1 + 1.6 * sm(24.2, 26, t) * (1 - sm(26.6, 27.8, t)) - .5 * sm(26.6, 27.8, t) * (1 - sm(30.2, 31.0, t)))


def focus(t):
    """Metres. While the atoms are pearls the eye rests on the skin of the chosen one, not on its middle."""
    return zoom.distance(t) - .15e-9 * sm(26.6, 27.8, t) * (1 - sm(30.2, 31.0, t))
