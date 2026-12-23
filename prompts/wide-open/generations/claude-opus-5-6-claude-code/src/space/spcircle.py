"""Our own circle, seen from above when we look back (29.2 to 30.3 s): nine tiny people round the red cloth, looking up and waving after us, and the roof folded right out like a flower.
  h = build(c)           everything stands at P.EARTH
  animate(h, f0, f1)     arms wave on the beat. bloom(f0, f1) folds the 28 real blades of `maloca` further out (call it after maloca.animate)
About 9000 points. Nobody is larger than 35 pixels in the film, so they are simple bodies, but with real clothes, faces turned up and hair."""
import math
import bpy
import numpy as np
import mathutils
import look
import spkit as kit
import sppath as P
from spkit import N

# seat, standing?, skin, hair, upper clothes, lower clothes, how wide the arms are open (radians from straight up), shawl or None. Seat numbers and people as in DESIGN.md; seat 0 (we) is empty
WHO = [(1, 1, (.42, .22, .13), (.05, .035, .03), (.13, .30, .52), (.10, .10, .14), .55, (.55, .10, .08)), (2, 0, (.50, .29, .19), (.10, .05, .025), (.72, .42, .10), (.30, .10, .12), .75, None), (3, 1, (.30, .15, .085), (.012, .010, .010), (.75, .70, .60), (.10, .22, .24), .45, None),
       (4, 0, (.48, .27, .17), (.035, .02, .015), (.10, .42, .34), (.45, .40, .33), .65, (.80, .62, .30)), (5, 1, (.34, .17, .095), (.16, .15, .15), (.85, .82, .76), (.42, .05, .10), .80, None), (6, 1, (.52, .32, .22), (.25, .12, .04), (.70, .20, .28), (.60, .56, .48), .50, None),
       (7, 0, (.28, .14, .08), (.012, .010, .012), (.80, .66, .22), (.12, .14, .30), .70, None), (8, 1, (.46, .26, .16), (.30, .29, .28), (.36, .22, .52), (.22, .16, .12), .60, None), (9, 0, (.50, .30, .20), (.06, .03, .02), (.82, .46, .36), (.16, .30, .34), .55, (.16, .42, .50))]
SIZE = 1.18


def _limb(a, b, ra, rb, n=8, m=7):
    """A rounded tapering limb from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); d = d / L; s = np.cross(d, (0.31, .83, .46)); s /= np.linalg.norm(s); u = np.cross(d, s); x = np.linspace(0, 1, m); r = np.interp(x, [0, 1], [ra, rb]); x2 = np.r_[-ra / L, -ra * .6 / L, x, 1 + rb * .6 / L, 1 + rb / L]; r2 = np.r_[.02 * ra, ra * .78, r, rb * .78, .02 * rb]; t = np.arange(n) * 2 * np.pi / n
    return (a + d * (x2[:, None, None] * L) + r2[:, None, None] * (np.cos(t)[None, :, None] * s + np.sin(t)[None, :, None] * u)).reshape(-1, 3), kit.grid(len(x2), n, True)


def _ball(c, r, n=14, m=9):
    t, p = np.meshgrid(np.linspace(.02, np.pi - .02, m), np.arange(n) * 2 * np.pi / n, indexing="ij"); return np.stack([np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)], -1).reshape(-1, 3) * np.asarray(r) + np.asarray(c), kit.grid(m, n, True)


def _join(parts):
    V, F, C, k = [], [], [], 0
    for (v, f), col in parts: V.append(v); F.append(f + k); C.append(np.broadcast_to(np.asarray(col, float), (len(v), 3)) if np.ndim(col) < 2 else col); k += len(v)
    return np.concatenate(V), np.concatenate(F), np.c_[np.concatenate(C), np.ones(k)]


def person(w, rng):
    """Body (faces +y, looks up) and where the shoulders are."""
    seat, up, skin, hair, top, low, wide, shawl = w; hip = .88 if up else .13; sh = hip + .50; T = []
    if up: T += [(_limb((s * .10, 0, .08), (s * .09, .0, hip), .055, .085), low) for s in (-1, 1)] + [(_limb((s * .11, -.02, .03), (s * .12, .14, .03), .040, .035), skin) for s in (-1, 1)]
    else: T += [(_limb((s * .12, 0, .12), (s * .40, .30, .13), .10, .075), low) for s in (-1, 1)] + [(_limb((s * .40, .30, .10), (-s * .12, .36, .06), .068, .045), low) for s in (-1, 1)]
    v, f = _limb((0, 0, hip), (0, -.02, sh - .04), .155, .185, 14, 8); v[:, 0] *= 1.12; T.append(((v, f), top)); v, f = _limb((-.15, -.02, sh), (.15, -.02, sh), .075, .075); T.append(((v, f), top))
    if shawl: v, f = _limb((-.17, -.07, sh - .02), (.17, -.07, sh - .02), .10, .10); st = np.where((np.arange(len(v)) // 8 % 2 == 0)[:, None], shawl, np.multiply(shawl, .45)); T.append(((v, f), st)); v, f = _limb((0, -.13, hip + .02), (0, -.12, sh), .15, .16, 12); T.append(((v, f), shawl))
    T.append((_limb((0, -.02, sh + .03), (0, -.03, sh + .13), .05, .05), skin)); look_up = np.array([0, .62, .78]); h = np.array([0, -.05, sh + .235]); v, f = _ball(h, (.092, .115, .118), 16, 12); d = (v - h) @ look_up; T.append(((v, f), np.where((d > .028)[:, None], skin, hair)))
    for s in (-1, 1): T.append((_ball(h + look_up * .088 + np.array([s * .036, .025, -.018]), (.016, .014, .012), 6, 5), (.02, .015, .015)))          # eyes
    T.append((_ball(h + look_up * .083 + np.array([0, -.052 + .10, -.062]), (.034, .014, .014), 6, 5), (.30, .05, .05)))
    if seat in (2, 5, 6, 9): v, f = _limb(h + np.array([0, -.05, .0]), h + np.array([0, -.14, -.34]), .10, .06, 9); T.append(((v, f), hair))        # long hair down the back
    return _join(T), sh


def arm(w, s, rng):
    """One raised arm, from the shoulder (0, 0, 0). Its own object, so that it can wave."""
    skin, top, wide = w[2], w[4], w[6]; e = np.array([s * math.sin(wide) * .29, .05, math.cos(wide) * .29]); b = wide * .45; h = e + np.array([s * math.sin(b) * .27, .05, math.cos(b) * .27]); T = [(_limb((0, 0, 0), e, .060, .050), top), (_limb(e, e + (h - e) * .35, .050, .046), top), (_limb(e + (h - e) * .3, h, .037, .028), skin), (_ball(h + (h - e) * .20, (.046, .022, .062), 8, 6), skin)]
    for k in range(4): a = (k - 1.5) * .24; q = h + (h - e) * .32; T.append((_limb(q + np.array([(k - 1.5) * .022, 0, 0]), q + np.array([(k - 1.5) * .022 + math.sin(a) * .07, 0, .075]), .011, .009, 5, 3), skin))
    return _join(T)


def _cloth_material():
    def fn(n):
        u, v, _ = n.xyz(n.attr("uvw", "Vector")); m = n.max(n.math("ABSOLUTE", u), n.math("ABSOLUTE", v)); band = n.mul(n.ramp(m, .70, .72, ease="LINEAR"), n.inv(n.ramp(m, .84, .86, ease="LINEAR"))); zig = n.ramp(n.math("ABSOLUTE", n.sub(n.math("FRACT", n.mul(n.add(u, v), 7.0)), .5)), .20, .26); col = n.mix(n.mul(band, zig), (.50, .010, .018), (.80, .42, .10)); mid = n.length(n.join(u, v, 0.0)); star = n.ramp(n.add(mid, n.mul(n.sin(n.mul(n.math("ARCTAN2", v, u), 8.0)), .07)), .30, .33); col = n.mix(star, (.80, .36, .12), col)
        return n("ShaderNodeBsdfDiffuse", col)
    return kit.material("space red cloth", fn)


def build(c):
    C = kit.coll("space circle"); top = bpy.data.objects.new("space circle", None); kit.put(top, C); top.location = P.EARTH; m = kit.material("space small people", lambda n: n("ShaderNodeBsdfPrincipled", n.attr("col", "Color"), Roughness=.75)); A = []; g = np.random.default_rng(5)
    for w in WHO:
        a = math.radians(-90 + 36 * w[0]); x, y = 2.05 * math.cos(a), 1.85 + 2.05 * math.sin(a); yaw = math.atan2(-(1.85 - y) * -1, 0) if False else math.atan2(1.85 - y, -x) - math.pi / 2; (v, f, col), sh = person(w, g); o = kit.mesh(f"space guest {w[0]}", v, f, m, c=C, col=col); o.parent = top; o.location = (x, y, .01); o.rotation_euler = (0, 0, yaw + g.normal(0, .12)); o.scale = (SIZE,) * 3
        for s in (-1, 1): v, f, col = arm(w, s, g); q = kit.mesh(f"space guest {w[0]} arm {s}", v, f, m, c=C, col=col); q.parent = o; q.location = (s * .185, -.02, sh - .01); A.append((q, w, s))
    u = np.linspace(-1, 1, 41); X, Y = np.meshgrid(u, u, indexing="ij"); q = np.c_[X.ravel(), Y.ravel(), 0 * X.ravel()]; z = .016 + .030 * np.abs(look.noise(q * 2.3, 71)) + .012 * np.abs(look.noise(q * 6, 72)); o = kit.mesh("space red cloth", np.c_[q[:, 0] * .80 + .03 * look.noise(q * 2, 73), q[:, 1] * .80 + .03 * look.noise(q * 2, 74), z], kit.grid(41, 41), _cloth_material(), c=C, uvw=q); o.parent = top; o.location = (.02, 1.95, 0); o.rotation_euler = (0, 0, .5)
    fire = kit.material("space small flame", lambda n: n.emit((1.0, .55, .17), 60.0)); g = np.random.default_rng(6); V, F, k = [], [], 0
    for i in range(26):                                 # candles and small lamps: round the cloth, and along the edge of the floor
        a = i * 2.39996; r = .95 if i < 6 else 6.9; a = i * math.pi / 3 + .2 if i < 6 else (i - 6) * math.pi / 10 + .1; v, f = _ball((r * math.cos(a), r * math.sin(a) + (1.95 if i < 6 else 0), .13), (.030, .030, .065) if i < 6 else (.045, .045, .09), 8, 6); V.append(v); F.append(f + k); k += len(v)
    o = kit.mesh("space small flames", np.concatenate(V), np.concatenate(F), fire, c=C); o.parent = top
    return A


def animate(A, f0, f1):
    """Everybody waves with the music: up on the beat, each in their own way."""
    T = np.arange(f0 - 1, f1 + 2) / 60; b = T / P.BEAT
    for q, w, s in A:
        k = w[0]; ph = .9 * math.sin(k * 2.1) * .35; sway = np.sin(np.pi * (b + ph)) if k % 2 else np.sin(2 * np.pi * (b + ph)) * .7; look.keys(q, "rotation_euler", f0 - 1, np.stack([.10 * np.cos(np.pi * (b + ph)) - .12, (.34 if k % 3 else .26) * sway * (1 if k % 4 else s), 0 * b], 1))


OUT = math.radians(44)


def bloom(f0, f1, rings):
    """After we are out, the blades go on opening until the roof lies round the floor like an open flower with its dyed side up; they breathe on the beat."""
    T = np.arange(f0 - 1, f1 + 2) / 60; u = np.clip((T - 29.5) / 1.7, 0, 1); e = u * u * u * (u * (6 * u - 15) + 10); e = e + .05 * np.sin(np.clip(T - 31.0, 0, None) * 9) * np.exp(-np.clip(T - 31.0, 0, None) * 3) * u; dye = bpy.data.node_groups.get("maloca_rings"); beat = np.exp(-np.mod(T / P.BEAT, 1) * 3.0) * np.clip(np.mod(T / P.BEAT, 1) * 8, 0, 1)
    if dye:                                             # the dye comes back to full strength: green tips, a broad band of rose, violet at the foot
        pass
        now = rings.values(T); w = np.clip((T - 29.5) / 1.4, 0, 1); w = w * w * (3 - 2 * w)
        for name, to in (("rose", 2.2), ("violet", 5.0), ("step", 1.0), ("tone", .80)): look.keys(dye, f'nodes["{name}"].outputs[0].default_value', f0 - 1, now[name] * (1 - w) + to * w)
    for k in range(28):
        o = bpy.data.objects.get(f"maloca_blade_{k:02d}")
        if not o: continue
        d = mathutils.Vector((o.location[0], o.location[1], 0)).normalized(); ax = mathutils.Vector((-d[1], d[0], 0)); a = OUT * e * (1 + .10 * math.sin(k * 2.4) + .05 * math.sin(k * 5.1)) + .05 * beat * e * math.sin(k * 1.3 + 1); look.keys(o, "delta_rotation_quaternion", f0 - 1, [tuple(mathutils.Quaternion(ax, float(x))) for x in a])
