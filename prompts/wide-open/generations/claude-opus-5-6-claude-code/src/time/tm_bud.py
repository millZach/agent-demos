"""40.0 to 41.8: the lotus bud on the vine. Since 22 December, 21:45 it IS the flower of worlds (worlds/flower.py), still shut, K times as large: it comes loose at 2433, opens ring after ring and turns to us, we never touch it.
`worlds` goes on at own frame 2508 (bloom.JOIN) with the very same flower, lamps, sky and eyes. When and where everything happens: worlds/bloom.py. Here: stalk, green cup and sepals round it, and its windows as pictures (worlds/panorama.py), because the worlds themselves are not loaded here.
The old bud (own petals, we flew into it): old/time_2142/tm_bud.py."""
import json, math, os, sys
import numpy as np
import bpy
from mathutils import Matrix
import look, clock, tm_path
from tm_nodes import *
from tm_path import bloom

BASE, AX = bloom.BASE, bloom.AX0
BALL = (2356, 2400)         # own frames in which the ball of warm air closes round us


def closing(o, a, b):
    """The ball of warm air round the flower of worlds has, until the flower opens, the same colour as the light of our sky, but leaves and petals come out 1 to 3 steps of 255 darker inside it (light is lost at the last bounce). As one piece it would make a jump where it is loaded, so its faces come one after the other, by the time. At the join it is whole, as in `worlds`."""
    me = o.data; n = len(me.polygons); c = np.empty(n * 3, np.float32); me.polygons.foreach_get("center", c); c = c.reshape(-1, 3); c = c / np.linalg.norm(c, axis=1)[:, None]; V, U = 32, 64
    row = np.clip(np.arccos(np.clip(c[:, 2], -1, 1)) / math.pi * V, 0, V - 1).astype(int); col_ = (np.arctan2(c[:, 1], c[:, 0]) / (2 * math.pi) % 1 * U).astype(int) % U      # chosen by where a face lies: Blender numbers them differently in every run
    if "late" not in me.attributes: me.attributes.new("late", "FLOAT", "FACE").data.foreach_set("value", ((np.random.default_rng(3).permutation(U * V)[row * U + col_] + .5) / (U * V)).astype(np.float32))

    def f(g, geo):
        d = g.node("GeometryNodeDeleteGeometry"); d.domain = "FACE"; g.put(d.inputs["Geometry"], geo); g.put(d.inputs["Selection"], g.math("GREATER_THAN", g.named("late"), g.step(a / 60, b / 60, g.time(), 0.0, 1.0, "SMOOTHERSTEP"))); return g.out(d)
    modifier(o, "time_ball", f); o.cycles.use_motion_blur = False


def build(q="final"):
    import tm_vine, lotus, parts
    flower = parts.get("worlds", "flower"); flower._m.UNIT = bloom.K; pic = f"{look.HERE}/tex/worlds/pano.exr"; W = json.load(open(pic[:-4] + ".json")) if os.path.exists(pic) else {}
    if not W: print("MISSING tex/worlds/pano.exr: the first windows stay shut")
    S_ = flower.build(q, windows=bool(W), rings=6, pictures=pic if W else None); root = bpy.data.objects.new("time_bud", None); air = bpy.data.objects.new("time_bud_air", None); foot = bpy.data.objects.new("time_foot", None)
    for o in (root, air, foot): bpy.context.scene.collection.objects.link(o); o.rotation_mode = "QUATERNION"
    for o in S_.col.objects:
        if o.parent is None and o is not S_.root: o.parent = air           # its suns and the warm air round it: turn and drift with it, but do not grow
    S_.root.parent = root
    closing(next(o for o in S_.col.objects if o.name.startswith("worlds0_sky")), *BALL)
    for p in S_.petals:
        w = W.get(f"{p['ring']}_{p['i']}")
        if w:
            for k, v in w.items(): p["ob"][k] = v
    # its stalk, a branch of the vine, and small green sepals
    ax = tm_vine.axis(tm_path.BUD[2] - 14.0)[0]; d0 = np.array([BASE[0] - ax[0], BASE[1] - ax[1], 0]); d0 /= np.linalg.norm(d0); A = ax + d0 * 6.5 + [0, 0, 2]; s = np.linspace(0, 1, 60)[:, None]; B, C, D = A + d0 * 6 + [0, 0, 3.0], BASE - AX * 6.5, BASE - AX * .9; line = (1 - s) ** 3 * A + 3 * s * (1 - s) ** 2 * B + 3 * s * s * (1 - s) * C + s ** 3 * D
    def green(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); n = g.noise(co, 3.0, 6); h = g.attr("h"); rd = g.attr("ridge"); li = g.attr("light", "OBJECT"); d = h - li; w = g.math("EXPONENT", d * d * -.02) * 1.6 + g.step(2.0, -6.0, d) * .5; tp = g.attr("tip"); c = g.ramp(n * .45 + tp * .75, [(.20, (.11, .27, .03)), (.50, (.22, .46, .05)), (.80, (.40, .60, .12)), (.99, (.78, .46, .28))])
        s_ = principled(g, Base_Color=c, Roughness=.5, Normal=g.bump(n + rd * .12, .22, .03)); s_ = mixs(g, .3, s_, transl(g, g.mix(1.0, c, (1.8, 1.5, .8), "MULTIPLY"))); return add(g, s_, emit(g, (1.0, .58, .18), w * g.step(.0, -.9, rd) * 1.6))
    gm = material("time_budgreen", green); h = tm_path.BUD[2] - 14 + 14 * s[:, 0]; st = tm_vine.rope(line, np.interp(s[:, 0], [0, .5, .9, .965, 1], [1.0, .55, .42, .56, .50]), "time_budstalk", gm, m=28, h=h); st.data.attributes.new("tip", "FLOAT", "POINT").data.foreach_set("value", np.repeat(s[:, 0] * .4, 28).astype(np.float32))
    # the stalk follows the flower: one shape for every way its four points can move (10 m) (it has long finished growing when they do)
    st.shape_key_add(name="Basis"); co = np.empty(len(st.data.vertices) * 3, np.float32); st.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    for n, w in (("a", (1 - s) ** 3), ("b", 3 * s * (1 - s) ** 2), ("c", 3 * s * s * (1 - s)), ("d", s ** 3)):
        for k in range(3): v = co.copy(); v[:, k] += 10 * np.repeat(w[:, 0], 28); x = st.shape_key_add(name=f"{n}{k}"); x.slider_min, x.slider_max = -10, 10; x.data.foreach_set("co", v.ravel())
    st.modifiers.new("grow", "NODES").node_group = bpy.data.node_groups["time_grow"]
    E, H = [], []
    for i in range(6):          # every sepal hangs on a hinge at its foot, to bend away under the petals
        e = skin(f"time_sepal{i}", lambda op, b=i: lotus.sepal(i=b, op=op), gm); f = 2 * math.pi * (i + .5) / 6; hi = bpy.data.objects.new(f"time_foot_{i}", None); bpy.context.scene.collection.objects.link(hi); hi.parent = foot; hi.location = (.72 * math.cos(f), .72 * math.sin(f), .05); hi.rotation_euler = (0, 0, f); e.parent = hi; e.matrix_parent_inverse = (Matrix.Translation(hi.location) @ Matrix.Rotation(f, 4, "Z")).inverted(); E.append(e); H.append(hi)
    c = lotus.calyx(.50); nz, nt = c.shape[:2]; cup = obj("time_calyx", mesh("time_calyx", c.reshape(-1, 3), grid_faces(nz, nt, close_v=True)[:, ::-1], gm, {"tip": np.repeat(np.linspace(.4, .2, nz), nt), "h": np.full(nz * nt, tm_path.BUD[2] - 1.0), "ridge": np.tile(np.cos(np.linspace(0, 2 * np.pi, nt, endpoint=False) * 10), nz) * .9})); cup.parent = foot
    return dict(flower=S_, root=root, air=air, foot=foot, stalk=st, sepals=E, hinges=H, cup=cup, A=A, B=B, C=C, D=D)


def skin(name, fn, mat, fl=None, thick=0.0):
    """One petal: fn(op) gives (points nv x nu, u, q). Closed is the resting shape, a shape key 'open' leads to the open one (everything in between is a straight line). With their petals' measures (uv, edge, wet), so that their tissue fits."""
    P, U, Q = fn(0.0); nv, nu = U.shape; f = grid_faces(nv, nu); u, q = U.ravel(), Q.ravel(); w = np.sqrt(np.clip(1 - q ** 5.5, 0, 1)); edge = np.minimum((1 - np.abs(u)) * w, (1 - q) * 2.4); me = mesh(name, P.reshape(-1, 3), f, mat, {"edge": edge, "wet": 0 * u, "tip": .2 + .7 * q, "h": 0 * u + tm_path.BUD[2], "ridge": np.cos(u * 14.0) * .30})
    l = me.uv_layers.new(name="uv"); l.uv.foreach_set("vector", np.stack([u * .5 + .5, q], 1)[f.ravel()].astype(np.float32).ravel()); o = obj(name, me); o.shape_key_add(name="Basis"); k = o.shape_key_add(name="open"); k.data.foreach_set("co", fn(1.0)[0].astype(np.float32).ravel()); return o


BORN = 39.68                # s: the shoot that carries it has grown so far (tm_vine.GROW)


def animate(h, f0, f1):
    import tm_vine, parts
    if not h: return
    flower = parts.get("worlds", "flower")
    F = np.arange(f0 - 1, f1 + 2); T = F / 60; li = np.array([tm_vine.at(tm_vine.LIGHT, t) for t in T]); big = np.array([.001 + .999 * clock.smoother(BORN, BORN + .95, t) for t in T])        # it swells at the end of its shoot, just after that has grown
    flower.animate(h["flower"], f0, f1); look.keys(h["flower"].lamp.data, "energy", f0 - 1, [bloom.light(t)["heart"] * bloom.K ** 2 * (b - .001) / .999 for t, b in zip(T, big)])      # the lamp inside grows with the bud: before that it would shine on the tower
    FR = [bloom.frame(t) for t in T]; Q, G = [], []; quat = lambda M, L: (lambda q: L.append(-q if L and L[-1].dot(q) < 0 else q))(Matrix(np.asarray(M).tolist()).to_quaternion())
    for R, o in FR: quat(R, Q); quat(np.stack([-R[:, 2], R[:, 0], -R[:, 1]], 1), G)
    tw, e = [], None
    for R, _ in FR: m = Matrix(np.asarray(R).T.tolist()); e = m.to_euler("XYZ", e) if e else m.to_euler("XYZ"); tw.append(e[:])
    for p in h["flower"].petals: look.keys(p["ob"], '["w_t"]', f0 - 1, np.array(tw))      # its windows must know how the flower stands
    O = np.array([o for _, o in FR]); ax = np.array([-R[:, 1] for R, _ in FR]); low = np.array([float(flower.petal_matrix(dict(ring=0, i=0, lay=0, var=0, jit=(0, 0, 1, 0)), t)[2][3]) * bloom.K for t in T]); down = O + ax * low[:, None]      # the foot goes back with the outer ring
    for k, loc, q, size in (("root", O, Q, bloom.K * big), ("air", O, Q, 1 + 0 * big), ("foot", down, G, big * np.array([1 - .35 * clock.smooth(2450 / 60, 2480 / 60, t) for t in T]))): look.keys(h[k], "location", f0 - 1, loc); look.keys(h[k], "rotation_quaternion", f0 - 1, [tuple(x) for x in q]); look.keys(h[k], "scale", f0 - 1, np.stack([size] * 3, 1))
    dC, dD = down - ax * 6.5 - h["C"], down - ax * .9 - h["D"]
    w = np.array([clock.smoother(2438 / 60, 2486 / 60, t) for t in T])[:, None]; dA, dB = w * (O + [0, 9, -34] - h["A"]), w * (O + [0, 8, -13] - h["B"])      # its lower end leaves the tower while that slides out of the picture: from then on it comes up from below, behind the flower
    for k in range(3):
        for n, v in (("a", dA), ("b", dB), ("c", dC), ("d", dD)):
            look.keys(h["stalk"].data.shape_keys, f'key_blocks["{n}{k}"].value', f0 - 1, v[:, k] / 10)
    op = [.05 + .95 * clock.smoother(2430 / 60, 2470 / 60, t) for t in T]; bend = np.array([math.radians(74) * clock.smoother(2438 / 60, 2486 / 60, t) for t in T])
    for o, x in zip(h["sepals"], h["hinges"]): look.keys(o.data.shape_keys, 'key_blocks["open"].value', f0 - 1, op); look.keys(x, "rotation_euler", f0 - 1, np.stack([0 * bend, bend, 0 * bend + x.rotation_euler[2]], 1))
    for o in [h["stalk"], h["cup"]] + h["sepals"]: look.keys(o, '["light"]', f0 - 1, li)
