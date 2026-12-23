"""34.9 to 36.6: the butterfly's whole flight at once. Hundreds of open wings along one looping line, like the pages of a book."""
import math, os
import numpy as np
import bpy
import look, tm_path
from tm_nodes import *

N, SPAN, LOOPS = 481, 4.4, 4.6
U0 = .36                     # the line begins here: before that we are still in front of the star-flower, and wings would stand between it and our eyes


CUT = 45.0                   # metres of the looping line that stay; then it swings wide round the tree, dives under it and under us and away: never nearer than 20 m, so nothing sweeps across the picture (before: a last loop 4 to 9 m from us)
AWAY = [(-6.0, -72.6, 7.6), (-12.5, -68.8, 10.2), (-18.5, -63.5, 8.6), (-21.5, -58.0, 3.0), (-20.5, -52.5, -5.0), (-14.5, -46.5, -13.0), (-4.5, -41.0, -16.5), (6.0, -36.0, -14.5), (14.5, -30.5, -8.0)]
SEES = (-1.0, -74.0, 1.0)    # where our eyes are while we see that part: it shows us its blue side


def evenly(p, n):
    c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); return np.stack([np.interp(np.linspace(0, c[-1], n), c, p[:, j]) for j in range(3)], 1), c


def swing(p, n):
    """The line cut after CUT metres, then on through AWAY without a kink. Also: 0 on the old part, 1 on the new one."""
    import tm_tree
    p, c = evenly(p, len(p)); h = p[:int(CUT / c[-1] * (len(p) - 1))]; d = h[-1] - h[-30]; d /= np.linalg.norm(d); K = np.array([h[-1] - d * 3, h[-1], *AWAY]); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1) ** .6)]); t /= t[-1]
    q = np.stack([tm_tree.smoothline(t, K[:, j], np.linspace(0, 1, 600)) for j in range(3)], 1); q = q[np.argmin(np.linalg.norm(q - h[-1], axis=1)) + 1:]; p, c = evenly(np.concatenate([h, q]), n); w = np.clip((np.linspace(0, c[-1], n) - CUT + 6) / 16, 0, 1); return p, (w * w * (3 - 2 * w))[:, None], float(c[-1])


def flight(n=2600):
    """The line it flew: loops round our own way, wide and narrow. Returns points, direction, up (towards us, so that we look at the blue)."""
    # H, tp: where the tree's row began when this line was drawn; what lies beyond is cut off by swing()
    H, tp = np.array([.55, .82]), np.array([[2.6, -72.0, -1.4], [2.4, -71.8, -1.4]]); u = np.linspace(U0, 1, n); y = -109 + 51 * u + 5.0 * np.sin(2 * math.pi * u * 2.3) * (1 - u)
    def middle(y):                  # of the loops: first round our own way, from y = -86 on over to the tree, round its growing crown. So the wings lead our eyes to the tree and never cut across our way
        w = np.clip((y + 86) / 20, 0, 1); w = w * w * (3 - 2 * w); h = np.interp(y, tp[:, 1], H); return .6 + (np.interp(y, tp[:, 1], tp[:, 0]) - .6) * w, .3 + (np.interp(y, tp[:, 1], tp[:, 2]) + .62 * h - .3) * w, w, h
    cx, cz, w, h = middle(y); a = 2 * math.pi * LOOPS * u + 1.4; r = (6.2 + 2.2 * np.sin(2 * math.pi * 1.7 * u + .6)) * (.30 + .70 * np.clip((np.abs(u - .07)) / .10, 0, 1) ** 1.3) * (1 - w) + (3.6 + .50 * h) * w
    p = np.stack([cx + r * np.cos(a), y, cz + .9 * r * np.sin(a)], 1); p, new, length = swing(p, n)
    d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; mx, mz = middle(p[:, 1] - 5.0)[:2]; mid = np.stack([mx, p[:, 1] - 5.0, mz], 1) * (1 - new) + np.array(SEES) * new; up = mid - p; up /= np.linalg.norm(up, axis=1)[:, None]; tilt = .55 * np.sin(np.linspace(0, length / 115.0, n) * 17); side = np.cross(d, up); up = up + side * tilt[:, None]; up -= d * (up * d).sum(1)[:, None]; up /= np.linalg.norm(up, axis=1)[:, None]
    return p.astype(np.float32), d.astype(np.float32), up.astype(np.float32)


# While the heart of the star opens (tm_flower.HOLE) the ribbon opens with it: first one small butterfly in the middle of the light, then its loops widen with the hole until they lie on their line. (film frames from, to; how small at first; the middle, 40 m ahead on the way through the heart)
OPENS = (2106, 2141, .08, (.75, -73.0, 3.2))
LEAVES = (2258, 2329)       # when it has long left the picture, behind and below us, the wings shrink away softly: taken away at once, they would change the light on what we see


def outline(fore):
    """Edge of a wing, in units of the half span. x out, y ahead."""
    if fore: k = [(.02, .02), (.10, .20), (.32, .44), (.62, .62), (.88, .68), (.985, .60), (.97, .44), (.90, .25), (.82, .08), (.70, -.06), (.50, -.10), (.25, -.08), (.06, -.05)]
    else: k = [(.02, .03), (.20, .06), (.46, .04), (.68, -.06), (.78, -.24), (.74, -.44), (.62, -.60), (.44, -.70), (.26, -.70), (.12, -.56), (.05, -.34), (.02, -.14)]
    k = np.array(k); n = len(k); t = np.linspace(0, n, 240, endpoint=False); i = t.astype(int); s = (t - i)[:, None]; P = lambda j: k[(i + j) % n]
    p = .5 * (2 * P(0) + (P(1) - P(-1)) * s + (2 * P(-1) - 5 * P(0) + 4 * P(1) - P(2)) * s**2 + (3 * P(0) - P(-1) - 3 * P(1) + P(2)) * s**3)
    a = np.linspace(0, 1, 240, endpoint=False); p *= 1 + (.012 * np.sin(a * 2 * math.pi * 23))[:, None] * (p[:, :1] > .35); return p


def flared(mat):
    """The butterfly builder's light material, plus our running light: the blue scales flare up as the wave passes."""
    m = mat.copy(); m.name = "time_morpho"; g = G(m.node_tree); out = [n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"][0]; old = out.inputs["Surface"].links[0].from_socket; img = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"][0]
    c, a = S(g, img.outputs["Color"]), S(g, img.outputs["Alpha"]); back = g.out(g.node("ShaderNodeNewGeometry"), "Backfacing"); fl = g.attr("flare", "INSTANCER"); body = g.attr("body"); lw = g.out(g.node("ShaderNodeLayerWeight", .5), "Facing")
    e = emit(g, g.mix(lw, (.015, .20, 1.0), (.10, .10, 1.0)), a * (1.0 - body) * (1.0 - back * .75) * (fl * 1.7 + .10))
    # the dark rim and the brown underside become deep sapphire silk that shines violet at a slant: hundreds of black rims on top of one another were a black wall
    rim = (1.0 - g.clamp(a * 1.4)) * (1.0 - body); lum = g.sep(c)[0]; dark = rim * g.step(.42, .16, lum); co = g.mix(lw, (.012, .045, .26), (.20, .07, .52)); co = g.mix(back * .5, co, (.030, .15, .42)); silk = principled(g, Base_Color=co, Roughness=.36, Sheen_Weight=.5, Specular_IOR_Level=.6); silk = mixs(g, .30, silk, transl(g, (.05, .20, .75))); silk = add(g, silk, emit(g, (.05, .06, .60), (fl * .30 + .035)))
    velvet = add(g, principled(g, Base_Color=g.mix(lw, (.050, .055, .20), (.46, .26, .20)), Roughness=.6, Sheen_Weight=1.0, Sheen_Roughness=.5), emit(g, g.mix(lw, (.06, .10, .60), (1.0, .46, .16)), fl * .22 + .02))       # bodies: hundreds of black ones made a black rope
    g.put(out.inputs["Surface"], add(g, mixs(g, body * .85, mixs(g, dark * .88, old, silk), velvet), e)); m.cycles.emission_sampling = "NONE"; return m


def pieces():
    """Right wing, left wing, body: the light version (1574 points) of butterfly/. Metres, 137 mm across."""
    import parts
    src = parts.get("butterfly")._fetch("butterfly_light"); out = []; m = None; store = col("time_morpho_parts", hidden=True)
    for k in ("wing_R", "wing_L", "body"):
        me = src.objects[f"butterfly_1_{k}"].data.copy(); m = m or flared(me.materials[0]); me.materials.clear(); me.materials.append(m); out.append(obj(f"time_{k}", me, store))
    return out


def points(name, p, attrs):
    me = mesh(name, p, np.zeros((0, 4), int), None, attrs) if False else bpy.data.meshes.new(name); me.vertices.add(len(p)); me.vertices.foreach_set("co", np.asarray(p, np.float32).ravel())
    me.attributes.new("id", "INT", "POINT").data.foreach_set("value", np.arange(len(p), dtype=np.int32))          # a number of its own for every point: its copy keeps it when others are born or go. Without it the blur pairs the wrong copies and drags people, macaws and flowers across the picture
    for k, a in attrs.items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1: me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", a)
        else: me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.ravel())
    return obj(name, me)


def inst(g, geo, src, rot, scale):
    """Copies of one object on points."""
    i = g.node("GeometryNodeObjectInfo", Object=src); i.inputs["As Instance"].default_value = True; n = g.node("GeometryNodeInstanceOnPoints", Points=geo, Instance=g.out(i, "Geometry"), Rotation=rot, Scale=scale); return g.out(n)


def build(q="final"):
    r, l, bd = pieces(); p, d, up = flight(); n = len(p); line = points("time_flight", p, {"dir": d, "up": up}); line.hide_render = True
    s = (np.arange(N) + .5) / N; o = points("time_ribbon", np.zeros((N, 3)), {"s": s, "jit": np.random.default_rng(5).uniform(-1, 1, N)})
    def b(g, geo):
        t = g.time(); s, j = g.named("s"), g.named("jit"); s0 = 44.0 / (N * .2875); e = g.step(35.12, 36.20, t, .006, 1.0, "SMOOTHERSTEP"); u = (s - s0) * e + s0; k = g.clamp(u) * (n - 1.001); i0 = g.math("FLOOR", k); fr = k - i0
        info = g.out(g.node("GeometryNodeObjectInfo", Object=line), "Geometry")
        def at(name, kind="FLOAT_VECTOR"):
            v = g.named(name, kind) if name != "position" else g.out(g.node("GeometryNodeInputPosition")); r_ = []
            for ix in (i0, i0 + 1.0):
                x = g.t.nodes.new("GeometryNodeSampleIndex"); x.data_type = kind; x.domain = "POINT"; g.put(x.inputs["Geometry"], info); g.put([i for i in x.inputs if i.name == "Value" and i.enabled][0], v); g.put(x.inputs["Index"], ix); r_.append(S(g, [o for o in x.outputs if o.enabled][0]))
            return g.vec("ADD", r_[0], g.vec("SCALE", g.vec("SUBTRACT", r_[1], r_[0]), scale=fr))
        pos, dr, u_ = at("position"), at("dir"), at("up")
        beat = (s - s0) * e * (N / 21.0) - t * 1.15; flap = g.sin(beat * 2 * math.pi); bob = g.cos(beat * 2 * math.pi) * -.16; pos = g.vec("ADD", pos, g.vec("SCALE", u_, scale=bob)); wide = g.step(OPENS[0] / 60, OPENS[1] / 60, t, OPENS[2], 1.0, "SMOOTHERSTEP"); pos = g.vec("ADD", OPENS[3], g.vec("SCALE", g.vec("SUBTRACT", pos, OPENS[3]), scale=wide)); geo = g.out(g.node("GeometryNodeSetPosition", Geometry=geo, Position=pos)); base = g.rotate(g.turn(dr, u_), g.euler(g.sin(beat * 2 * math.pi + 1.0) * .10, 0.0, j * .03))
        ang = flap * .74 + .16 + j * .03; sc = g.step(1.0, .925, s, .30, 1.0, "SMOOTHSTEP") * wide * (SPAN / .137); out = []; seen = g.math("GREATER_THAN", t, 35.05) * g.step(LEAVES[0] / 60, LEAVES[1] / 60, t, 1.0, 0.0, "SMOOTHERSTEP")         # `space` shows no butterfly in its last pictures: ours comes when the heart opens
        for src, sg in ((r, -1), (l, 1), (bd, 0)):
            q = geo
            if sg: hinge = g.t.nodes.new("FunctionNodeRotateVector"); g.put(hinge.inputs[0], g.xyz(sc * (-sg * .0026), 0.0, sc * .0012)); g.put(hinge.inputs[1], base); q = g.out(g.node("GeometryNodeSetPosition", Geometry=geo, Offset=S(g, hinge.outputs[0])))
            out.append(inst(g, q, src, base if not sg else g.rotate(base, g.euler(0.0, ang * float(sg), 0.0)), g.xyz(seen * sc, seen * sc, seen * sc)))
        jn = g.t.nodes.new("GeometryNodeJoinGeometry"); [g.t.links.new(x.k, jn.inputs[0]) for x in out]
        w = u * (N / 133.0) - (t - 34.9) * 2.1; w = w - g.math("FLOOR", w); fl = g.math("EXPONENT", (w - .5) * (w - .5) * -70.0) + g.math("EXPONENT", (w - .5) * (w - .5) * -900.0) * .8
        return g.store(S(g, jn.outputs[0]), "flare", fl)
    modifier(o, "time_ribbon", b); return o
