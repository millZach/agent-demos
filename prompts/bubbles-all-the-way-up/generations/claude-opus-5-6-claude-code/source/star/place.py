"""The sun, its planets, its bubble (34.0 to 43.0 s). orbits.py says where everything is, light.py how it shines (both pure numbers). Here it becomes nets whose points and colours are written anew for every picture:
  balls   planets and moons: round, opaque, day and night side as the sun really stands
  veils   light without a surface: corona, dust, comets, the traces behind the planets, the far star. It only adds light
  skin, bow, inner   the bubble that the sun has blown: torn skins that shine where we look along them"""
import bpy, os, time
import numpy as np
from kit import material
import path, stage
from world import ROOT
from light import *
import skin
PLACE = "star"; SPP = 96; EXPOSURE = 0.; BOUNCES = 1; KEEP = True
B = 42.                                                                                    # radius of the bubble
CREAM = (.93, .84, .70)                                                                    # mean colour of the giant (look/ring/last/ring_02052.png)

# ---------------------------------------------------------------- small tools
def grid_faces(n, m, off=0, wrap=False):
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing="ij"); k = (j + 1) % m; return (np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4) + off).astype(np.int32)
class Sheet:
    """a mesh with a fixed net whose points and values are written anew for every picture"""
    def __init__(s, name, mat, shapes, attrs):
        s.at, o, F = [], 0, []
        for n, m, w in shapes: F.append(grid_faces(n, m, o, w)); s.at.append((o, n, m)); o += n * m
        F = np.concatenate(F); me = s.me = bpy.data.meshes.new(name); me.vertices.add(o); me.loops.add(len(F) * 4); me.polygons.add(len(F)); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 4, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update()
        s.co = np.zeros((o, 3), np.float32); s.val = {k: np.zeros((o, 4 if v == "FLOAT_COLOR" else 3 if v == "FLOAT_VECTOR" else 1), np.float32) for k, v in attrs.items()}; s.kind = attrs
        for k, v in attrs.items(): me.attributes.new(k, v, "POINT")
        me.materials.append(mat); s.ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(s.ob)
    def put(s, i, P, **val):
        o, n, m = s.at[i]; s.co[o:o + n * m] = np.asarray(P).reshape(-1, 3)
        for k, v in val.items(): v = np.asarray(v); s.val[k][o:o + n * m, :v.shape[-1]] = v.reshape(n * m, -1)
    def hide(s, i): o, n, m = s.at[i]; s.co[o:o + n * m] = SUNP; [v.__setitem__(slice(o, o + n * m), 0) for v in s.val.values()]
    def done(s):
        s.me.vertices.foreach_set("co", s.co.ravel())
        for k, v in s.val.items(): s.me.attributes[k].data.foreach_set({"FLOAT_COLOR": "color", "FLOAT_VECTOR": "vector"}.get(s.kind[k], "value"), v.ravel())
        s.me.update(); s.me.update_tag()
def adding(name, make):
    """light that is added to whatever lies behind it"""
    m, g = material(name); a = g.add("ShaderNodeAddShader"); g.l.new(make(g), a.inputs[0]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), a.inputs[1]); g.out(a.outputs[0]); m.cycles.emission_sampling = "NONE"; return m
def attr(g, name, what="Color"): return g.add("ShaderNodeAttribute", attribute_name=name).outputs[what]
def m_veil(name): return adding(name, lambda g: g.shader("ShaderNodeEmission", Color=attr(g, "col"), Strength=1.))
def m_ball():
    """a round body: day side, soft border, dark night; a few stains. The light comes from the sun as it lies in the picture; its part along our line of sight counts only a quarter, or the far ones would be full discs without a dark side"""
    m, g = material("ball"); n = attr(g, "n0", "Vector"); geo = g.add("ShaderNodeNewGeometry"); e = geo.outputs["Incoming"]; L = g.v("NORMALIZE", g.v("SUBTRACT", tuple(SUNP), geo.outputs["Position"])); al = g.m("MULTIPLY", g.v("DOT_PRODUCT", L, e), -.75); L = g.v("NORMALIZE", g.v("ADD", L, g.v("SCALE", e, scale=al)))
    day = g.m("POWER", g.m("MAXIMUM", g.m("DIVIDE", g.m("ADD", g.v("DOT_PRODUCT", n, L), .12), 1.12), 0.), .85); s, _ = g.noise(g.v("ADD", g.v("MULTIPLY", n, (1., 1., 2.4)), attr(g, "own", "Vector")), 1.6, 4, .55)
    g.out(g.shader("ShaderNodeEmission", Color=attr(g, "col"), Strength=g.m("MULTIPLY", g.m("ADD", day, .012), g.m("ADD", .55, g.m("MULTIPLY", s, .9))))); m.cycles.emission_sampling = "NONE"; return m
def m_sun(st):
    m, g = material("sun"); g.out(g.shader("ShaderNodeEmission", Color=(1., .94, .84), Strength=st.value(g.t, lambda t: 60. * (1 - float(up(np.log10(st.width(t)), 1.15, 1.75)))))); m.cycles.emission_sampling = "NONE"; return m
def points(name, X, mat):
    c = bpy.data.pointclouds.new(name); c.resize(len(X)); c.attributes["position"].data.foreach_set("vector", np.asarray(X, np.float32).ravel()); (c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT")); c.attributes.new("col", "FLOAT_COLOR", "POINT"); c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return c

# ---------------------------------------------------------------- the bubble
def gone(t): return .22 + .86 * float(up(t, 39.25, 41.9)) ** .9                             # what stands below this in `h` is gone: torn from the start, then it goes under piece by piece
def m_skin(st, name, gain, late, R):
    """light of a thin torn skin: the way of our look through it. Long where we see it from the side, short in front; never a hard line, because the skin has a thickness (q)"""
    def make(g):
        geo = g.add("ShaderNodeNewGeometry"); I = geo.outputs["Incoming"]; at = g.v("SCALE", g.v("SUBTRACT", geo.outputs["Position"], tuple(SUNP)), scale=1 / R); far = st.value(g.t, lambda t: float(up(np.log10(st.width(t)), 2.9, 3.6)))
        n1, _ = g.noise(at, 7., 7, .62, .8); n2, _ = g.noise(at, 31., 6, .60, .6); b = g.add("ShaderNodeBump"); g.put(b.inputs["Strength"], .55); g.put(b.inputs["Distance"], .035 * R); g.put(b.inputs["Height"], g.m("ADD", n1, g.m("MULTIPLY", n2, .22)))
        c1, c0 = (g.m("ABSOLUTE", g.v("DOT_PRODUCT", v, I)) for v in (b.outputs["Normal"], attr(g, "n0", "Vector"))); c = g.m("ADD", g.m("MULTIPLY", c1, g.m("SUBTRACT", 1., g.m("MULTIPLY", far, .7))), g.m("MULTIPLY", c0, g.m("MULTIPLY", far, .7)))
        q = attr(g, "q", "Fac"); F = g.m("POWER", g.m("DIVIDE", g.m("SUBTRACT", c, g.m("SQRT", g.m("MAXIMUM", g.m("SUBTRACT", g.m("MULTIPLY", c, c), q), 0.))), g.m("SQRT", q)), 1.45)
        h = g.m("ADD", attr(g, "h", "Fac"), g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", n1, .5), .42), g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), .20))); torn = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHERSTEP"); g.put(torn.inputs[0], g.m("SUBTRACT", h, st.value(g.t, lambda t: gone(t + late)))); torn.inputs[1].default_value, torn.inputs[2].default_value = -.05, .24
        near = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHERSTEP"); g.put(near.inputs[0], g.add("ShaderNodeCameraData").outputs["View Distance"]); near.inputs[1].default_value, near.inputs[2].default_value = 0., 1.15 * R
        k = g.m("MULTIPLY", g.m("MULTIPLY", F, torn.outputs[0]), g.m("MULTIPLY", near.outputs[0], st.value(g.t, gain))); k = g.m("MULTIPLY", k, g.m("EXPONENT", g.m("MULTIPLY", g.m("SUBTRACT", n2, .5), 2.6))); return g.shader("ShaderNodeEmission", Color=attr(g, "col"), Strength=k)
    return adding(name, make)
def bubble(st, bow=0):
    """bow=1 brings back the bow wave in front of the wall. It has the same pressed shape and the same rust on the same side, so it looked like a double exposure of the bubble (38.6 to 39.6 s)"""
    rust, blue = np.array([.62, .29, .165]), np.array([.27, .39, .50]); on = lambda t: float(up(t, 37.4, 38.3)) * (1 - float(up(t, 41.6, 42.6)))
    for name, form, size, k, late, gain in (("skin", "skin", 1., .150, 0., lambda t: on(t) * (1 + .5 * float(up(t, 39.3, 40.6)))), ("lining", "skin", .945, .055, .05, on), ("bow", "bow", 1.40, .085, .55, lambda t: on(t) * float(up(t, 37.8, 38.6)))):
        if name == "bow" and not int(bow): continue
        d, r, q, g_, h, m = skin.get(form)
        if name == "bow": g_ = g_ * up(d @ skin.NOSE + .3 * (h - .5), .05, .85); h = h - .06
        X = SUNP + d * (r * size * B)[..., None]; col = blue * (1 - m[..., None]) + rust * m[..., None]; col = .75 * blue + .25 * col if name == "lining" else col; s_ = Sheet(name, m_skin(st, name, gain, late, B * size), [(*r.shape, True)], {"col": "FLOAT_COLOR", "n0": "FLOAT_VECTOR", "q": "FLOAT", "h": "FLOAT"})
        s_.put(0, X, col=k * g_[..., None] * col, n0=d, q=np.clip(q * (2.2 if name == "lining" else 1.), .012, .4)[..., None], h=h[..., None]); s_.done(); st.me[name] = s_

# ---------------------------------------------------------------- build and move
BODY = P + M; BN, BS = 20, 36; _a, _o = np.linspace(0, np.pi, BN), np.arange(BS) * 2 * np.pi / BS; BALL = np.stack([np.sin(_a)[:, None] * np.cos(_o), np.sin(_a)[:, None] * np.sin(_o), np.repeat(np.cos(_a)[:, None], BS, 1)], -1)
LUMP = 1 + .55 * fbm(BALL * 1.3 + 4, 3, 77, .55)                                             # the comet near us: no ball but a dirty lump
def build(st, **kw):
    t_ = time.time(); me = st.me = {}; sc = st.scene; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1); st.W = st.size[0]
    M4 = np.array(stage.camera_matrix(PLACE, 37.2)); c, A = camera(37.2); assert np.abs(M4[:3, 3] - c).max() < 1e-3 and np.abs(M4[:3, :3] - A).max() < 1e-4, "orbits.camera is not the film's camera"
    me["balls"] = b = Sheet("balls", m_ball(), [(BN, BS, True)] * (len(BODY) + 1), {"col": "FLOAT_COLOR", "n0": "FLOAT_VECTOR", "own": "FLOAT_VECTOR"})
    st.net = dict(haze=0, corona=1, star=2, dust=3); nets = [(97, 97, False), (len(CR), CS, True), (len(HR), HS, True), (len(DR), DS, True)]
    for k in range(len(BODY)): st.net["trace", k] = len(nets); nets.append((NT, NY, False))
    for k in range(len(C)): st.net["dust", k], st.net["gas", k], st.net["head", k] = range(len(nets), len(nets) + 3); nets += [(NA, NB, False), (NG, NW, False), (len(HR), HS, True)]
    me["veils"] = Sheet("veils", m_veil("veils"), nets, {"col": "FLOAT_COLOR"}); st.cor = corona_static(); st.dust = dust_static()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=RS, location=SUNP); o = bpy.context.object; o.data.materials.append(m_sun(st))
    rng = np.random.default_rng(5); n = 1700; a = rng.uniform(0, 2 * np.pi, n); d = 10 ** rng.uniform(-1.9, .45, n); e = rng.normal(0, .10, n) * d; X = (np.cos(a) * d)[:, None] * U + (np.sin(a) * d)[:, None] * V + e[:, None] * N; r = .0007 * d * np.exp(rng.normal(0, .6, n))          # near grains: the same number at every size, so that some pass us all the time
    n2_ = 24000; a2 = rng.uniform(0, 2 * np.pi, n2_); r2 = 8.6 + rng.normal(0, .9, n2_); st.belt = (a2, r2, rng.normal(0, .05, n2_) * r2); st.gr = np.r_[r, .0011 * np.exp(rng.normal(0, .6, n2_))]; st.near = X; st.kb = np.exp(rng.normal(0, .5, n + n2_)); me["grains"] = points("grains", np.r_[X, np.zeros((n2_, 3))], m_veil("grains"))
    if st.t1 > 37.4: bubble(st, kw.get("bow", 0))
    sc.cycles.use_denoising = False
    print(f"star: scene in {time.time() - t_:.1f} s", flush=True)

def update(st, f):
    t = st.time(f); me = st.me; cam, A = camera(t); px = lambda X: np.maximum(-((np.asarray(X) - cam) @ A)[..., 2], 1e-6) * 36 / path.lens(t) / st.W; w = st.width(t); lw = float(np.log10(w)); W_ = float(px(SUNP)) * st.W; v, net = me["veils"], st.net; back = A[:, 2]
    # ---- planets and moons: a small round body and its trace
    balls = me["balls"]
    for k, p in enumerate(BODY):
        moon_ = k >= len(P); R0 = p["R"] * (RG if moon_ else 1); q = moon(k - len(P), t) if moon_ else planet(k, t); see = float(px(q[0])) * st.W; far = 1 - float(up(lw, 1.45, 1.9)); col = np.asarray(CREAM if p.get("n") == "giant" else p["c"], float)
        if moon_: R = max(R0, .00055 * see) * float(up(t, 34.0, 34.5)) * (1 - float(up(t, 36.3, 36.62))); kb = 1.25; far = 1 - float(up(t, 36.3, 36.62))
        else: R = max(R0 if p.get("n") == "giant" else .75 * R0, .0024 * see * (p["R"] / .0072) ** .45 * (1 - .60 * float(up(lw, 1.05, 1.6)))) * far * (float(up(t, 36.33, 36.52)) if p.get("n") == "giant" else 1.); kb = 1.35 * max(float(np.linalg.norm(q[0] - SUNP)) / S, .35) ** -.40
        if R < 1e-6: balls.hide(k); v.hide(net["trace", k]); continue
        a_, b_ = (project(moon(k - len(P), t + d) if moon_ else planet(k, t + d), t + d, 1., .5625) for d in (-.004, .004)); far *= 1 - .85 * float(up(np.hypot(a_[0][0] - b_[0][0], a_[1][0] - b_[1][0]) / .008, .45, .85))          # what rushes past the edge of the picture is only a smear: dimmer
        Q, T, L = smear(lambda x: moon(k - len(P), x), t, R, NT, 7., EXPO)[:3] if moon_ else arc(k, t, R, NT); balls.put(k, q[0] + R * BALL, col=np.broadcast_to(col * kb * min(1., .4 + far), BALL.shape), n0=BALL, own=np.broadcast_to([k * 3.7, k * 1.3, 0], BALL.shape)); Q, c = trace(Q, T, L, col, R, cam, px); v.put(net["trace", k], Q, col=c * .62 * kb * far * ((1 - float(up(2 * R / see * 1920, 4., 9.))) if moon_ else 1.))          # a moon that is still a ball of more than nine pixels has no trace yet: the zoom drags the ball one way and the orbit the trace another way, which looked like a hammer
    # ---- the sun: haze that its light makes on the whole way to us (so nothing jumps when it comes from behind us), corona, and from afar only a star
    warm = np.array([1., .82, .60]); near = float(up(t, 34.9, 36.35)) * (1 - .86 * float(up(t, 36.3, 36.95))); soft = max(.32, .07 * w); d0 = .5 * st.dist(t); hw = d0 * 18 / path.lens(t) * 1.03; gx, gy = np.meshgrid(np.linspace(-hw, hw, 97), np.linspace(-hw, hw, 97) * st.size[1] / st.W, indexing="ij"); G_ = cam - back * d0 + gx[..., None] * A[:, 0] + gy[..., None] * A[:, 1]
    di = unit(G_ - cam); z = ((SUNP - cam) * di).sum(-1); h = np.sqrt(np.maximum(((SUNP - cam) ** 2).sum() - z * z, 1e-9)); F = (.5 + np.arctan2(z, h) / np.pi) ** 1.5; v.put(net["haze"], G_, col=(near * .0060 * (h * h + soft ** 2) ** -.875 * F * (1 - up(h, 1.2, 3.4 + .1 * w)))[..., None] * warm)
    b_ = back; u_ = unit(N - (N @ b_) * b_); ax = np.stack([np.cross(u_, b_), u_, b_], 1); cor = corona(st.cor, t) * (1 - float(up(lw, 1.2, 1.7))); v.put(net["corona"], round_net(SUNP, ax, CR * RS, CS), col=cor[..., None] * np.array([1., .93, .84]))
    p_ = st.W / 2560; one = W_ / st.W; r_ = HR * 70 * p_; far = float(up(lw, 1.15, 1.75)); Dc = path.distance("cloud", max(t, 37.7)); pw = 90 * (8 / (Dc + 3)) ** 1.3; cap = 40 + 110 * float(up(t, 38.35, 39.05)); s0 = max(.80 * p_, .42); prof = min(pw, 40.) * .64 * p_ * p_ / s0 ** 2 * np.exp(-.5 * (r_ / s0) ** 2) + pw * cap / (pw ** 4 + cap ** 4) ** .25 * .021 * (1 + (r_ / (5.5 * p_)) ** 2) ** -1.5 * (1 - HR ** 2) ** 2;          # the core stays small; the wings grow while planets and dust shrink into the point, so that among the stars of the cloud ours is the one we find in its bubble
    v.put(net["star"], round_net(SUNP + back * 1.2 * RS, A, r_ * one, HS), col=np.repeat((far * prof)[:, None], HS, 1)[..., None] * np.array([1., .86, .64]))
    # ---- the sheet of dust
    X, b = dust(*st.dust, t, cam); b = .055 * b * float(up(t, 34.9, 36.3)) * (1 - .85 * float(up(lw, 1.3, 2.3))); v.put(net["dust"], X, col=(b / (1 + b / .9))[..., None] * (np.array([1., .85, .66]) + up(DR, .6, 6.)[:, None, None] * np.array([-.06, .02, .08])))
    # ---- comets
    for k, c in enumerate(C):
        first = "c" in c; on = float((up(t, 35.35, 35.7) if first else up(t, 35.8, 36.3)) * (1 - up(lw, 1.45, 1.95))) * c["k"] * (1 - .55 * float(up(t, 37.1, 37.7)) if first else 1.); q, b, r0 = dust_tail(k, t, cam); b = .0085 * on * b * (1 - .45 * float(up(.0040 / (max(1., 2.2 * p_) * float(px(q[0, 0]))), .6, 3.))); v.put(net["dust", k], q, col=(b / (1 + b / .60))[..., None] * np.array([1., .88, .66]))
        g, i, _ = gas_tail(k, t, cam, px); v.put(net["gas", k], g, col=(.115 * c.get("g", 1.) * on * min(r0 ** -.8, 2.5) * (1 - float(up(t, 37.1, 37.75))) * i)[..., None] * np.array([.60, .76, .95]))
        P0, v0, _ = comet(k, ctau(k, t)); h = SUNP + S * P0; one_ = float(px(h)); thin = max(1., 2.2 * p_) * one_; close = float(up(.0040 / thin, .6, 3.)); r1 = max(thin, .0040); Rk = max(.075 * float(np.clip(r0, .4, 1.6)), 30 * p_ * one_); x = HR * Rk                  # near us: mist round a lump; far away: a soft point
        I = on * min(r0 ** -.8, 2.5) * (.50 * (r1 / (x + r1)) ** 1.45 * (1 - HR) ** 2 + .55 * (1 - close) * np.exp(-.5 * (x / r1) ** 2)); s2 = (SUNP - h) @ A[:, :2]; ph = np.arange(HS) * 2 * np.pi / HS; side = 1 + .35 * np.cos(ph - np.arctan2(s2[1], s2[0])) * up(HR, 0, .1)[:, None]; v.put(net["head", k], round_net(h, A, x, HS), col=(I[:, None] * side)[..., None] * np.array([.93, .96, .90]))
        if first: R = .0021 * float(up(t, 35.3, 35.4) * (1 - up(t, 36.2, 36.6))); i = len(BODY); (balls.put(i, h + R * LUMP[..., None] * BALL * np.array([1.25, .9, .8]), col=np.broadcast_to(np.array([.40, .35, .29]) * 1.3, BALL.shape), n0=BALL, own=np.broadcast_to([.7, 9.1, 0], BALL.shape)) if R > 1e-5 else balls.hide(i))
    balls.done()
    v.done()
    # ---- grains
    a2, r2, z2 = st.belt; a = a2 + tau(t) * r2 ** -1.5; X = np.r_[st.near, SUNP + S * ((np.cos(a) * r2)[:, None] * U + (np.sin(a) * r2)[:, None] * V + z2[:, None] * N)]; s_ = px(X); r = np.maximum(st.gr, .62 * s_); cover = (st.gr / r) ** 2 / (1 + (r / (2.2 * p_ * s_ + .6 * s_)) ** 4); l = X - SUNP; rs = np.linalg.norm(l, axis=1); ph_ = phase((unit(l) * unit(cam - X)).sum(1)); n = len(st.near); b = 1.7 * ph_ * np.maximum(rs, .3) ** -.7 * cover * st.kb * float(up(t, 34.9, 36.35)); b[:n] *= (1 - up(t, 36.3, 36.9)) * (cover[:n] > .02); b[n:] *= up(t, 36.8, 37.4)
    c = me["grains"]; c.attributes["position"].data.foreach_set("vector", X.astype(np.float32).ravel()); c.attributes["radius"].data.foreach_set("value", (r * (b > 1e-4)).astype(np.float32)); c.attributes["col"].data.foreach_set("color", np.c_[b[:, None] * np.array([1., .90, .76]), np.ones(len(b))].astype(np.float32).ravel()); c.update_tag()
