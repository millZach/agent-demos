"""The climb, 20.6 to 27.5 s: rings of dyed pattern that run outward from the smoke hole over thatch, rafters and down the posts, one on every beat; colours that step on
with each bar; every blade its own tone, so that the eye sees the wheel turn. One node group, laid over whatever colours the material has by then (air's iris too).
Only the base colour is changed: dyed fibre, no light of its own."""
import math
import bpy
import numpy as np
import look
from nodes import Graph, S

BEAT = 60 / 137; N = 28; D = 2 * math.pi / N; R0, Z0, R1, Z1 = .75, 8.4, 8.2, 2.2; B = math.atan2(Z0 - Z1, R1 - R0); CB, SB = math.cos(B), math.sin(B); HZ = Z0 - (6.8 - R0) / CB * SB
MATS = {"maloca_leaf": 0.0, "maloca_cord": .3, "maloca_rafter": 1.0, "maloca_post": .5, "maloca_vine_bark": .5}
FIRST = 47                                              # the first ring leaves the hole on this beat (20.58 s)
TONE = [.95, -.35, .20, -.90, .45, -.10, -.65, .30, 1.0, -.55, .05, -.25, .70, -1.0, -.70, .15, .55, -.40, .85, .0, -.80, .35, -.15, .60, -.95, .25, -.50, .10]


KEEP = 0.0                                              # how much of the running pattern stays on the opened roof


def _s(a, b, t):
    x = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def count(t):
    """Rings that have left the hole: one a beat, from beat 58 (25.4 s) on two a beat, always on the beat."""
    b = np.asarray(t, float) / BEAT; x = np.clip(b - 56, 0, 2); return np.where(b < 56, b, 56 + x + x * x / 4 + 2 * np.maximum(b - 58, 0))


def kick(t):
    x = (np.asarray(t, float) / BEAT) % 1; return _s(0, .12, x) * np.exp(-4 * np.maximum(x - .12, 0)) * (1 - _s(.85, 1, x))


def values(t):
    t = np.asarray(t, float); on = (t > 20) & (t < 45); bar = 4 * BEAT; b1, b2 = 14 * bar, 15 * bar        # 24.53 and 26.28 s
    e = lambda a: 1 - (1 - _s(a, a + 1.1, t)) ** 1.6; op = _s(27.48, 27.88, t); end = _s(28.45, 29.00, t); calm = 1 - op                                # the opened roof keeps all its colours until it leaves the picture
    return dict(count=np.where(on, count(t), 0), wide=.95 - .33 * _s(56 * BEAT, 61 * BEAT, t), ring=on * (1 - (1 - KEEP) * op) * (1 - end), tone=on * _s(20.5, 21.4, t) * (1 - .55 * op),
                rose=5.4 - 3.1 * e(b1) - .9 * e(b2) + .25 * op - .16 * kick(t) * calm, violet=6.0 - 3.5 * e(b2) - .05 * op - .16 * kick(t) * calm, teal=on * op, step=on * _s(b1 - .02, b1 + .25, t) * (1 - .16 * op - .25 * end))


def group():
    t = bpy.data.node_groups.get("maloca_rings")
    if t: return t
    t = bpy.data.node_groups.new("maloca_rings", "ShaderNodeTree"); I = t.interface
    I.new_socket("Base Color", in_out="INPUT", socket_type="NodeSocketColor"); I.new_socket("Wood", in_out="INPUT", socket_type="NodeSocketFloat"); I.new_socket("Base Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    G = Graph.__new__(Graph); G.nt = t; G.x = 0; G._sep = {}; G._attr = {}; i, o = t.nodes.new("NodeGroupInput"), t.nodes.new("NodeGroupOutput"); base, wood = S(G, i.outputs[0]), S(G, i.outputs[1])
    val = {}
    for k in values(0.0): n = G.node("Value"); n.name = k; val[k] = S(G, n.outputs[0])
    prop = lambda n: S(G, G.node("Attribute", attribute_type="OBJECT", attribute_name=n).outputs[2])
    roof, tone = prop("maloca_roof"), prop("maloca_tone"); lx, ly, lz = G.xyz(G.pos("Object")); wx, wy, wz = G.xyz(S(G, G.node("NewGeometry").outputs["Position"])); f = lambda a, b: a + (b - a) * roof           # roof: the blade's own space, so the dye turns and bends with it
    ax, ay, z = f(wx, lx + 6.8), f(wy, ly), f(wz, lz + HZ); r = (ax * ax + ay * ay).sqrt(); s = (r - R0) / CB; path = s + (Z0 - s * SB - z - .25).max(0)                                                       # metres from the rim of the hole, then on down the posts
    q = f(ly.m("ARCTAN2", lx) / math.pi * 1.0, ly.m("ARCTAN2", lx + 6.8) / D)                                                                                                                                      # places round the roof in blades, or round a post
    _, along, idn = G.xyz(G.attr("st")); r1, r2 = (idn * 917.3).frac(), (idn * 331.7).frac(); lum = S(G, G.node("RGBToBW").outputs[0]); G.put(lum.s.node.inputs[0], base); cloud = G.noise(G.vec(q * 2.0, path * 1.3, roof), 1.0, 2, .6)
    rag = (r1 - .5) * .085 + (cloud - .5) * .16                                                                                                                                                                       # each fibre takes the dye a little further or less far
    th = val["count"] - (path + rag) / val["wide"] + tone * .05; n, u = th.floor(), th.frac(); w = (u / .62).min(1.0); kind = (n / 4).frac() * 4; pick = [(1 - (kind - k).abs()).max(0) for k in range(4)]
    a2, a1 = (q * 2).frac() - .5, q.frac() - .5; line = lambda d, wd: d.abs().smooth(wd, wd * 1.7, 1, 0)
    petal = (w * math.pi).sin().max(0) ** .75 * .43 - a2.abs(); P0 = petal.smooth(0, .05) * (1 - petal.smooth(.10, .16) * .8).max(line(a2, .028))                                                                       # petals, hollow, with a rib
    di = a2.abs() * 2 + (w - .5).abs() * 2; P1 = (di * 2.0 + .25).frac().smooth(.42, .54)                                                                                                                              # diamonds in diamonds
    P2 = (w * 2.6 - a2.abs() * 2.2 + 2).frac().smooth(.44, .56)                                                                                                                                                      # teeth of a comb
    dd = (a1 * a1 * 3.2 + (w - .5) * (w - .5)).sqrt(); P3 = (dd * 5.2 + .3).frac().smooth(.45, .57)                           # drops in water
    fig = P0 * pick[0] + P1 * pick[1] + P2 * pick[2] + P3 * pick[3]
    def of(cs):
        c = (0, 0, 0)
        for p, x in zip(pick, cs): c = G.mix(c, x, p)
        return c
    ground = of([(.004, .20, .085), (.46, .018, .12), (.74, .33, .018), (.010, .030, .30)]); ink = of([(.62, .56, .14), (.92, .50, .42), (.34, .020, .035), (.05, .50, .56)])
    fibre = .42 + 1.25 * lum / (lum + .13) + (r2 - .5) * .45; dye = lambda c: S(G, _scale(G, c, fibre))
    wide = (path + rag * 2.4 + tone * .22); rose = _edge(G, wide, val["rose"], .42); vio = _edge(G, wide, val["violet"], .42)
    sea = _edge(G, wide, .62, .30); base = G.mix(base, dye(G.mix((.006, .20, .19), (.02, .38, .30), r1.smooth(.5, .95))), sea * val["teal"] * (.88 - wood * .30))
    c = G.mix(base, dye(G.mix((.60, .030, .17), (.80, .20, .22), r1.smooth(.55, .95))), rose * val["step"] * (.90 - wood * .30)); c = G.mix(c, dye(G.mix((.20, .022, .40), (.40, .06, .44), r1.smooth(.5, .95))), vio * val["step"] * (.90 - wood * .30))
    k = tone * val["tone"] * roof; up, dn = k.max(0), (-k).max(0); c = G.mix(c, G.mul(c, (1.75, 1.55, 1.15)), up); c = G.mix(c, G.mul(c, (.34, .38, .56)), dn)                                                          # every blade its own strength of dye
    there = u.smooth(0, .04) * u.smooth(.50, .90, 1, 0) * (th - FIRST).smooth(0, .02) * val["ring"] * (.94 - wood * .16)
    edge = u.smooth(.03, .06) * u.smooth(.085, .12, 1, 0); col = G.mix(G.mix(ground, ink, fig), (.86, .70, .36), edge * .85); col = G.mix(col, G.mix(col, (.62, .50, .34), .30), wood); c = G.mix(c, dye(col), there)
    G.put(o.inputs[0], c); return t


def _scale(G, c, f):
    n = G.node("VectorMath", operation="SCALE")
    if isinstance(c, S): G.put(n.inputs[0], c)
    else: n.inputs[0].default_value = c
    G.put(n.inputs["Scale"], f); return n.outputs[0]


def _edge(G, x, at, soft):
    return (x - at).smooth(-soft, soft)


def wire():
    """Lays the group over the base colour of my roof and post materials. Call it after air has been there; a second call does nothing."""
    for name, wood in MATS.items():
        m = bpy.data.materials.get(name)
        if not m or m.node_tree.nodes.get("maloca_rings"): continue
        for p in [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]:
            x = m.node_tree.nodes.new("ShaderNodeGroup"); x.name = "maloca_rings"; x.node_tree = group(); x.inputs["Wood"].default_value = wood; b = p.inputs["Base Color"]
            if b.is_linked: m.node_tree.links.new(b.links[0].from_socket, x.inputs[0])
            else: x.inputs[0].default_value = b.default_value
            m.node_tree.links.new(x.outputs[0], b)
    for k in range(N):
        for n in (f"maloca_blade_{k:02d}", f"maloca_slice_{k:02d}"):
            ob = bpy.data.objects.get(n)
            if ob: ob["maloca_roof"] = 1.0; ob["maloca_tone"] = TONE[k]; ob.update_tag()


_seen = []            # every stretch of this run: the dye must be keyed to nothing on the early and late ones as well, or its colours leak there


def animate(f0, f1):
    _seen.append((f0, f1)); there = bpy.data.node_groups.get("maloca_rings"); mine = (f1 + 1) / 60 > 20.4 and (f0 - 1) / 60 < 31
    if not there and not mine: return
    if mine: wire()
    g = group()
    for a, b in ([(f0, f1)] if there else _seen):
        T = np.arange(a - 1, b + 2) / 60
        for k, v in values(T).items(): look.keys(g, f'nodes["{k}"].outputs[0].default_value', a - 1, np.broadcast_to(v, T.shape).astype(float))
