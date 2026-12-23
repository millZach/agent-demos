"""The flower whose petals are windows: a shut lotus bud that opens ring after ring (times: bloom.py), 14 petals a ring. The outer rings grow out of the picture while new ones open from the heart.
`time` builds the same flower without windows (UNIT = how large one unit is there)."""
import json, math, os
import numpy as np
import bpy
from mathutils import Matrix, Vector
import look, clock, wkit, bloom
from clock import smooth, smoother

N, Q, R0 = 14, 1.40, .30                                    # petals a ring; each ring is Q times the next inner one; reach of a newborn petal (m)
RINGS = 12
LATE = (.91, .97, 1.03, 1.10)                               # four different petals a ring, some opening later than others
G0, G1 = bloom.G0, bloom.RATE
UNIT = 1.0                                                  # metres of the scene in one unit of the flower: only for the depth of bumps and the strength of its lamp
DROP, LIFT, TILT, ROLL = .42, 0.0, 0.0, .235                # (like a windmill: every petal lies over the next one) how far each ring stands behind the next inner one, how far a ring's front petals stand before its back ones (parts of the reach), their tilt and roll. Found with cuts.py: petals must not cut through each other
STAGES = (0.0, .5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 7.5)      # ages at which the petal's shape is worked out


growth = bloom.growth


def order(j):
    """Which ring this one is, counted from the outside."""
    return j


def age(j, t):
    return growth(t) - j


def shape_age(j, t, i=0):
    """How far its shape is open: 0 shut in the bud, then its age. Rings born after the bud slide out from under the golden heart half open."""
    a = age(j, t)
    if j not in bloom.OPEN:
        return max(1.6, a)
    k = bloom.unfold(j, t, i); return clock.lerp(min(.9, a), a, k) if j >= 6 else (a * k if a <= 3 else 3 * k + (a - 3) * smooth(.55, 1, k)) + bloom.over(j, t, i) * min(1, a / 3)


def reach(a):
    """How far a petal of that age reaches from the axis, m."""
    return R0 * Q ** a


# rim, blade, veins, spots (0 or 1) of each ring from the first (outermost) to the last born: gold at the heart, then outwards white, rose, magenta, violet, green
TINT = dict(white=((.93, .90, .88), (.97, .94, .90), (.72, .30, .46), 0), gold=((1.0, .72, .30), (1.0, .86, .55), (.82, .32, .04), 0), rose=((.95, .42, .54), (.98, .66, .66), (.70, .06, .22), 0), magenta=((.82, .06, .34), (.92, .24, .50), (.42, .0, .14), 0),
            violet=((.46, .22, .80), (.66, .48, .94), (.20, .04, .50), 0), green=((.66, .80, .24), (.86, .92, .54), (.34, .48, .06), 1), apricot=((1.0, .40, .16), (1.0, .72, .46), (.75, .14, .03), 0))
RINGTINT = ("violet", "rose", "magenta", "white", "green", "violet", "magenta", "rose", "white", "apricot", "gold", "gold", "rose", "magenta")


turn = bloom.turn


def outline(v, W):
    s = np.clip(v / .56, 0, 1); return W * (.13 + .87 * s * s * (3 - 2 * s)) * np.sqrt(np.clip(1 - v ** 5.5, 0, 1))


# ---- the shut bud: the shape of `time/lotus.py` (length 1) ----
BUDLINE = np.array([(0, .60), (.05, .92), (.12, 1.32), (.22, 1.76), (.34, 2.02), (.46, 2.05), (.58, 1.88), (.70, 1.54), (.81, 1.10), (.90, .68), (.96, .34), (1.0, .05)]) / [1, 6.3]
LAYERS = [(.90, 55), (.97, 54), (1.0, 58)]                  # three layers of petals: how high they reach, half their width round the bud (degrees)
_bl = {}


def bud_line(lay):
    """The middle line of a shut petal of that layer, 200 points evenly along it: length, direction (radians), distance from the axis, part of its height."""
    if lay not in _bl:
        q = np.linspace(0, 1, 400); x = q * LAYERS[lay][0]; g = np.linspace(0, 1, 1200); r = np.interp(g, *BUDLINE.T); w = np.exp(-.5 * (np.arange(-60, 61) / 22) ** 2); r = np.convolve(np.pad(r, 60, mode="reflect", reflect_type="odd"), w / w.sum(), "valid"); r = np.interp(x, g, r); r = np.maximum(r - .0205 * lay * np.clip(r / .325, .1, 1) ** .45, .004)
        d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(r)))]); s = np.linspace(0, d[-1], 200); r, x = np.interp(s, d, r), np.interp(s, d, x); _bl[lay] = (d[-1], np.arctan2(np.gradient(x), np.gradient(r)), r, x / LAYERS[lay][0])
    return _bl[lay]


def sheet(u, v, a, var, lay=1):
    """The petal as a surface: u -1..1 across, v 0..1 along, a = age (0 = shut in layer lay of the bud, 3 = open). Unit size (reach = about 1). x = outwards, y = sideways, z = towards us. Returns points (n, 3).
    Opening = every piece of the petal turns from its place in the bud to its place in the open flower, the foot first, the tip last: a soft wave runs out along it."""
    r = np.random.default_rng(100 + var); o = smooth(0, 3.0, a); n = 200; s = np.linspace(0, 1, n); far = min(1.0, max(0.0, a / 3.0)); k_ = np.clip(1.45 * far - .45 * s, 0, 1); k_ = k_ * k_ * (3 - 2 * k_); kv = np.interp(v, s, k_)
    Lc, tc, rc, qc = bud_line(lay); e0 = clock.lerp(34, 12, smooth(3, 7.5, a)); th = tc * (1 - k_) + np.radians(e0 - 34 * s ** 1.3) * k_; L = clock.lerp(Lc, .98, o)
    cx, cz = np.concatenate([[0], np.cumsum(np.cos(th[:-1]) / (n - 1))]) * L, np.concatenate([[0], np.cumsum(np.sin(th[:-1]) / (n - 1))]) * L
    X, Z, T = np.interp(v, s, cx), np.interp(v, s, cz), np.interp(v, s, th)
    W = .262 * r.uniform(.88, 1.13); tw = r.normal(0, .10); wo = outline(v, W); q = np.interp(v, s, qc); g = np.clip(q / .45, 0, 1); ha = math.radians(LAYERS[lay][1]) * (.62 + .38 * g * g * (3 - 2 * g)) * np.clip(1 - q ** 3.6, 0, 1) ** .60 + .002      # half its width as an angle round the bud
    w = np.interp(v, s, rc) * ha * (1 - kv) + wo * kv; C = ha * (1 - kv) + np.radians(9) * (.5 + .5 * v) * kv
    phi = u * C; side = w * np.sin(phi) / C; up = w * (1 - np.cos(phi)) / C + .0108 * phi * (1 - kv)            # cupped; in the bud one edge lies inside the next petal, the other outside
    k = np.clip(wo / W / .7, 0, 1); z = np.where(v > .56, u * k * k * (3 - 2 * k), u)      # towards the tip everything that differs from side to side dies away: all sides meet in one point
    rim = np.clip((np.abs(z) - .72) / .28, 0, 1); tip = np.clip((v - .86) / .14, 0, 1); edge = np.clip(rim + tip, 0, 1.3)
    f = [r.uniform(5, 7), r.uniform(9, 13), r.uniform(17, 23)]; ph = r.uniform(0, 6.28, 6); sg = np.clip((z + .6) / 1.2, 0, 1); sg = sg * sg * (3 - 2 * sg)      # the two sides ripple differently and pass softly into each other (a hard step here tore the tip)
    ruf = .55 * np.sin(f[0] * v * 1.3 + ph[0] + 2.1 * sg) + .5 * np.sin(f[1] * v * 1.2 + ph[1] + 1.3 * sg) + .22 * np.sin(f[2] * v + ph[2] + sg)
    ruf += .5 * tip * np.sin(z * 5 + ph[3]); few = .05 + .95 * o
    q_ = np.clip((z + .35) / .7, 0, 1); q_ = q_ * q_ * (3 - 2 * q_); up = up - .030 * o * (1 - q_) * np.abs(z) ** 1.5; up = up + .034 * few * (.18 + .82 * q_) * ruf * (np.abs(z) ** 2.2 + .8 * tip) * np.clip(v * 2.2 - .25, 0, 1)
    up = up - (.010 + .010 * np.sin(7 * v + ph[4] + 2 * sg)) * edge ** 2.2 * o                  # the edge rolls back
    up = up - .016 * few * np.exp(-(z / .07) ** 2) * (1 - v) ** .5 + .010 * np.sin(3 * math.pi * z) * v * o     # the middle fold, shallow furrows
    side = side + (.02 + .02 * r.random()) * np.sin(4 * v + ph[5]) * o; k = tw * o * v ** 1.5; side, up = side * np.cos(k) - up * np.sin(k), side * np.sin(k) + up * np.cos(k)      # a little twist, every petal its own
    return np.stack([X - np.sin(T) * up, side, Z + np.cos(T) * up], 1)


def petal_grid(nu, nv):
    uu = np.sin(np.linspace(-1, 1, nu) * math.pi / 2) * .55 + np.linspace(-1, 1, nu) * .45; vv = np.linspace(0, 1, nv) ** .92; vv = 1 - (1 - vv) ** 1.25; V, U = np.meshgrid(vv, uu, indexing="ij"); return U, V


def build_mesh(name, var, dew=True, lay=1, nu=57, nv=73):
    U, V = petal_grid(nu, nv); u, v = U.ravel(), V.ravel(); keys = [sheet(u, v, a, var, lay) for a in STAGES]
    i = np.arange(nu * nv).reshape(nv, nu); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); matid = np.zeros(len(F), int)
    w = outline(v, 1.0); edge = np.minimum((1 - np.abs(u)) * w, (1 - v) * 2.4); wet = np.zeros(len(u)); UV = np.stack([u * .5 + .5, v], 1)
    if dew:                                                 # dewdrops: flattened balls that sit on the skin, inside mostly near the edge, on the outer petals of the bud all over their backs. They roll towards the tip as the petal bends down
        r = np.random.default_rng(50 + var + 7 * lay); back = 26 if var < 8 and lay < 2 else 6 if var < 12 else 0; m = (9 if var % 3 != 1 else 3) + back; du = np.concatenate([r.choice([-1, 1], m - back) * r.uniform(.86, .985, m - back), r.uniform(-.80, .80, back)]); dv = np.concatenate([r.uniform(.40, .95, m - back), r.uniform(.10, .86, back)]); big = np.concatenate([.004 + .012 * r.random(m - back) ** 2.5, .0022 + .0090 * r.random(back) ** 3.0]); face = np.where(np.arange(m) < m - back, 1.0, -1.0); far = r.uniform(.02, .16, m)
        a_, b_ = np.meshgrid(np.linspace(0, math.pi, 9), np.linspace(0, 2 * math.pi, 13)[:-1], indexing="ij"); ball = np.stack([np.sin(a_) * np.cos(b_), np.sin(a_) * np.sin(b_), np.cos(a_)], -1).reshape(-1, 3)
        q = np.arange(9 * 12).reshape(9, 12); q = np.concatenate([q, q[:, :1]], 1); BF = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
        for s, a in enumerate(STAGES):
            dw = np.minimum(dv + far * smooth(.2, 4.0, a), .965); c = sheet(du, dw, a, var, lay); e1 = sheet(du + .004, dw, a, var, lay) - c; e2 = sheet(du, dw + .004, a, var, lay) - c; nn = np.cross(e2, e1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); nn *= face[:, None]
            e1 /= np.linalg.norm(e1, axis=1, keepdims=True); e2 = np.cross(nn, e1)
            pts = c[:, None] + big[:, None, None] * (ball[None, :, :1] * e1[:, None] + ball[None, :, 1:2] * e2[:, None] + (np.where(face > 0, .62, .46)[:, None, None] * ball[None, :, 2:] + np.where(face > 0, .34, .48)[:, None, None]) * nn[:, None]); keys[s] = np.concatenate([keys[s], pts.reshape(-1, 3)])
        P0 = keys[-1][:nu * nv]; cc = sheet(du, dw, STAGES[-1], var, lay)
        for c_, b_ in zip(cc[:m - back], big):
            wet = np.maximum(wet, np.clip(2.4 - np.linalg.norm(P0 - c_, axis=1) / (b_ + .012), 0, 1))
        base = nu * nv; F = np.concatenate([F] + [BF + base + k * len(ball) for k in range(m)]); matid = np.concatenate([matid, np.ones(m * len(BF), int)])
        edge = np.concatenate([edge, np.zeros(m * len(ball))]); wet = np.concatenate([wet, np.zeros(m * len(ball))]); UV = np.concatenate([UV, np.zeros((m * len(ball), 2))])
    me = bpy.data.meshes.new(name); me.from_pydata([], [], []); me.vertices.add(len(edge)); me.vertices.foreach_set("co", keys[-1].ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4)); me.polygons.foreach_set("material_index", matid); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update(calc_edges=True)
    me.attributes.new("edge", "FLOAT", "POINT").data.foreach_set("value", edge); me.attributes.new("wet", "FLOAT", "POINT").data.foreach_set("value", wet); me.uv_layers.new(name="uv").data.foreach_set("uv", UV[F.ravel()].ravel())
    ob = bpy.data.objects.new(name, me); ob.shape_key_add(name="Basis")
    for s in range(len(STAGES) - 1):
        k = ob.shape_key_add(name=f"s{s}"); k.data.foreach_set("co", keys[s].ravel()); k.value = 0
    dress(ob, "rose"); return ob


def dress(ob, tint, wide=0.0, r=None):
    """Gives one petal its colours (TINT). The material reads them from the object. wide = how much broader the skin is before the window starts."""
    ti = TINT[tint]; g = 1 + (r.normal(0, .06) if r else 0); ob["p_rim"], ob["p_mid"], ob["p_vein"] = [[float(min(1, x * g * (1 + (r.normal(0, .03) if r else 0)))) for x in c] for c in ti[:3]]; ob["p_misc"] = [float(wide), float(ti[3]), 0.0]


def key_shape(me, frames, ages):
    """Between two stages the two nearest shapes share the weight."""
    S = np.array(STAGES); a = np.clip(ages, S[0], S[-1])
    for s in range(len(STAGES) - 1):
        w = np.interp(a, S, np.eye(len(S))[s]); wkit.keys(me.shape_keys, f'key_blocks["s{s}"].value', frames, w)


# ---- what it is made of ----
def tissue(window=True, pictures=None):
    m = bpy.data.materials.new("worlds_petal" if window else "worlds_petal_plain"); nt = m.node_tree; nt.nodes.clear(); N_, L = nt.nodes.new, nt.links.new

    def math_(op, a, b=None, clamp=False):
        n = N_("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for k, x in enumerate((a, b)):
            if x is not None:
                if isinstance(x, (int, float)):
                    n.inputs[k].default_value = x
                else:
                    L(x, n.inputs[k])
        return n.outputs[0]

    def step(x, lo, hi, a=0., b=1.):
        n = N_("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"; n.inputs[1].default_value, n.inputs[2].default_value, n.inputs[3].default_value, n.inputs[4].default_value = lo, hi, a, b; L(x, n.inputs[0]); return n.outputs[0]

    def mix(f, a, b, kind="MIX"):
        n = N_("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = kind
        for i, x in ((0, f), (6, a), (7, b)):
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            elif isinstance(x, tuple):
                n.inputs[i].default_value = (*x, 1)
            else:
                L(x, n.inputs[i])
        return n.outputs[2]
    at = N_("ShaderNodeAttribute"); at.attribute_name = "edge"; edge = at.outputs["Fac"]; uv = N_("ShaderNodeUVMap"); uv.uv_map = "uv"; sx = N_("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sx.inputs[0]); v = sx.outputs[1]
    im = N_("ShaderNodeTexImage"); im.image = bpy.data.images.load("/root/work/wideopen/tex/worlds/petal.png", check_existing=True); im.image.colorspace_settings.name = "Non-Color"; L(uv.outputs[0], im.inputs[0])
    sp = N_("ShaderNodeSeparateColor"); L(im.outputs[0], sp.inputs[0]); vein, net, blot = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    def ob_at(name):
        q = N_("ShaderNodeAttribute"); q.attribute_type = "OBJECT"; q.attribute_name = name; return q.outputs["Vector"]
    misc = N_("ShaderNodeSeparateXYZ"); L(ob_at("p_misc"), misc.inputs[0]); wide, spots, fade = misc.outputs
    e2 = math_("ADD", edge, math_("MULTIPLY", math_("SUBTRACT", blot, .5), .16)); e2 = math_("SUBTRACT", e2, wide)
    rimc, midc, veinc = ob_at("p_rim"), ob_at("p_mid"), ob_at("p_vein"); col = mix(step(e2, .03, .30), rimc, midc); col = mix(math_("MULTIPLY", step(v, .56, .16), .80), col, (1.0, .74, .34)); col = mix(math_("MULTIPLY", math_("SUBTRACT", blot, .35), .55, True), col, rimc)
    col = mix(math_("MULTIPLY", vein, .50), col, veinc); col = mix(math_("MULTIPLY", net, .20), col, veinc)
    vo = N_("ShaderNodeTexVoronoi"); mp = N_("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (9, 13, 1); L(uv.outputs[0], mp.inputs[0]); L(mp.outputs[0], vo.inputs["Vector"]); vo.inputs["Scale"].default_value = 1.0; col = mix(math_("MULTIPLY", spots, step(math_("ADD", vo.outputs["Distance"], math_("MULTIPLY", blot, .25)), .36, .26)), col, (.24, .012, .05))
    clear = step(math_("ADD", edge, math_("MULTIPLY", math_("SUBTRACT", net, .3), .03)), .115, .0)                                                       # the last millimetres are clear, thin and full of light
    # the skin opens cell by cell: first between the finest veins, further in only the big ones are left as threads
    inn = math_("MINIMUM", e2, math_("MULTIPLY", math_("SUBTRACT", math_("ADD", v, math_("MULTIPLY", blot, .14)), .30), .62)); web = math_("MAXIMUM", math_("MULTIPLY", net, .80), vein); dd = math_("SUBTRACT", inn, math_("ADD", .065, math_("MULTIPLY", web, .11))); open_ = step(dd, -.045, .060)
    th = math_("ADD", .16, math_("MULTIPLY", inn, 4.4)); open_ = math_("MULTIPLY", open_, math_("SUBTRACT", 1.0, step(math_("SUBTRACT", vein, th), .0, .16), True)); open_ = math_("MULTIPLY", open_, .985)
    cell = N_("ShaderNodeTexVoronoi"); cm = N_("ShaderNodeMapping"); cm.inputs["Scale"].default_value = (150, 330, 1); L(uv.outputs[0], cm.inputs[0]); L(cm.outputs[0], cell.inputs["Vector"]); cell.inputs["Scale"].default_value = 1.0           # little domed cells: they make a petal glitter
    bump = N_("ShaderNodeBump"); bump.inputs["Strength"].default_value = .6; bump.inputs["Distance"].default_value = .006 * UNIT; L(math_("ADD", math_("ADD", math_("MULTIPLY", vein, .9), math_("MULTIPLY", cell.outputs["Distance"], -.10)), math_("ADD", math_("MULTIPLY", net, .10), math_("ADD", math_("MULTIPLY", blot, .7), math_("MULTIPLY", step(dd, -.06, .07), -.5 if window else 0.0)))), bump.inputs["Height"])
    p = N_("ShaderNodeBsdfPrincipled"); L(col, p.inputs["Base Color"]); L(bump.outputs[0], p.inputs["Normal"]); p.inputs["Roughness"].default_value = .42; p.inputs["Sheen Weight"].default_value = .35; p.inputs["Sheen Roughness"].default_value = .4; p.inputs["Coat Weight"].default_value = .15; p.inputs["Coat Roughness"].default_value = .25
    tr = N_("ShaderNodeBsdfTranslucent"); L(mix(math_("MULTIPLY", clear, .55), mix(.45, col, mix(1.0, col, col, "MULTIPLY")), (1.0, .95, .88)), tr.inputs[0]); L(bump.outputs[0], tr.inputs["Normal"]); ms = N_("ShaderNodeMixShader"); L(math_("ADD", .50, math_("MULTIPLY", clear, .42)), ms.inputs[0]); L(p.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2]); body = ms.outputs[0]; tp = N_("ShaderNodeBsdfTransparent"); mt = N_("ShaderNodeMixShader"); L(math_("MULTIPLY", clear, .38), mt.inputs[0]); L(body, mt.inputs[1]); L(tp.outputs[0], mt.inputs[2]); body = mt.outputs[0]
    ro = N_("ShaderNodeAttribute"); ro.attribute_type = "OBJECT"; ro.attribute_name = "p_rose"; mr = N_("ShaderNodeMixShader"); L(ro.outputs["Fac"], mr.inputs[0]); L(body, mr.inputs[1]); L(lotus_skin(nt), mr.inputs[2]); body = mr.outputs[0]; m.cycles.emission_sampling = "NONE"
    midc = mix(math_("MULTIPLY", ro.outputs["Fac"], 1.0), midc, (1.0, .70, .66))      # the tint of a window's soft border: that of the skin round it
    if window:
        hole = open_; veil = step(inn, .19, .02); hole = math_("MULTIPLY", hole, math_("SUBTRACT", 1.0, math_("MULTIPLY", veil, .30)))
        nr = N_("ShaderNodeAttribute"); nr.attribute_type = "OBJECT"; nr.attribute_name = "p_near"; near = nr.outputs["Fac"]; hole = math_("MAXIMUM", hole, math_("MULTIPLY", near, step(inn, .06, .17)))       # the petal we fly through: its last threads melt away as we come close, and its window becomes perfectly clear
        film = N_("ShaderNodeBsdfGlossy"); film.inputs["Roughness"].default_value = .10; fr = N_("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.28; mf = N_("ShaderNodeMixShader"); L(math_("MULTIPLY", fr.outputs[0], math_("MULTIPLY", math_("SUBTRACT", 1.0, near), .17)), mf.inputs[0]); ao = N_("ShaderNodeAmbientOcclusion"); ao.samples = 3; vt = N_("ShaderNodeVectorTransform"); vt.vector_type = "VECTOR"; vt.convert_from = "OBJECT"; vt.convert_to = "WORLD"; vt.inputs[0].default_value = (0, 1, 0); ln = N_("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(vt.outputs[0], ln.inputs[0]); L(math_("MULTIPLY", ln.outputs["Value"], .55), ao.inputs["Distance"]); po = pictured(nt, pictures) if pictures else wkit.portal(nt)
        # shade from the petals above, and the skin's own colour where we look along it: that is what gives the clear part its shape
        fw = N_("ShaderNodeLayerWeight"); fw.inputs[0].default_value = .32; clearc = mix(math_("MAXIMUM", step(fw.outputs["Facing"], .30, .98, 0, .60), math_("MULTIPLY", veil, .55)), (1.22, 1.22, 1.22), midc); wt = N_("ShaderNodeAttribute"); wt.attribute_name = "wet"; L(mix(near, mix(math_("MAXIMUM", math_("MAXIMUM", step(ao.outputs["AO"], .12, .86), wt.outputs["Fac"]), math_("MULTIPLY", fade, .72)), mix(1.0, midc, (.16, .11, .14), "MULTIPLY"), clearc), (1.0, 1.0, 1.0)), po.node.inputs["Color"]); L(getattr(po, "socket", po), mf.inputs[1]); L(film.outputs[0], mf.inputs[2])
        mw = N_("ShaderNodeMixShader"); L(hole, mw.inputs[0]); L(body, mw.inputs[1]); L(mf.outputs[0], mw.inputs[2]); body = mw.outputs[0]
    o = N_("ShaderNodeOutputMaterial"); L(body, o.inputs[0]); return m


SOFT = "/root/work/wideopen/tex/worlds/soft.exr"


def atlas(m, d, row, path):
    """Colour of a panorama in direction d (centre of the picture = ahead, +y). Many lie in one file, one above the other; row = vector (which, how many). (Blender writes these files with the curve of sRGB, also as EXR.)"""
    x, y, z = m.xyz(m.v("NORMALIZE", d)); w = m.xyz(row); u = m.add(m.f("DIVIDE", m.f("ARCTAN2", x, y), 2 * math.pi), .5); v = m.add(m.f("DIVIDE", m.f("ARCSINE", z), math.pi), .5); v = m.f("DIVIDE", m.add(w[0], m.f("MINIMUM", m.f("MAXIMUM", v, .004), .996)), w[1])
    im = m.nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(path, check_existing=True); im.image.colorspace_settings.name = "sRGB"; m.put(im.inputs[0], m.vec(u, v, 0.0)); return im.outputs[0]


def pictured(nt, path):
    """A window as wkit.portal, but what lies behind it is a panorama taken once from its far side (panorama.py), object property w_p = (which, how many). For `time`, where the worlds are not there."""
    from shapes import M
    p = wkit.portal(nt, turned=True).node; d = p.inputs["Direction"].links[0].from_socket; nt.nodes.remove(p); m = M.__new__(M); m.nt = nt; c = atlas(m, d, m.attr("w_p", "OBJECT", vec=True), path); e = nt.nodes.new("ShaderNodeEmission"); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; nt.links.new(c, mx.inputs[6]); nt.links.new(mx.outputs[2], e.inputs[0])
    class Out:                                              # looks like the socket of the portal: its colour is the tint
        node = type("N", (), {"inputs": {"Color": mx.inputs[7]}})(); socket = e.outputs[0]
    return Out


def lotus_skin(nt):
    """What every petal wears until its window clears: the skin of the lotus bud (from `time/tm_bud.py`, painted in time/lotus.png). Creamy gold at the foot, rose in the middle, deep rose at the tip and along the edge, fine veins; light comes through it, and it glows from within (object property glow)."""
    import sys
    if "/root/work/wideopen/time" not in sys.path:
        sys.path.append("/root/work/wideopen/time")
    from tm_nodes import G, S as So, principled, mixs, transl, emit, add
    g = G(nt); uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "uv"; im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load("/root/work/wideopen/assets/time/lotus.png", check_existing=True); im.image.colorspace_settings.name = "Non-Color"; g.put(im.inputs[0], So(g, uv.outputs[0])); vein, hairs, blot = g.sep(So(g, im.outputs[0])); u, v, _ = g.sep(So(g, uv.outputs[0])); edge = g.attr("edge"); far = v + (blot - .5) * .30
    c = g.ramp(far, [(.02, (1.0, .86, .50)), (.18, (.99, .82, .66)), (.42, (.96, .60, .62)), (.70, (.92, .34, .46)), (.97, (.82, .10, .28))]); c = g.mix(g.step(.34, .0, edge + (blot - .5) * .16) * .50, c, (.86, .16, .32)); deep = g.mix(1.0, c, (.60, .17, .34), "MULTIPLY"); c = g.mix(g.clamp(vein * .85 + hairs * .22), c, deep)
    n = g.bump(vein * .55 + hairs * .16 + blot * .5, .45, .0027 * UNIT); p = principled(g, Base_Color=c, Roughness=.44, Normal=n, Sheen_Weight=.3, Sheen_Roughness=.4, Coat_Weight=.12, Coat_Roughness=.28); body = mixs(g, .46, p, transl(g, g.mix(.5, c, g.mix(1.0, c, c, "MULTIPLY")), n))
    face = g.out(g.node("ShaderNodeLayerWeight", .45), "Facing"); warm = g.ramp(far, [(.05, (1.0, .60, .22)), (.45, (1.0, .36, .32)), (.95, (.95, .09, .22))]); k = g.attr("glow", "OBJECT") * g.max(1.0 - vein * .85 - hairs * .30, .05) * (.55 + blot * .7) * (.55 + g.step(.9, .1, face) * .6) * (.35 + g.step(.0, .16, edge) * .65); r = add(g, body, emit(g, warm, k))
    # the worlds shine through the thin skin before it clears: a very soft panorama of the world this petal will show (tex/worlds/soft.exr, one row for every world), as coloured light between the veins
    import os
    if os.path.exists(SOFT):
        from shapes import M
        p = wkit.portal(nt, turned=True).node; d = p.inputs["Direction"].links[0].from_socket; nt.nodes.remove(p); m = M.__new__(M); m.nt = nt; col = atlas(m, d, m.attr("w_q", "OBJECT", vec=True), SOFT); thin = g.step(.03, .34, edge) * g.step(.16, .46, v) * g.max(1.0 - vein * .75 - hairs * .35, .06) * (.55 + blot * .8) * g.attr("shine", "OBJECT"); r = add(g, r, emit(g, g.mix(1.0, So(g, col), (1.0, .80, .82), "MULTIPLY"), thin * 2.0))
    return getattr(r, "k", r)


def dew():
    """Clear drops: like a small lens they show the world behind them upside down and bright, their skin mirrors the sun. For light on its way to the petal they are clear (no dark shadow)."""
    m = bpy.data.materials.new("worlds_dew"); nt = m.node_tree; nt.nodes.clear(); N_, L = nt.nodes.new, nt.links.new; ge, lp = N_("ShaderNodeNewGeometry"), N_("ShaderNodeLightPath")
    t = N_("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (.97, .98, .99, 1); k = N_("ShaderNodeBsdfRefraction"); k.inputs["Roughness"].default_value = 0; k.inputs["IOR"].default_value = 1.33; g = N_("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = .03; f = N_("ShaderNodeFresnel"); f.inputs[0].default_value = 1.33
    x = N_("ShaderNodeMixShader"); L(f.outputs[0], x.inputs[0]); L(k.outputs[0], x.inputs[1]); L(g.outputs[0], x.inputs[2]); a = N_("ShaderNodeMath"); a.operation = "MAXIMUM"; L(ge.outputs["Backfacing"], a.inputs[0]); L(lp.outputs["Is Shadow Ray"], a.inputs[1])
    y = N_("ShaderNodeMixShader"); L(a.outputs[0], y.inputs[0]); L(x.outputs[0], y.inputs[1]); L(t.outputs[0], y.inputs[2]); o = N_("ShaderNodeOutputMaterial"); L(y.outputs[0], o.inputs[0]); return m


def heart(col):
    """The golden middle: hundreds of fine curved stamens with pollen on their tips, thinning into a dome of small buds round a deep amber eye."""
    import bmesh
    r = np.random.default_rng(9); cu = bpy.data.curves.new("worlds_stamens", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .0026; cu.bevel_resolution = 1; cu.resolution_u = 5; tips = []; K = 420
    for k in range(K):
        an = k * 2.39996; h = (k + .5) / K; base = .062 + .085 * h ** .6; out = clock.lerp(.012, .165, h ** 1.3) * r.uniform(.72, 1.18); up = clock.lerp(.125, .085, h) * r.uniform(.7, 1.3); d = np.array([math.cos(an), math.sin(an)]); e = np.array([-d[1], d[0]]) * r.normal(0, .016); s = cu.splines.new("BEZIER"); s.bezier_points.add(2)
        P = [np.array([*(d * base), .0]), np.array([*(d * (base + out * .30) + e), up * .85]), np.array([*(d * (base + out) + 2 * e), up * clock.lerp(1.0, .55, h)])]
        for bp, q in zip(s.bezier_points, P):
            bp.co = q; bp.handle_left_type = bp.handle_right_type = "AUTO"
        s.bezier_points[0].radius, s.bezier_points[1].radius, s.bezier_points[2].radius = 1.5, .8, .5; tips.append((P[2], an, P[2] - P[1]))

    def warm(name, c, glow, e, **kw):                       # living matter that the light inside the flower shines through
        g, nt, b = wkit.surface(name, c, .5, Subsurface_Weight=.5, Subsurface_Radius=(.03, .012, .003), **kw); b.inputs["Subsurface Scale"].default_value = .5; b.inputs["Emission Color"].default_value = (*glow, 1); b.inputs["Emission Strength"].default_value = e; g.cycles.emission_sampling = "NONE"; return g
    g = warm("worlds_gold", (1.0, .58, .03), (1, .45, .015), .36); o = bpy.data.objects.new("worlds_stamens", cu); col.objects.link(o); cu.materials.append(g); out = [o]

    def small(name, mat, size, rough, sub=2):
        me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); q_ = r.uniform(0, 6, 3)
        for q in bm.verts:
            n = q.co.copy(); k = 1 + rough * (math.sin(7 * n.x + q_[0]) * math.sin(8 * n.y + q_[1]) + .6 * math.sin(17 * n.x + 13 * n.z + q_[2])); q.co = Vector((n.x * size[0], n.y * size[1], n.z * size[2])) * k * (1 - .35 * math.exp(-(n.x / .18) ** 2) * (n.z > 0))
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(me); bm.free(); me.materials.append(mat); return me
    pm = [warm("worlds_pollen", (1.0, .69, .07), (1, .52, .02), .26, Sheen_Weight=.6), warm("worlds_pollen2", (.98, .52, .03), (1, .42, .012), .22, Sheen_Weight=.6)]; an_ = [small(f"worlds_anther{k}", pm[k % 2], (.0052, .0112, .0050), .10) for k in range(4)]
    for (q, an, dq) in tips:
        a = bpy.data.objects.new("worlds_anther", an_[r.integers(0, 4)]); col.objects.link(a); a.location = q; a.rotation_euler = (r.uniform(-.7, .7), r.uniform(-.7, .7), an + r.uniform(-.8, .8)); a.scale = [r.uniform(.75, 1.4)] * 3; out.append(a)
    # the dome: small closed buds in the sunflower's order, from amber in the middle to gold outside
    bud = [small(f"worlds_bud{k}", warm(f"worlds_bud{k}", c, gl, e), (1, 1, 1.5), .05) for k, (c, gl, e) in enumerate((((.52, .13, .004), (1, .24, .004), .18), ((.90, .36, .012), (1, .35, .008), .26), ((1.0, .60, .04), (1, .46, .015), .30)))]
    for k in range(260):
        h = math.sqrt((k + .5) / 260); an = k * 2.39996; R = .118 * h; b = bpy.data.objects.new("worlds_bud", bud[0 if h < .42 + .08 * r.normal() else 1 if h < .74 + .06 * r.normal() else 2]); col.objects.link(b); b.location = (R * math.cos(an), R * math.sin(an), .072 * math.sqrt(max(0, 1 - (h * .93) ** 2)) - .014 * math.exp(-(h / .16) ** 2)); s = clock.lerp(.0042, .0068, h); b.scale = (s, s, s * r.uniform(.9, 1.25)); b.rotation_euler = (0, h * .9, an); out.append(b)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=24); e = bpy.context.object
    for c in e.users_collection:
        c.objects.unlink(e)
    col.objects.link(e); e.name = "worlds_eye"; e.scale = (.150, .150, .066); e.location = (0, 0, 0); e.data.materials.append(warm("worlds_amber", (.52, .19, .008), (1, .30, .006), .14)); e.data.polygons.foreach_set("use_smooth", np.ones(len(e.data.polygons), bool))
    b = bpy.data.objects.new("worlds_seat", e.data); col.objects.link(b); b.scale = (.235, .235, .030); b.location = (0, 0, -.012); out.append(b)      # no gap between the stamens shows what is behind the flower
    for q in out + [e]:
        q.location.z += .09
    return out + [e]


class Flower:
    pass


BUMP = {(0, 13): .20, (0, 1): .12}                                                   # ring, petal -> more tilt only while it opens (0 before and after): keeps it from poking through its neighbour on the way (islands.py finds such places)
EASE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ease.json"))) if os.environ.get("PETALS", "2") == "2" else {}      # "ring_petal" -> narrower (part), more tilt, more turn while it comes down (bloom.slip), so that it slips past its neighbours instead of going through them (found by fit.py, checked by pierce.py). Takes the place of BUMP
FIX = {(0, 13): (-.05, .03), (1, 6): (.05, .03)}            # ring, petal -> more tilt, more roll: two that stood in their neighbours


def petal_list():
    """Every petal's place and little differences. Each petal lies over the next one, like a windmill. jit: turn, tilt, size, roll."""
    r = np.random.default_rng(3); out = []
    for j in range(RINGS):
        for i in range(N):
            fr = i % 2 == 0; va = i if i < len(LATE) else int(r.integers(0, len(LATE)))
            out.append(dict(ring=j, i=i, var=va, front=fr, jit=(r.normal(0, .022), (TILT if fr else -TILT) + r.normal(0, .010), r.normal(1, .055) * (.96 if fr else 1.05), r.normal(ROLL, .02)), lay=bloom.layer(i) if j < 6 else 1))
    for (j, i), (tilt, roll) in FIX.items():
        q = out[j * N + i]; c = q["jit"]; q["jit"] = (c[0], c[1] + tilt, c[2], c[3] + roll)
    return out


def build(q="final", windows=True, rings=RINGS, pictures=None):
    """The flower stands at the origin of place 0 and looks towards -y. windows=False, rings=6: as `time` needs it, before the first petal clears."""
    S = Flower(); S.col = col = wkit.collection("worlds_flower"); S.root = bpy.data.objects.new("worlds_flower", None); col.objects.link(S.root); S.root.rotation_euler = (math.pi / 2, 0, 0)       # its own z (towards us) becomes -y
    tm, dm = tissue(windows, pictures), dew(); S.meshes, S.petals = {}, []
    r = np.random.default_rng(3); plan = petal_list()
    for j in range(rings):
        for i in range(N):
            p = plan[j * N + i]; k = (j, p["lay"], p["var"])      # petals that are always equally far open share one shape
            if k not in S.meshes:
                o = build_mesh(f"worlds_ring{j}_{p['lay']}{p['var']}", 4 * j + p["var"], lay=p["lay"]); o.data.materials.append(tm); o.data.materials.append(dm); S.meshes[k] = o.data
            else:
                o = bpy.data.objects.new("x", S.meshes[k])
            o.name = f"worlds_p{j}_{i}"; col.objects.link(o); o.parent = S.root
            dress(o, RINGTINT[j], r.uniform(-.02, .06), r); o["w_c"] = [0., 0., 0.]; o["p_rose"] = 1.0; o["glow"] = 0.0; o["shine"] = 0.0; o["w_p"] = [0., 1., 0.]; o["w_q"] = [0., 1., 0.]; o["w_t"] = [0., 0., 0.]
            p.update(ob=o, wide=float(o["p_misc"][0])); S.petals.append(p)
    S.flesh = []; e, a = np.meshgrid(np.linspace(0, 1, 14), np.linspace(0, 2 * math.pi, 49)[:-1], indexing="ij"); V = np.stack([e * np.cos(a), e * np.sin(a), np.sqrt(np.clip(1 - e ** 4, 0, 1))], -1).reshape(-1, 3); k = np.arange(14 * 48).reshape(14, 48); k = np.concatenate([k, k[:, :1]], 1); Fc = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("worlds_flesh"); me.from_pydata(V.tolist(), [], Fc.tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(Fc), bool)); g = wkit.surface("worlds_flesh", (.96, .60, .30), .5, Sheen_Weight=.3)[0]; me.materials.append(g)
    for j in range(min(rings, 7)):
        o = bpy.data.objects.new(f"worlds_flesh{j}", me); col.objects.link(o); o.parent = S.root; S.flesh.append(o)
    S.heart = heart(col)
    S.seat = bpy.data.objects.new("worlds_seat0", None); col.objects.link(S.seat); S.seat.parent = S.root      # the golden middle is small in the bud and grows as the petals leave it
    for o in S.heart:
        o.parent = S.seat
    l = bpy.data.lights.new("worlds_heart", "POINT"); l.energy = 26; l.color = (1, .70, .42); l.shadow_soft_size = .10 * UNIT; o = bpy.data.objects.new("worlds_heart", l); col.objects.link(o); o.parent = S.root; o.location = (0, 0, .52); S.lamp = o
    sk, m, nt, c_, em = wkit.sky(0, col, [(-1, (.55, .20, .28)), (-.2, (.9, .48, .36)), (.1, (1.0, .72, .48)), (.5, (.75, .70, .85)), (1, (.45, .55, .9))], .30)
    sk.visible_camera = windows and not pictures; S.air = nt; em.name = "airlight"; S.em = em.name; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.name = "day"; mx.inputs[0].default_value = 1.0; mx.inputs[6].default_value = (.050 / .30, .034 / .30, .072 / .30, 1); nt.links.new(c_, mx.inputs[7]); nt.links.new(mx.outputs[2], em.inputs[0])      # warm air round the flower, only for its light: our eyes see the night sky of `time` behind it. day 0 = the light of that night
    S.suns = [wkit.sun(0, col, -128, 40, 3.6, (1, .90, .76), 5, name="sun"), wkit.sun(0, col, 38, 34, 3.4, (1, .66, .38), 9, name="back")]; S.power = [o.data.energy for o in S.suns]
    return S


def eased(p, t, plain=False):
    """What EASE adds to a petal: turned, tilted, narrower. No change before and after its way down."""
    q = EASE.get(f"{p['ring']}_{p['i']}")
    if not q or plain: return Matrix.Diagonal((1, 1, 1, 1))
    w = bloom.slip(p["ring"], t, p["i"]); return Matrix.Rotation(q[2] * w, 4, "Z") @ Matrix.Rotation(-q[1] * w, 4, "Y") @ Matrix.Diagonal((1, 1 - q[0] * w, 1, 1))


def petal_matrix(p, t, plain=False):
    """Where one petal stands (in the flower's own axes, z towards us) at film time t."""
    j = p["ring"]; a = max(age(j, t), -.5); R = reach(a); ang = 2 * math.pi * (p["i"] + .5 * (j % 2)) / N + turn(t) + p["jit"][0]; k = smooth(0, 3.0, shape_age(j, t, p["i"])) if j < 6 else 1.0
    s = R * clock.lerp(1.0, p["jit"][2], k) * smoother(-.35, 1.1, a); b = clock.lerp(bud_line(p["lay"])[2][0] * s, .175 + .06 * R, bloom.back(j, t) if j < 6 else 1); h = -(DROP if j > 1 else DROP + .06) * R + .07 + (LIFT * R * smooth(.6, 2.2, a) if p.get("front") else 0) - .10 * (1 - smooth(.1, 2.1, a)); h = h * (bloom.back(j, t) if j < 6 else 1)      # shut petals all stand on the foot of the bud
    return Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((b, 0, h)) @ Matrix.Rotation(p["jit"][3] * k, 4, "X") @ Matrix.Rotation(-p["jit"][1] * k - (BUMP[j, p["i"]] * bloom.swing(j, t, p["i"]) if (j, p["i"]) in BUMP and not EASE and not plain else 0.0), 4, "Y") @ eased(p, t, plain) @ Matrix.Diagonal((max(s, 1e-4),) * 3 + (1,))


def flesh(j, t):
    """The firm middle of the flower under ring j, which its petals grow from: (radius, height, where it stands) of a dome. Its top carries the next ring."""
    foot = lambda k: petal_matrix(dict(ring=k, i=0, lay=1, var=0, jit=(0, 0, 1, 0)), t); a = foot(j); r, z = math.hypot(a[0][3], a[1][3]), a[2][3]; top = foot(j + 1)[2][3] if age(j + 1, t) > -.3 and j + 1 < RINGS else z + .05; return r * 1.10 + .012, max(top - z, 0) + .030 + .10 * r, z - .035


def centre(p, t, v=.72, plain=False):
    """The middle of the petal's window in scene numbers."""
    a = max(shape_age(p["ring"], t, p["i"]), 0); q = sheet(np.array([0.0]), np.array([v]), a * LATE[p.get("var", 0)], 4 * p["ring"] + p.get("var", 0), p.get("lay", 1))[0]; return Matrix.Rotation(math.pi / 2, 4, "X") @ petal_matrix(p, t, plain) @ Vector(q)


def rose(p, t):
    """1 = the petal wears the skin of the bud (rings that were in the bud: always, also round their windows), 0 = the colours of its ring."""
    return 1.0 if p["ring"] in bloom.CLEAR else 1 - smooth(.5, 1.9, age(p["ring"], t))


def animate(S, f0, f1, light=True, gain=lambda t: 1.0):
    """gain: all the light of the flower times this (`worlds` begins a little dimmer, see scene.EVEN)."""
    fr = np.arange(f0 - 1, f1 + 2); T = np.minimum(fr / 60, 43.9)      # after we have flown through it stands still (it would grow by a kilometre and shade the other worlds)
    for (j, lay, var), me in S.meshes.items():
        key_shape(me, fr, np.array([shape_age(j, t, lay) for t in T]) * LATE[var])
    G = np.array([bloom.light(t)["glow"] for t in T]); SH = np.array([bloom.light(t)["shine"] for t in T]); LG = np.array([gain(t) for t in T]); G, SH = G * LG, SH * LG; wkit.keys(S.air, f'nodes["{S.em}"].inputs[1].default_value', fr, .30 * LG)
    for p in S.petals:
        o, j, i = p["ob"], p["ring"], p["i"]; M = [petal_matrix(p, t) for t in T]; wkit.keys(o, "location", fr, np.array([m.to_translation() for m in M])); wkit.keys(o, "scale", fr, np.array([m.to_scale() for m in M]))
        e, prev = [], None
        for m in M:
            prev = m.to_euler("XYZ", prev) if prev else m.to_euler("XYZ"); e.append(prev[:])
        wkit.keys(o, "rotation_euler", fr, np.array(e)); wkit.keys(o, '["w_c"]', fr, np.array([centre(p, t) for t in T])); w0 = o["p_misc"]; C = [bloom.cleared(j, i, t) for t in T]
        wide = [clock.lerp(1.12, p["wide"], smoother(0, 1, c) ** .7) if c is not None else p["wide"] + 1.1 * (1 - smooth(.6, 2.2, age(j, t))) ** 1.3 for c, t in zip(C, T)]      # the window opens from the middle of the petal outwards
        wkit.keys(o, '["p_misc"]', fr, np.array([[w, w0[1], 1 - bloom.unfold(j, t, i)] for w, t in zip(wide, T)])); wkit.keys(o, '["p_rose"]', fr, np.array([rose(p, t) for t in T])); wkit.keys(o, '["glow"]', fr, G * (1 + .18 * min(j, 4))); wkit.keys(o, '["shine"]', fr, SH * np.array([smoother(.12, .75, bloom.unfold(j, t, i)) for t in T]))
    for j, o in enumerate(S.flesh):
        q = np.array([flesh(j, t) if age(j, t) > -.3 else (.0001, .0001, 0) for t in T]); wkit.keys(o, "scale", fr, q[:, [0, 0, 1]]); wkit.keys(o, "location", fr, np.stack([0 * q[:, 2], 0 * q[:, 2], q[:, 2]], 1))
    wkit.keys(S.lamp, "location", fr, np.array([[.10 * math.sin(5.1 * t), .10 * math.cos(4.3 * t), .52] for t in T]))      # the light inside wanders a little
    h = np.array([bloom.heart(t) for t in T]); wkit.keys(S.seat, "scale", fr, np.stack([h] * 3, 1))
    Q = [bloom.light(t) for t in T]; wkit.keys(S.lamp.data, "energy", fr, np.array([q["heart"] for q in Q]) * LG * UNIT ** 2); day = np.array([q["day"] for q in Q]); wkit.keys(S.air, 'nodes["day"].inputs[0].default_value', fr, day)
    low = float(os.environ.get("DAY_MIN", 0))      # a lamp that is switched on, however weak, changes how Cycles shares its rays among all lamps: the bud became 2 % lighter from one picture to the next (film 2801/2802). lead/soften.py draws the pictures before that a second time with this (1.1e-5) and passes over
    for o, e in zip(S.suns, S.power):
        wkit.keys(o.data, "energy", fr, np.maximum(day, low) * e * LG)
