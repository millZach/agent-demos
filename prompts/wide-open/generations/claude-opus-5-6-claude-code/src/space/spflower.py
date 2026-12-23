"""The star that opens like a flower: petals of thin glowing glass and mother-of-pearl around a tiny sun.

  import spflower
  o = spflower.star_flower(open=0.7, seed=3)                 one flower as an object, size 1 = outer radius of about 1 m when open, faces +z
  spflower.set_open(o, 0.4)                                    0 = a closed bud with light inside, 1 = wide open, up to 1.25 = petals folded back
  spflower.key_open(o, frames, values)                         the same as keyframes (shape keys, so it gives motion blur)
  o = spflower.star_flower(1, 0, detail="hero")              fine version for the one that fills the view
Pure functions of (open, seed). Everything is made here; nothing is loaded."""
import math
import numpy as np
import bpy
import spkit as kit
from spkit import N

STEPS = np.array([0, .12, .25, .38, .5, .62, .75, .88, 1.0, 1.25])
RINGS = [(8, 1.0, 0), (8, .92, .5), (8, .74, .22), (5, .55, .1), (13, .33, .4)]       # petals, length, turn


def _petal(u, v, L, op, ph, r, lay):
    """u along 0..1, v across -1..1 (arrays). Returns x (out), y (across), z (up). op 0..1.25"""
    k = min(op, 1.0); e = k * k * (3 - 2 * k); over = max(0, op - 1) / .25
    base = math.radians(91 - (62 + 14 * r[0] - 34 * lay) * e - 26 * over); curl = math.radians(38 - (72 + 20 * r[1] - 26 * lay) * e - 40 * over)      # closed: upright and curling in. open: flat and curling out
    U = np.linspace(0, 1, 65); th = base + curl * (U ** 1.35 - .28); dx = np.cos(th) / 64; dz = np.sin(th) / 64; X = np.r_[0, np.cumsum(dx[1:])] * L; Z = np.r_[0, np.cumsum(dz[1:])] * L; TH = np.interp(u, U, th)
    x = np.interp(u, U, X); z = np.interp(u, U, Z); grow = .30 + .70 * e ** .8
    w = L * (.285 + .05 * r[2]) * np.sin(np.pi * np.clip(u, 0, 1) ** .74) ** .72 * (1 + .10 * np.sin(u * 7 + ph)) * (.42 + .58 * e); w = np.maximum(w, .012 * L * (1 - u) + .0004)
    cup = L * (.20 - .13 * e) * (v ** 2) * np.sin(np.pi * u) ** .6 + .018 * L * np.sin(v * 5 + u * 9 + ph * 2) * u * np.abs(v) * e + L * .010 * e * np.sin(u * 21 + ph + v * 2) * np.abs(v) ** 3
    rib = -.012 * L * np.exp(-(v * 9) ** 2) * (1 - u)
    n = cup + rib; x = x * grow - np.sin(TH) * n * grow; z = z * grow + np.cos(TH) * n * grow; y = v * w + .05 * L * e * (r[3] - .5) * u * u
    return x, y, z


def _shape(op, seed, nu, nv, rings):
    rng = np.random.default_rng(1000 + seed); P = []; lag = 0
    for i, (n, L, turn) in enumerate(rings):
        lay = i / (len(rings) - 1); L = L * 1.02
        for j in range(n):
            r = rng.random(6); a = 2 * math.pi * ((j + turn) / n + .012 * (r[4] - .5)); o = np.clip((op * (1 + .22 * (1 - lay)) - .22 * (1 - lay) * 0 - .16 * lay - .05 * r[5]) / (1 - .16 * lay - .05 * r[5] * .5), 0, None) if op < 1 else op
            if op < 1: o = min(o, 1.0)
            u, v = np.meshgrid(np.linspace(0, 1, nu) ** .9, np.linspace(-1, 1, nv), indexing="ij"); ll = L * (.93 + .14 * r[4])
            x, y, z = _petal(u, v, ll, o, 6.28 * r[5], r, lay); th = .0045 * ll
            r0 = .035 + .05 * lay * 0; x = x + r0 * (1 - .5 * lay); z = z + .03 * lay
            p = np.stack([x, y, z], -1); du = np.gradient(p, axis=0); dv = np.gradient(p, axis=1); nn = np.cross(du, dv); nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
            edge = np.clip(np.minimum(1 - np.abs(v), (1 - u) * 2) * 6, .12, 1)[..., None]
            q = np.stack([p + nn * th * edge, p - nn * th * edge], 0); c, s = math.cos(a), math.sin(a)
            q = np.stack([q[..., 0] * c - q[..., 1] * s, q[..., 0] * s + q[..., 1] * c, q[..., 2]], -1); P.append(q.reshape(-1, 3))
    return np.concatenate(P)


def _build(seed, nu, nv, rings):
    g = kit.grid(nu, nv); m = nu * nv; i = np.arange(m).reshape(nu, nv); rim = np.concatenate([i[:, 0], i[-1, 1:], i[-2::-1, -1], i[0, -2:0:-1]]); rq = np.stack([rim, np.roll(rim, -1), np.roll(rim, -1) + m, rim + m], -1)
    one = np.concatenate([g, g[:, ::-1] + m, rq]); n = sum(r[0] for r in rings); f = (one[None] + (np.arange(n) * 2 * m)[:, None, None]).reshape(-1, 4)
    u, v = np.meshgrid(np.linspace(0, 1, nu) ** .9, np.linspace(-1, 1, nv), indexing="ij"); U = np.tile(np.r_[u.ravel(), u.ravel()], n); V = np.tile(np.r_[v.ravel(), v.ravel()], n)
    lay = np.concatenate([np.full(r[0] * 2 * m, k / (len(rings) - 1)) for k, r in enumerate(rings)]); rnd = np.repeat(np.random.default_rng(seed + 77).random(n), 2 * m)
    return f, U, V, lay, rnd


def petal_material(name="space petal"):
    def fn(n):
        u, v, lay, rnd, hue = n.attr("pu"), n.attr("pv"), n.attr("lay"), n.attr("prnd"), n.attr("hue"); glow = n.attr("glow"); av = n.math("ABSOLUTE", v)
        co = n.join(n.mul(u, 1.0), n.mul(v, n.add(.35, n.mul(u, .5))), n.mul(rnd, 37.0))
        warp = n.noise(co, 3.0, 3, .5); vein = n.add(n.mul(v, n.add(1.0, n.mul(n.inv(u), 1.6)), 11.0), n.mul(warp, 2.4))
        lines = n.pow(n.math("ABSOLUTE", n.sin(n.mul(vein, 3.1416))), 14.0); lines = n.mul(lines, n.ramp(u, 0, .18), n.ramp(u, 1.0, .72))
        fine = n.noise(n.join(n.mul(u, 6.0), n.mul(v, 44.0), n.mul(rnd, 9.0)), 1.0, 3, .6); mid = n.math("SMOOTH_MIN", n.mul(av, 16.0), 1.0, .3); rib = n.mul(n.inv(mid), n.ramp(u, .95, .3))
        # mother-of-pearl: colour runs with the angle and along the petal
        lw = n("ShaderNodeLayerWeight", .5, out="Facing"); film = n.add(n.add(n.mul(lw, 1.15), n.mul(warp, .55)), n.add(n.mul(u, .35), n.add(n.mul(rnd, .25), hue)))
        pearl = n.cramp(n.math("FRACT", film), [(0, (.98, .42, .44)), (.16, (1.0, .70, .30)), (.33, (.46, .90, .56)), (.5, (.16, .72, .90)), (.67, (.26, .34, 1.0)), (.84, (.86, .28, .82)), (1, (.98, .42, .44))])
        rosy = n.t.nodes.new("ShaderNodeAttribute"); rosy.attribute_type = "OBJECT"; rosy.attribute_name = "rosy"; bud = rosy.outputs["Fac"]; pearl = n.mix(n.mul(bud, .82), pearl, n.mix(n.math("FRACT", n.mul(film, .5)), (1.0, .30, .58), (.52, .34, 1.0)))          # the last flower, still far away and closed (its own number rosy, sppath.last_rosy, 0 for all others): a rose bud with light inside
        near = n.div(1.0, n.add(1.0, n.mul(n.mul(u, u), n.sub(16.0, n.mul(lay, 9.0)))))                     # light of the tiny sun, falling off outwards
        warm = n.mix(n.ramp(u, 0, .55), (1.0, .72, .36), (1.0, .93, .86)); lit = n.mix(.62, warm, pearl, "MULTIPLY")
        inside = n.mul(n.add(.020, n.mul(near, .95)), n.add(n.add(.38, n.mul(fine, .40)), n.mul(lines, 1.5)), n.add(1.0, n.mul(rib, .7)))
        edge = n.pow(n.ramp(av, .80, 1.0), 2.0); inside = n.add(inside, n.mul(n.add(edge, n.pow(n.ramp(u, .93, 1.0), 2.0)), .16))
        e = n.emit(lit, n.mul(inside, glow, n.add(1.0, n.mul(bud, 2.2))))
        nm = n.bump(n.add(n.mul(lines, .8), n.add(fine, n.mul(warp, .6))), .22, .02)
        gl = n("ShaderNodeBsdfGlossy", pearl, .16, Normal=nm); tr = n("ShaderNodeBsdfTranslucent", n.mix(.8, (.8, .8, .8), n.vscale(pearl, .85))); df = n("ShaderNodeBsdfDiffuse", n.mix(.75, (.55, .55, .58), n.vscale(pearl, .6)))
        clear = n.clear(n.mix(.30, (1, 1, 1), pearl)); body = n.shmix(.55, df, tr); fres = n.add(.16, n.mul(n.pow(lw, 2.4), .42))
        solid = n.add(.34, n.add(n.mul(lines, .28), n.add(n.mul(edge, .35), n.mul(n.pow(lw, 1.6), .40)))); solid = n.math("MINIMUM", solid, .97)
        return n.shadd(n.shmix(solid, clear, n.shmix(fres, body, gl)), e)
    return kit.material(name, fn)


def sun_material(name="space tiny sun"):
    def fn(n):
        f = n("ShaderNodeLayerWeight", .5, out="Facing"); k = n.inv(f); g = n.noise(n("ShaderNodeTexCoord", out="Object"), 26.0, 5, .6)
        core = n.mix(n.pow(k, 1.5), (1.0, .46, .13), (1.0, .90, .66)); return n.shmix(n.ramp(k, .02, .45), n.clear(), n.emit(n.mix(n.ramp(n("ShaderNodeCameraData", out="View Distance"), 0.0, n.attr("soft")), (1.0, .60, .24), core), n.mul(n.ramp(n("ShaderNodeCameraData", out="View Distance"), 0.0, n.attr("soft"), .16, 1.0), n.attr("glow"), n.add(5.0, n.mul(n.pow(k, 2.0), n.add(9.0, n.mul(g, 9.0)))))))
    return kit.material(name, fn)


_mats = {}; _made = {}


def mats():
    for k, f in (("petal", petal_material), ("sun", sun_material)):
        try: ok = k in _mats and _mats[k].name
        except ReferenceError: ok = False
        if not ok: _mats[k] = f()
    return _mats["petal"], _mats["sun"]


def star_flower(open=1.0, seed=0, detail="near", glow=1.0, hue=None, name=None, c=None, soft=.02):
    """detail: far (1.3 k points), near (6 k), hero (70 k). soft: nearer than this many metres the sun turns to soft gold, so that it does not burn out as we pass through."""
    k_ = (seed, detail, glow, hue, soft)
    try: old = _made.get(k_); old = old if old and old.name else None
    except ReferenceError: old = None
    if old:                                            # the same flower again: a copy, much quicker than building it
        ob = bpy.data.objects.new(name or f"space flower {seed}", old.copy()); ob.data.shape_keys.animation_data_clear(); kit.put(ob, c); set_open(ob, open); return ob
    nu, nv, rings = {"far": (6, 5, RINGS[1:4]), "near": (12, 7, RINGS), "hero": (40, 21, [(13, 1.0, 0), (13, .9, .5), (13, .76, .25), (8, .6, .1), (8, .45, .6), (21, .27, .3)])}[detail]
    f, U, V, lay, rnd = _build(seed, nu, nv, rings); P = [_shape(o, seed, nu, nv, rings) for o in STEPS]; hue = (seed * .381966) % 1.0 if hue is None else hue
    # the tiny sun and its stamens
    na, nb = (61, 120) if detail == "hero" else (13, 20); a, b = np.meshgrid(np.linspace(0, np.pi, na), np.linspace(0, 2 * np.pi, nb, endpoint=False), indexing="ij"); sph = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1).reshape(-1, 3); sf = kit.grid(na, nb, True)
    n0 = len(P[0]); size = .062; allP = []
    for o, p in zip(STEPS, P):
        k = min(o, 1); allP.append(np.r_[p, sph * size * (.55 + .45 * k) + np.array([0, 0, .10 + .02 * k])])
    z = np.zeros(len(sph)); ob = kit.mesh(name or f"space flower {seed}", allP[0], [f, sf + n0], [*mats()], c=c, pu=np.r_[U, z], pv=np.r_[V, z], lay=np.r_[lay, z], prnd=np.r_[rnd, z], hue=np.full(len(allP[0]), hue), glow=np.full(len(allP[0]), glow), soft=np.full(len(allP[0]), soft))
    ob.data.polygons.foreach_set("material_index", np.r_[np.zeros(len(f)), np.ones(len(sf))].astype(np.int32))
    ob.shape_key_add(name="Basis")
    for k in range(1, len(STEPS)):
        s = ob.shape_key_add(name=f"o{k}"); s.slider_max = 1; s.data.foreach_set("co", allP[k].astype(np.float32).ravel())
    _made[k_] = ob.data; set_open(ob, open); return ob


def weights(op):
    op = float(np.clip(op, 0, STEPS[-1])); w = np.zeros(len(STEPS)); i = min(int(np.searchsorted(STEPS, op, side="right")) - 1, len(STEPS) - 2); k = (op - STEPS[i]) / (STEPS[i + 1] - STEPS[i]); w[i] = 1 - k; w[i + 1] = k; return w


def set_open(o, op):
    for k, w in enumerate(weights(op)):
        if k: o.data.shape_keys.key_blocks[f"o{k}"].value = w


def key_open(o, frames, vals):
    W = np.array([weights(v) for v in vals])
    for k in range(1, len(STEPS)):
        if W[:, k].any() or True: kit.fast_keys(o.data.shape_keys, f'key_blocks["o{k}"].value', frames, W[:, k])
