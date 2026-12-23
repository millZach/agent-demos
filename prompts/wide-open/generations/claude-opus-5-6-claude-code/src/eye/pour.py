"""The glide through the gold, 56.94 to 58.58 s: a curtain of honey parts, a wide hall of honey with a heart as big as a sun on our right, two more curtains, then the eye of light opens. Stands at path.OP, we fly along +y."""
import math
import bpy
import numpy as np
import clock, look
from lib import *
import path as way
from path import OP, JUMP2, _c, _g, _W0, _W1, WALL, GO

EYE_AT = _g(56.94 + 1.46 * WALL / GO)[:3]; HEART = np.array([4.0, 17.6, -2.0]); LOC = tuple(OP)
BEATS = [56.058 + clock.MUSIC * k for k in range(-1, 7)]
THIN = (1., .585, .075)


# ------------------------------------------------------------------ materials
def gold(g, k):
    """Honey full of light, by thickness k: 0 a thin skin that blazes yellow, the middle clear amber, 1 a deep fold that glows rose. Nothing in it is dark."""
    return g.ramp(k, [(0, THIN), (.26, (1., .445, .032)), (.50, (1., .285, .020)), (.76, (.90, .165, .040)), (1, (.80, .105, .095))]), g.ramp(k, [(0, .98), (.22, .74), (.45, .50), (.72, .36), (1, .27)])


def rainbow(g, x):
    """The colours of a thin skin of honey, by its thickness x."""
    return g.ramp(g.frac(x), [(0, (1., .30, .10)), (.17, (1., .70, .12)), (.34, (.40, .85, .22)), (.51, (.10, .68, .78)), (.67, (.30, .32, .95)), (.84, (.88, .25, .62)), (1, (1., .30, .10))])


def film(g, k, f, n):
    """Where small rainbows stand: along the edge of a fold, where it is thin and we look along it."""
    return g.map(f, .35, .80) * g.map(g.abs(k - .34), .02, .20, 1, 0) * g.map(n, .44, .60)


def m_honey():
    g = G("eye_honey"); p = g.obj(); th = g.attr("thick"); t = g.value("time", 0.); q = g.xyz(g.attr("sx"), g.attr("sy"), g.attr("sz")); fl = g.noise(q, 1.5, 2, .45, .9); str_ = g.noise(q * g.xyz(2.2, 2.2, .35), 1.6, 2, .5, .6); k = g.clamp(th + (fl - .5) * .45 + (str_ - .5) * .35)
    c, e = gold(g, k); glow = g.value("glow", 1.); nb = g.bump(fl * .7 + str_ * .5, .10, .55); f = g.facing(.5, nb); r = film(g, k, f, g.noise(q, .9, 2, .5, .4)); c = g.mixc(r * .75, c, rainbow(g, k * 2.6 + f * 1.4)); rim = g.map(f, .55, 1.) * .14
    return g.out(g.bsdf(g.hsv(c, .5, 1.05, .34), .08, coat=1., coat_r=.02, spec=.7, normal=nb, emit=c, emit_s=(e + rim) * .95 * glow))


def m_sheet():
    """Free sheets of honey: clear, bent light behind, darker where they are thick."""
    g = G("eye_sheet"); th = g.attr("thick"); q = g.xyz(g.attr("sx"), g.attr("sy"), g.attr("sz")); fl = g.noise(q, 2.2, 2, .5, .8); k = g.clamp(th * .95 + (fl - .5) * .35 + .20); c, e = gold(g, k); n = g.bump(fl, .06, .5); f = g.fresnel(1.45, n)
    fa = g.facing(.5, n); r = film(g, k, fa, g.noise(q, .8, 2, .5, .4)); c = g.mixc(r * .85, c, rainbow(g, k * 3. + fa * 1.8)); clear = g.map(k, .10, .75, .50, .06); return g.out(g.mix(g.min(f, .55), g.mix(clear, g.emission(c, e * .95 + .06), g.refraction(g.mixc(k, (1., .70, .30), (1., .44, .10)), .0, 1.12, n)), g.glossy((1, .90, .72), .02, n)), show_only=True)


def m_drop():
    """Drops like jewels: topaz, amber, garnet rose; a lit heart, a clear rim with a line of rainbow, one small bright window."""
    g = G("eye_drop"); n = g.geo("Normal"); i = g.geo("Incoming"); core = g.dot(n, i); q = g.rand(); c = g.ramp(q, [(0, (1., .44, .045)), (.40, (1., .31, .025)), (.72, (.98, .17, .07)), (1, (.92, .15, .19))], "CONSTANT"); low = g.map(g.dot(n, (0, -.2, -1)), -.4, 1., .35, 1.); edge = g.map(core, .18, .42, 1, 0)
    c = g.mixc(edge * .8, g.mixc(g.map(core, .55, 1.) * low * .55, c, (1., .66, .18)), rainbow(g, core * 3.2 + q)); lamp = g.map(g.dot(n, (-.43, -.64, .64)), .962, .985); return g.out(g.mix(g.fresnel(1.45) * .6, g.mix(.22, g.emission(g.mixc(lamp, c, (1., .93, .74)), low * .42 + .42 + lamp * 1.1), g.refraction((1., .80, .40), 0., 1.42)), g.glossy((1, .93, .80), .015)), show_only=True)


def m_foam():
    """Bubbles: nearly clear, thin rings of opal colour at the edge."""
    g = G("eye_foam"); n = g.geo("Normal"); f = g.facing(.5); lamp = g.map(g.dot(n, (-.43, -.64, .64)), .968, .990) * (1. - g.geo("Backfacing")); c = g.mixc(.30, rainbow(g, f * 2.3 + n.z * .3 + g.rand()), (1., .74, .32)); return g.out(g.mix(g.clamp(g.map(f, .22, 1., .05, .82) + lamp), g.transparent((1, .94, .78)), g.emission(g.mixc(lamp, c, (1., .93, .74)), g.map(f, .2, 1., .5, .95) + lamp)), show_only=True)


def m_heart():
    g = G("eye_heart"); p = g.obj(); th = g.attr("thick"); b = g.value("beat", 0.); f = g.facing(.35); n = g.noise(p, .8, 3, .5, .7); fib = g.noise(g.xyz(g.attr("cu") * 5.4, g.attr("su") * 5.4, g.attr("v") * 2.4), 1.4, 3, .5, .6); k = g.clamp(th * .60 + (n - .5) * .7 + g.map(f, .2, 1., 0, .55) + (fib - .5) * .75)
    c = g.ramp(k, [(0, (1., .64, .13)), (.28, (1., .38, .045)), (.55, (.95, .175, .045)), (.8, (.80, .085, .070)), (1, (.62, .055, .080))]); e = g.ramp(k, [(0, 1.), (.3, .62), (.6, .40), (1, .27)]); return g.out(g.bsdf(g.hsv(c, .5, 1, .5), .16, coat=1., coat_r=.04, normal=g.bump(fib * .8 + n, .09, .7), emit=c, emit_s=e * (.78 + b * .80)))


def m_day():
    """The wall with the eye of light: two lids that part. Its size is keyed frame by frame (eye_size below)."""
    g = G("eye_day"); p = g.obj(); op = g.value("open", 0.); w = g.value("half_width", 1.); up = g.value("half_height", .1); y = p.z / up
    d = g.math("POWER", g.abs(p.x / w), 2.0) + g.math("POWER", g.abs(y * g.map(y, -.05, .05, 1.12, .95)), 1.5) + .04; al = g.map(d, .90, 1.06, 1, 0) * g.map(op, .0, .02); q = g.noise(p, .8, 2, .5, .6)
    rim = g.map(d, 1.0, 2.6, 1, 0) ** 1.4 * g.map(op, .0, .12); c, e = gold(g, g.clamp(.62 - rim * .50 + (q - .5) * .8)); nb = g.bump(q, .3, .5); wall = g.bsdf(g.hsv(c, .5, 1, .45), .10, coat=1., coat_r=.03, normal=nb, emit=c, emit_s=e + rim * .25)
    return g.out(g.mix(al, wall, world7_gold(g)))


def world7_gold(g):
    """What the openings are full of: the liquid gold of world 7, standing still on the camera (lastgold.py)."""
    import lastgold
    return g.emission(S(g, lastgold.inside(g.t), True), 1.)


# ------------------------------------------------------------------ shapes
def along(n, t0=56.7, t1=56.94 + 1.46 * (WALL - .1) / GO):
    """Points spread evenly along the camera's way, with a frame that does not twist."""
    T = np.linspace(t0, t1, 900); P = np.array([_g(t)[:3] for t in T]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); P = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1); tt = np.interp(s, L, T); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); U = np.empty_like(P); u = np.array([1., 0, 0])
    for i in range(n):
        u = u - d[i] * (u @ d[i]); u /= np.linalg.norm(u); U[i] = u
    return P, d, U, np.cross(d, U), s, tt


def smooth1(x, w):
    k = np.hanning(2 * w + 1); k /= k.sum(); y = np.pad(x, [(w, w)] + [(0, 0)] * (x.ndim - 1), mode="edge"); return np.apply_along_axis(lambda c: np.convolve(c, k, "valid"), 0, y)


def build(q="final"):
    col = collection("eye_pour"); Q = np.random.default_rng(8); k = 1. if q == "final" else .6; h = dict(col=col); honey = m_honey(); sheet = m_sheet(); drop = m_drop(); foam = m_foam()
    ns, na = int(1200 * k), int(640 * k); P, D, U, V, s, tt = along(ns); P = smooth1(P, int(16 * k)); D = np.gradient(smooth1(P, int(120 * k)), axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); U = U - D * (U * D).sum(1, keepdims=True); U /= np.linalg.norm(U, axis=1, keepdims=True); V = np.cross(D, U)          # rings that turn more slowly than the way bends: they never cut through each other
    a = np.linspace(0, TAU, na, endpoint=False); A = a[None]; S_ = s[:, None]; yy = GO * (tt - 56.94) / 1.46; wide = 1.55 + 6.2 * ss(3.2, 9.5, yy) * (1 - .20 * ss(20.0, 25.0, yy)); W = wide[:, None]
    # smooth folds that run along with us like a stream (no corkscrew): round thick rims with broad thin valleys between
    tw = A + S_ * .035; ring = np.stack(np.broadcast_arrays(np.cos(tw) * 1.2, np.sin(tw) * 1.2, S_ * .20), -1); n1 = look.noise(ring.reshape(-1, 3) * .9, 1).reshape(ns, na); n2 = look.noise(ring.reshape(-1, 3) * 1.7 + 5, 2).reshape(ns, na)
    c1 = np.exp(2.3 * (np.cos(3 * tw + S_ * .10 + 2.4 * n1) - 1)); c2 = np.exp(2.8 * (np.cos(5 * tw - S_ * .16 + 3.0 * n2 + 1.3 * n1) - 1)); disp = .30 * c1 + .09 * c2 + .16 * n1 + .05 * n2; R = W * (1.16 - disp) ; v = P[:, None] + (U[:, None] * np.cos(A)[..., None] + V[:, None] * np.sin(A)[..., None]) * R[..., None]
    thick = np.clip(.16 + .75 * c1 + .45 * c2 + .30 * n1, 0, 1); far = (W - 1.55) / 6.2; thick = np.clip(thick * (1 - .1 * far) + .28 * far, 0, 1); att = dict(thick=thick.ravel(), sx=ring[..., 0].ravel(), sy=ring[..., 1].ravel(), sz=ring[..., 2].ravel()); mesh("eye_throat", v.reshape(-1, 3), grid_faces(ns, na, wrap_v=True), honey, attrs=att, col=col, loc=LOC)
    # a few long threads of honey that hang through the hall, thick above, thin below, with slow drops on them
    kk = 160; w = np.linspace(0, 1, kk); Ps, Rs = [], []
    for i in range(11):
        y0 = 6.5 + 14.5 * (i + Q.uniform(.2, .8)) / 11; x0 = -Q.uniform(3.2, 6.4) if i % 3 else (Q.uniform(3.4, 5.6) if y0 < 11 else -Q.uniform(4.6, 6.8)); z0 = -2. + 9.5 - 19. * w; r0 = Q.uniform(.05, .11)
        Ps.append(np.stack([x0 + .35 * np.sin(w * 3.1 + i) + .10 * np.sin(w * 9 + 2 * i), y0 + .30 * np.sin(w * 2.6 + 1.7 * i), z0], 1)); Rs.append(r0 * (1.5 - .9 * w) * (1 + sum(Q.uniform(.8, 1.9) * np.exp(-((w - Q.uniform(.15, .85)) / .016) ** 2) for _ in range(3))))
    v, f, *_ = tubes(np.array(Ps), np.array(Rs), 20); mesh("eye_threads", v, f, sheet, attrs=dict(thick=np.full(len(v), .34), sx=v[:, 0] * .3, sy=v[:, 1] * .3, sz=v[:, 2] * .3), col=col, loc=LOC)
    # curtains of honey that part before us, left and right
    h["curtains"] = []; nu, nv = 90, 110
    for i, (yc, lead_, end_) in enumerate(((4.6, .46, .05), (23.2, 1.06, .26), (25.0, 1.00, .22))):          # where it hangs; how long before we are there it begins to part and has parted (s)
        tc = 56.94 + 1.46 * yc / GO; j = int(np.clip(np.searchsorted(tt, tc), 1, ns - 2)); d = D[j]; r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); u_ = np.cross(r, d); w_ = wide[j]; way_t = float(np.interp(tc, _W1, _W0)); lean = Q.uniform(-.30, .30); r, u_ = r * math.cos(lean) + u_ * math.sin(lean), u_ * math.cos(lean) - r * math.sin(lean)
        for sd in (-1, 1):
            uu, vv = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing="ij"); ph = Q.uniform(0, TAU); S2 = []
            for op in (0, 1):
                inner = (-.10 + .10 * np.sin(uu * 2.6 + ph) if op == 0 else .88 + .10 * np.sin(uu * 2.6 + ph) + .08 * uu ** 2) * w_; x = 1.22 * w_ + (inner - 1.22 * w_) * vv; fold = np.sin(vv * (8.5 + 1.5 * np.sin(ph)) + 1.5 * np.sin(uu * 1.7 + ph) + ph); z_ = (.075 + .05 * op) * fold * w_ * ss(0, .2, vv) + .5 * (vv ** 2) * w_ * (.10 - .60 * op) + .12 * w_ * np.sin(uu * 2 + ph); y = uu * np.sqrt(np.clip((1.36 * w_) ** 2 - x ** 2, (.12 * w_) ** 2, None))                # its ends follow the round wall and stay in it
                X = P[j] + sd * r * x[..., None] + u_ * y[..., None] + d * z_[..., None]; e_ = X[:, -1]; tv, tf, *_x = tubes(e_[None], np.full((1, nu), .036 * w_), 16); S2.append(np.concatenate([X.reshape(-1, 3), tv]))
            th = np.concatenate([(.26 + .50 * (.5 - .5 * fold) + .10 * ss(.86, 1, vv)).ravel(), np.full(len(tv), .40)]); q3 = np.concatenate([np.stack([uu * .7 + i * 3, vv * .9, 0 * uu + i * 1.7 + sd], -1).reshape(-1, 3), np.zeros((len(tv), 3)) + [i * 3., 3., i * 1.7]])
            o = mesh(f"eye_curtain_{i}_{sd}", S2[0], np.concatenate([grid_faces(nu, nv), tf + nu * nv]), honey, attrs=dict(thick=th, sx=q3[:, 0], sy=q3[:, 1], sz=q3[:, 2]), col=col, loc=LOC); o.shape_key_add(name="Basis", from_mix=False); kb = o.shape_key_add(name="part", from_mix=False); kb.data.foreach_set("co", S2[1].astype(np.float32).ravel()); h["curtains"].append((o, way_t - lead_, way_t - end_))
    # drops and bubbles that fall with us, a little slower
    vs, fs = ico(4); me = mesh("eye_drop", vs, fs, drop, data=True); fo = mesh("eye_foamball", vs, fs, foam, data=True); h["fly"] = []
    for i in range(int(260 * (.5 + .5 * k))):
        bub = i % 5 < 2; o = bpy.data.objects.new(f"eye_fly_{i}", fo if bub else me); link(o, col); h["fly"].append((o, Q.uniform(56.8, 58.72), Q.uniform(0, TAU), (r_ := float(np.exp(Q.uniform(math.log(.34), math.log(2.8))))), float(np.exp(Q.normal(math.log(.030 if bub else .021), .55))) * (r_ / .55) ** .7, Q.uniform(.45, .8), Q.uniform(-2, 2), Q.uniform(.75, 1.5) if not bub else 1.))
    # the heart
    vs, fs = ico(6 if q == "final" else 5); x, y, z = vs.T; th0 = np.arctan2(y, x); r = 1 + .10 * x + .05 * np.cos(2 * th0 + 1.1 * z) * (1 - z ** 2); n1 = look.noise(vs * 1.3, 4); line = x * .85 + .42 * z - .10 + .10 * np.sin(y * 2.2); groove = np.exp(-(line / .13) ** 2) * ss(.75, .2, z); sw = th0 + z * 1.7; ridges = .5 + .5 * np.sin(sw * 13 + n1 * 2.5); lobes = .16 * bump(z, .72, .30) * np.cos(2 * th0 + .5) ** 2; rad = 3.0 * (r + .06 * n1 - .13 * groove + .014 * ridges + lobes)
    pt = np.stack([x * rad, y * rad * .90, z * rad * np.where(z < 0, 1.42 - .12 * np.abs(z), 1.0)], 1); tip = np.clip(-pt[:, 2] / 4.2, 0, 1.2); pt[:, 0] = pt[:, 0] * (1 - .30 * tip ** 1.5) - 1.1 * tip ** 1.4; pt[:, 1] *= 1 - .28 * tip ** 1.5
    hm = m_heart(); ht = bpy.data.objects.new("eye_heart_beat", None); link(ht, col); ht.location = OP + HEART; ht.rotation_euler = (.12, .22, .5); o = mesh("eye_heart", pt, fs, hm, attrs=dict(thick=np.clip(.42 + .30 * n1 + .22 * ridges - .42 * groove, 0, 1), cu=np.cos(sw), su=np.sin(sw), v=z), col=col); o.parent = ht; h["heart"] = ht
    Ps, Rs = [], []; w = np.linspace(0, 1, 70)
    for x0, y0, r0, dx, dy, up in ((-.55, .1, 1.0, -.9, .6, 5.4), (.75, .35, .82, 1.5, 1.0, 5.0), (1.35, -.75, .62, 2.6, -.8, 3.8), (-1.5, -.6, .60, -2.4, -.9, 3.6)):
        Ps.append(np.stack([x0 + dx * w ** 1.6 + .5 * np.sin(w * 3) * np.sign(dx), y0 + dy * w ** 1.5, 1.4 + up * w ** .95], 1)); Rs.append(r0 * (1.12 - .22 * w + .03 * np.sin(w * 26)))
    v, f, idx, al, ar = tubes(np.array(Ps), np.array(Rs), 56); mesh("eye_heart_pipes", v, f, hm, attrs=dict(thick=.38 + .2 * np.sin(al * 40), cu=np.cos(TAU * ar), su=np.sin(TAU * ar), v=al * 2), col=col).parent = ht
    # branching rivers of light that feed it
    kk = 70; w = np.linspace(0, 1, kk); Ps, Rs = [], []
    for i in range(30):
        root = i % 5; th = .55 + w * Q.uniform(1.0, 1.9); ph = root * TAU / 5 + .6 + (i // 5) * .02 + w ** 1.4 * Q.uniform(-1.1, 1.1) + .10 * np.sin(w * 9 + i); dd = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], 1); near = np.argsort(-(dd @ vs.T), axis=1)[:, :6]; Ps.append(pt[near].mean(1) * 1.008); Rs.append((.085 if i < 5 else .055) * (1 - .88 * w))
    Ps = np.stack([smooth1(p_, 5) for p_ in Ps]); v, f, *_ = tubes(Ps, np.array(Rs), 12); g = G("eye_heartvein"); b = g.value("beat", 0.); mesh("eye_heart_rivers", v, f, g.out(g.bsdf((.9, .42, .05), .12, coat=1., emit=(1., .55, .09), emit_s=.42 + b * .9)), col=col).parent = ht
    # the way out
    n = 200; x = np.linspace(-11, 11, n); X, Zz = np.meshgrid(x, x, indexing="ij"); mesh("eye_way_out", np.stack([X, -.02 * (X ** 2 + Zz ** 2), Zz], -1).reshape(-1, 3), grid_faces(n, n), m_day(), col=col, loc=tuple(OP + _g(56.94 + 1.46 * WALL / GO)[:3]))
    vs, fs = ico(4); g = G("eye_beyond"); m = g.out(world7_gold(g), show_only=True); mesh("eye_beyond", vs * 14, fs[:, ::-1], m, col=col, loc=tuple(OP + np.array([0, WALL + 14.3, 0.])))
    for n_ in ("eye_way_out", "eye_beyond"):                                # behind the gold from frame 3509 on (lastgold.py), and the wall just passes through us: away with it
        for a_ in range(3):
            bpy.data.objects[n_].driver_add("scale", a_).driver.expression = "1 if frame < 3508.5 else 0"
    # a few warm lamps nobody sees: they only draw wet highlights
    for i, (c, a0) in enumerate(((.07, .8), (.17, 2.6), (.27, 4.4), (.36, .4), (.78, 1.6))):
        j = int(c * ns); d = U[j] * math.cos(a0) + V[j] * math.sin(a0); o = area(f"eye_wet_{i}", OP + P[j] + d * .80 * wide[j] ** .6, OP + P[j] - d, .34, 9, (1, .82, .52), col); o.visible_camera = False; o.visible_transmission = False
    for nme, off, pw, sz in (("eye_heart_key", (-5.5, -5.5, 4.0), 420, 1.6), ("eye_heart_rim", (3.0, 6.5, 3.0), 500, 2.0)):
        o = area(nme, OP + HEART + np.array(off), OP + HEART, sz, pw, (1, .74, .40), col); o.visible_camera = o.visible_glossy = o.visible_transmission = False
    return h


def beat(t):
    """Two soft knocks on every beat."""
    b = 0.
    for x in BEATS:
        d = t - x; b = max(b, float(ss(-.07, 0., d)) * math.exp(-max(d, 0) / .11), .55 * float(ss(.09, .15, d)) * math.exp(-max(d - .15, 0) / .10))
    return b


def eye_size(t):
    """Half width and half height of the eye of light in space, and how far the lids are open, so that in the PICTURE it grows evenly: twice as big every 14 frames, seen from about 3462, and just everything at 3508 (1 = half the width of the picture)."""
    f = t * 60; big = 1.5 * 2 ** ((min(f, 3509) - 3508) / 14); lid = float(ss(3454, 3476, f)); c = way.pour(t); m = c["m"]; d = max(.30, float((EYE_AT - (m[:3, 3] - OP)) @ -m[:3, 2])); k = d * math.tan(math.radians(c["hfov"] / 2))
    return big * k, max(.004, .62 * big * lid * k), lid


def _fly(t, tm, a0, r, slow, spin):
    """Where a falling drop is at the time t."""
    q = tm + (t - tm) * slow; p = _c(min(max(q, 56.86), 58.9)); d = _c(q + .02)[:3] - p[:3]; d /= np.linalg.norm(d) + 1e-9; u = np.cross(d, [1., .2, .1]); u /= np.linalg.norm(u); w = np.cross(d, u); a = a0 + spin * (t - tm); return OP + p[:3] + (u * math.cos(a) + w * math.sin(a)) * r


def _along(d):
    """The turn that lays a drop's long axis (z) along the way it moves at this moment. (It was laid once per run, along the way of the whole run, so every run had other drops.) First z to y, the way we all
    fall, then the shortest turn to d. A drop has no head and no tail: an upward d is turned round, so the turn never comes near the place where it would flip."""
    d = np.asarray(d, float); d = d / np.linalg.norm(d); d = d if d[1] >= 0 else -d; w, x, z = np.array([1 + d[1], d[2], -d[0]]) / math.sqrt(2 + 2 * d[1]) * math.sqrt(.5); return w + x, x - w, -z, z


def animate(h, f0, f1):
    fr = range(f0 - 1, f1 + 2); T = [f / 60 for f in fr]; B = [beat(t) for t in T]; M = bpy.data.materials; v = 'nodes["%s"].outputs[0].default_value'
    look.keys(M["eye_heart"].node_tree, v % "beat", f0 - 1, B); look.keys(M["eye_heartvein"].node_tree, v % "beat", f0 - 1, B); look.keys(h["heart"], "scale", f0 - 1, [(1 + .045 * b, 1 + .055 * b, 1 - .03 * b) for b in B])
    E = [eye_size(t) for t in T]; [look.keys(M["eye_day"].node_tree, v % n_, f0 - 1, [e[q_] for e in E]) for q_, n_ in enumerate(("half_width", "half_height", "open"))]
    look.keys(M["eye_honey"].node_tree, v % "glow", f0 - 1, [1. for t in T])
    for o, w0_, w1_ in h["curtains"]:
        look.keys(o.data.shape_keys, 'key_blocks["part"].value', f0 - 1, [float(ss(w0_, w1_, t)) for t in T])
    for o, tm, a0, r, sz, slow, spin, st in h["fly"]:
        L = [_fly(t, tm, a0, r, slow, spin) for t in T]; look.keys(o, "location", f0 - 1, L); o.rotation_mode = "QUATERNION"; look.keys(o, "rotation_quaternion", f0 - 1, [_along(_fly(t + .1, tm, a0, r, slow, spin) - _fly(t - .1, tm, a0, r, slow, spin)) for t in T]); o.scale = (sz / math.sqrt(st), sz / math.sqrt(st), sz * st)
