"""The first chip: silicon, wires, ceramic case. One unit = width of the bare silicon. Silicon surface at z = 0."""
import math
import os

import bpy
import numpy as np

from common import film, rooms
from silicon import kit
from silicon.kit import F, Pile, aimed, clock, high, log2, material, moving, num, ss, stand
from silicon.pads import pads, paths, wires

CACHE = "/root/worlds/cache/silicon"
R, ASP, HD, RING = 5016.0, 2.436 / 4.292, .62, .037
SHELF_Z, FLOOR_Z, RIM_Z, FOOT_Z = -.004, -.052, .085, -.30
KEY = np.array([-2.3, 2.5, 2.35])                 # the softbox: back left


# ------------------------------------------------------------------ lights of the rooms
def room_light(t):
    """picture of all rooms that can be seen, one texel per room. Returns image, first room, count"""
    v = film.view("die", t)
    hx = min(.5 - RING, v * .95 + 6 / R)
    hy = min(HD / 2 - RING, v * .85 + 6 / R)
    ni, nj = int(hx * R), int(hy * R / ASP)
    f = f"{CACHE}/rooms_{t:06.3f}.npy"
    if os.path.exists(f):
        a = np.load(f)
    else:
        i = np.arange(-ni, ni + 1)
        rows = []
        for j0 in range(-nj, nj + 1, 256):
            j = np.arange(j0, min(j0 + 256, nj + 1))
            on, c = rooms.light(*np.meshgrid(i, j), t)
            rows.append((on[..., None] * c).astype(np.float16))
        a = np.concatenate(rows)
        if ni * nj > 4e5:
            np.save(f, a)
    return kit.picture("ROOMS", a.astype(np.float32)), ni, nj


def pack_rooms():
    """for the film: every room's colour, and its light after each beat as one bit, so that nothing has to be sent to the card from picture to picture.
    ./W -m 4 -t 2 src/silicon/die.py"""
    ni, nj = int((.5 - RING) * R), int((HD / 2 - RING) * R / ASP)
    i = np.arange(-ni, ni + 1)
    col, bits, off = [], [], []
    for j0 in range(-nj, nj + 1, 128):
        I, J = np.meshgrid(i, np.arange(j0, min(j0 + 128, nj + 1)))
        p = rooms.plan(I, J)
        lag = np.minimum(np.hypot(I, J) * .012, .22) + .16 * rooms._hash(I, J, 9)
        wave = .30 * np.sin(I * .021 + J * .013 + 2 * rooms._noise(I / 90, J / 90, 8) * 3.1)
        b = np.zeros(I.shape, np.uint8)
        for k in range(8):
            last = np.full(I.shape, float(k))
            for _ in range(min(k, 6)):
                last = np.where((last > 1) & (rooms._hash(p[3], last, 21) > .36), last - 1, last)
            on = rooms._hash(I, J, 100 + last) < p[0]
            if k == 0:
                on &= rooms._hash(I, J, 8) < .8
            b |= (on | ((I == rooms.STAYS[0]) & (J == rooms.STAYS[1]))).astype(np.uint8) << k
        col.append(rooms.colour(I, J, p).astype(np.float16))
        bits.append(b)
        off.append(np.clip(np.round((wave - lag / rooms.BEAT - OFF[0]) / (OFF[1] - OFF[0]) * 255), 0, 255).astype(np.uint8))
    np.savez(CACHE + "/rooms_all.npz", colour=np.concatenate(col), bits=np.concatenate(bits), off=np.concatenate(off), n=(ni, nj))


OFF = (-.82, .32)                                                    # range of a room's own delay in beats


def all_rooms(n, t, gx, gy):
    z = np.load(CACHE + "/rooms_all.npz")
    ni, nj = (int(k) for k in z["n"])
    c = z["colour"]
    b = np.ones((*c.shape[:2], 4), np.float32)
    b[..., 0], b[..., 1] = z["bits"] / np.float32(255), z["off"] / np.float32(255)
    im = bpy.data.images.new("ROOM_BITS", c.shape[1], c.shape[0], alpha=False, float_buffer=False, is_data=True)
    im.pixels.foreach_set(b.ravel())
    im.update()
    uv = n.vec((gx + ni + .5) / (2 * ni + 1), (gy + nj + .5) / (2 * nj + 1))
    bit, off, _ = n.rgb(n.img(im, uv, "Closest", "CLIP"))
    y = off * (OFF[1] - OFF[0]) + ((t - rooms.SHUT) / rooms.BEAT + OFF[0])                        # beats since this room's lid came down
    k = y.floor()
    byte = (bit * 255.0 + .5).floor()
    at = lambda e: ((byte / e._m("POWER", 2.0, e)).floor())._m("FLOORED_MODULO", (byte / e._m("POWER", 2.0, e)).floor(), 2.0)
    on = n.mixf((y - k).step(0, .16), at(k - 1.0), at(k))
    return n.scale(n.img(kit.picture("ROOMS", c.astype(np.float32)), uv, "Closest", "CLIP"), on)


def silicon_material(t):
    m, n = material("SILICON")
    v = kit.view("die", t)
    px = v / 2560
    x, y, z = n.xyz(n.obj())
    uv = n.vec(x + .5, y / HD + .5)
    A, B = kit.load(CACHE + "/die_a.png"), kit.load(CACHE + "/die_b.png")
    fi, me, hi = n.rgb(n.img(A, uv))
    pi_, an, st = n.rgb(n.img(B, uv, "Closest"))
    L = np.load(CACHE + "/lut.npy")
    film_l, gr_l = (kit.picture(k, np.repeat(a[None], 4, 0)) for k, a in zip(("FILM", "GRATING"), L))
    # ---- thin layer: the path through it depends on the angle
    N = (0, 0, 1)
    V = n.geo("Incoming")
    cv = n.vm("DOT_PRODUCT", V, N).abs()
    inside = (1.0 - (1.0 - cv * cv) / 2.13).sqrt()
    path = (110.0 + 470.0 * fi) * 2.92 * inside
    lay = n.img(film_l, n.vec(path / 3000.0, .5))
    lay = n.hsv(lay, s=1.18, v=1.75)
    # ---- fine gratings: colour by the direction to three points of the softbox
    P = n.pos()
    th = an * math.pi
    g = n.vec(th.cos(), th.sin(), 0)
    total = None
    for dx, dy, dz in ((-.5, .3, .3), (0, 0, 0), (.5, -.3, -.3)):
        l = n.vm("NORMALIZE", n.vm("SUBTRACT", key(t) + (dx, dy, dz), P))
        s = n.vm("DOT_PRODUCT", n.vm("ADD", l, V), g).abs() * (500.0 + 1500.0 * pi_)
        c = n.img(gr_l, n.vec(s / 3000.0, .5))
        total = c if total is None else n.vm("ADD", total, c)
    grate = n.scale(total, .33)
    # ---- rooms: fades out before they get as small as picture points
    near = 1 - ss(log2(px * R), math.log2(.16), math.log2(.75))         # 1 = single rooms can be seen
    gx, gy = x * R, y * R / ASP
    fx, fy = (gx + .5).fract(), (gy + .5).fract()
    wall = (fx.min(1.0 - fx) * 4.292).min(fy.min(1.0 - fy) * 2.436)
    ww = high(.035, .25 * px * R * 4.292)
    wall = wall.step(ww, ww * 1.8, near, 0)
    core = (x.abs().lt(.5 - RING - .001) * y.abs().lt(HD / 2 - RING - .001))
    # ---- streets of the city = avenues of the chip, on the lines of rooms.plan(): main streets two rooms wide, canals six
    def line(size_i, size_j, oi, oj, half):
        a, b = (gx + .5 + oi)._m("FLOORED_MODULO", gx + .5 + oi, float(size_i)), (gy + .5 + oj)._m("FLOORED_MODULO", gy + .5 + oj, float(size_j))
        return a.min(size_i - a).min(b.min(size_j - b)).lt(half)
    street = line(96, 70, 40, 23, 1.0) * core * (ss(t, 23.55, 24.1) * (1 - .72 * ss(t, 24.5, 25.3)))
    canal = line(420, 330, 137, 61, 3.0) * core * (ss(t, 23.4, 24.0) * (1 - .45 * ss(t, 24.6, 25.4)))
    # ---- surface
    dust = n.noise(P, 260, 5, .65)
    scr = n.noise(n.vm("MULTIPLY", P, (3.0, 90.0, 1)), 3.0, 3, .6)
    rough = .16 + .10 * dust + .08 * scr + .12 * st
    gold = n.mix(fi * .7, (1.0, .70, .36), (.98, .80, .58))
    # base of the layer: oxide on silicon. In rooms' scale it is black glass between hair-thin copper
    col = n.mix(me, lay, n.vm("MULTIPLY", gold, n.mix(.35, (1, 1, 1), n.hsv(lay, s=1.2, v=2.2))))
    col = n.mix(street * .85, col, (1.0, .62, .36))
    col = n.mix(canal * .80, col, (.030, .032, .045))
    col = n.mix(wall * core, col, (.95, .50, .30))
    bump = n.bump(hi * .00022 + n.noise(P, 900, 3) * .00001, 1.0, 1.0)
    shine = ss(t, 23.65, 24.5)
    mirror = n.node("ShaderNodeBsdfGlossy", Color=n.scale(col, .012 + .10 * ss(t, 23.3, 23.8) + .888 * shine), Roughness=rough, Normal=bump)
    haze = n.node("ShaderNodeBsdfGlossy", Color=n.scale(grate, n.val(.50 * shine) * st), Roughness=.42, Normal=bump)
    soft = n.node("ShaderNodeBsdfGlossy", Color=n.scale(col, .17 * shine + street * .30), Roughness=.5, Normal=bump)
    # ---- light out of the rooms
    if not isinstance(t, F) and t > 25.9:                            # too far away to see one
        n.finish(n.add(n.add(mirror, soft), haze))
        return m
    if isinstance(t, F):
        lit = all_rooms(n, t, gx, gy)
    else:
        img, ni, nj = room_light(t)
        ruv = n.vec((gx + ni + .5) / (2 * ni + 1), (gy + nj + .5) / (2 * nj + 1))
        lit = n.img(img, ruv, "Closest", "CLIP")
    lit = n.vm("MULTIPLY", lit, n.vm("ADD", n.scale(lit, .55), (.25, .25, .25)))                      # a few bright, many dim
    # what one sees in a room from far away: brighter in one spot, somebody dark sitting in it
    rid = n.vec(gx.__add__(.5).floor(), gy.__add__(.5).floor(), 3.0)
    h1, h2, h3 = n.rgb(n.node("ShaderNodeTexWhiteNoise", "Color", dict(noise_dimensions="3D"), Vector=rid))
    lampx, lampy = .25 + .5 * h1, .45 + .4 * h2
    glow = ((fx - lampx) ** 2.0 * 3.1 + (fy - lampy) ** 2.0).sqrt().step(0, .75, 2.1, .25)
    who = (((fx - .5 - .22 * (h3 - .5)) * 1.76) ** 2.0 + (fy - .24) ** 2.0).sqrt().step(.16, .27, .18, 1)
    inner = n.mixf(near * .85, 1.0, glow * who)
    inner = inner * (1.0 - wall)
    power = .75 * (1 - ss(t, 23.5, 24.3)) + .16 * (1 - ss(t, 24.2, 25.4)) + .055 * (1 - ss(t, 25.5, 25.9))
    # avenues stay dark: where the plan has metal the light is covered
    cover = n.mixf(ss(t, 23.6, 24.4), 1.0, (1.0 - me * .85) * (1.0 - street * .7))
    cell = n.vec((gx / 3.0).floor(), (gy / 5.0).floor(), 7.0)
    spark = n.white(cell).step(.978, .9995) * 9.0 * ss(t, 24.2, 24.9) + 1.0
    em = n.node("ShaderNodeEmission", Color=lit, Strength=inner * cover * core * power * spark)
    n.finish(n.add(n.add(n.add(mirror, soft), haze), em))
    return m


# ------------------------------------------------------------------ materials
def gold(name="GOLD", rough=.22, worn=1.0, floor=False):
    m, n = material(name)
    P = n.obj()
    a = n.noise(P, 60, 5, .6)
    b = n.noise(P, 700, 3, .6)
    # fine scratches in two directions, and places rubbed smooth
    q1 = n.noise(n.vm("MULTIPLY", n.node("ShaderNodeVectorRotate", 0, dict(rotation_type="Z_AXIS"), Vector=P, Angle=.5), (4, 380, 1)), 1.0, 3, .7)
    q2 = n.noise(n.vm("MULTIPLY", n.node("ShaderNodeVectorRotate", 0, dict(rotation_type="Z_AXIS"), Vector=P, Angle=-1.1), (5, 300, 1)), 1.0, 3, .7)
    scr = q1.max(q2).step(.60, .74) * n.noise(P, 7, 3).step(.40, .62)
    wide = n.noise(P, 3.1, 5, .65)
    r = rough + .16 * (a - .5) + .14 * (b - .5) + .15 * scr + .22 * (wide - .42)
    c = n.mix(a.step(.35, .7), (1.0, .66, .25), (.96, .70, .36))
    c = n.mix(b.step(.62, .75) * .35 * worn, c, (.55, .36, .16))
    if floor:                                                        # hardly any light gets under the edge of the silicon, and glue has crept out there
        x, y, z = n.xyz(P)
        d = (((x.abs() - .5).max(0)) ** 2.0 + ((y.abs() - HD / 2).max(0)) ** 2.0).sqrt() + .010 * (a - .5)
        c = n.scale(c, d.step(.0, .050, .10, 1.0))
        fine = n.noise(P, 900, 2, .5)
        r = .20 + .05 * (wide - .5) + .12 * scr + .03 * (fine - .5) + d.step(.01, .05, .14, 0)
        c = n.mix(n.noise(P, 4.0, 3, .5).step(.35, .7), (1.0, .68, .29), (.97, .69, .33))
        c = n.scale(n.mix(scr * .25, c, (.75, .52, .24)), d.step(.0, .050, .10, 1.0))
        n.finish(n.pbr(Base_Color=c, Metallic=1.0, Roughness=r, Normal=n.bump(fine * .000012 + scr * .00006 + wide * .0004, 1, 1)))
        return m
    n.finish(n.pbr(Base_Color=c, Metallic=1.0, Roughness=r, Normal=n.bump((a * .0006 + b * .00022) * (.5 if name == "GOLD_PLATE" else 1.0) + scr * .0003, 1, 1)))
    return m


def ceramic():
    m, n = material("CERAMIC")
    P = n.obj()
    g1 = n.rgb(n.voronoi(P, 300, "Color"))[0] * .6 + n.rgb(n.voronoi(P, 640, "Color"))[1] * .4
    g2 = n.noise(P, 190, 6, .7)
    g3 = n.noise(P, 5, 4, .6)
    speck = n.voronoi(P, 55).step(.06, .11, 1, 0) * n.noise(P, 21, 2).step(.42, .58)
    c = n.mix(g3, (.55, .535, .51), (.66, .65, .63))
    c = n.mix(g1.step(.45, .95) * .55, c, (.36, .35, .345))
    c = n.mix(g2.step(.55, .8) * .4, c, (.78, .775, .76))
    c = n.mix(speck * .8, c, (.16, .13, .11))
    stain = n.noise(P, 2.6, 5, .65).step(.55, .8)
    c = n.mix(stain * .28, c, (.40, .34, .27))
    h = g1 * .0013 + g2 * .0022 + n.noise(P, 40, 3) * .0022
    n.finish(n.pbr(Base_Color=c, Roughness=.44 + .2 * (g2 - .5) + .12 * stain, Specular_IOR_Level=.55, Subsurface_Weight=.12,
                   Subsurface_Radius=(1.0, .9, .8), Subsurface_Scale=.008 * kit.BUMP, Normal=n.bump(h, 1, 1)))
    return m


def sawn():
    m, n = material("SAWN")
    P = n.obj()
    x, y, z = n.xyz(P)
    lines = n.noise(n.vm("MULTIPLY", P, (9, 9, 420)), 1.0, 4, .6)
    c = n.mix(lines, (.10, .105, .115), (.27, .28, .30))
    n.finish(n.pbr(Base_Color=c, Metallic=.75, Roughness=.34 + .2 * lines, Normal=n.bump(lines * .0012 + n.noise(P, 300, 3) * .0008, 1, 1)))
    return m


def simple(name, col, rough, metal=0.0, coat=0.0, scale=80, depth=.0006, trans=0.0):
    m, n = material(name)
    P = n.obj()
    a = n.noise(P, scale, 5, .62)
    n.finish(n.pbr(Base_Color=n.mix(a, tuple(k * .7 for k in col), tuple(min(1, k * 1.2) for k in col)), Metallic=metal, Roughness=rough + .2 * (a - .5),
                   Coat_Weight=coat, Coat_Roughness=.05, Transmission_Weight=trans, Normal=n.bump(a * depth, 1, 1)))
    return m


# ------------------------------------------------------------------ things
def silicon(sc, t):
    rng = np.random.default_rng(3)
    p = Pile()
    k = 2600                                                         # points round the edge
    s = np.linspace(0, 2 * (1 + HD), k, endpoint=False)
    pts, nor = np.zeros((k, 2)), np.zeros((k, 2))
    for i, u in enumerate(s):
        for (a, b, d, q) in (((-.5, -HD / 2), (1, 0), 1, (0, 1)), ((.5, -HD / 2), (0, 1), HD, (-1, 0)), ((.5, HD / 2), (-1, 0), 1, (0, -1)), ((-.5, HD / 2), (0, -1), HD, (1, 0))):
            if u < d:
                pts[i], nor[i] = np.array(a) + np.array(b) * u, q
                break
            u -= d
    chip = np.abs(rng.normal(size=k)) * .00010                          # straight cut
    for c in rng.integers(0, k, 230):                                # shell-shaped chips from the saw
        w, d = rng.uniform(1.0, 2.6), rng.uniform(.0006, .0030) * rng.random() ** 2.0
        o = np.arange(-8, 9)
        chip[(c + o) % k] = np.maximum(chip[(c + o) % k], d * np.sqrt(np.clip(1 - (o / w) ** 2, 0, 1)))
    lim = lambda q: np.clip(q, (-.5, -HD / 2), (.5, HD / 2))
    outer = lim(pts + nor * chip[:, None])
    inn = np.clip(pts, (-.5 + .008, -HD / 2 + .008), (.5 - .008, HD / 2 - .008))
    low = pts + nor * (rng.random(k) * .0002)[:, None]
    ring = lambda q, z: np.c_[q, np.broadcast_to(z, k)]
    v = np.concatenate([ring(inn, 0), ring(outer, 0), ring(low, -.0010 - chip * 1.1), ring(low, -.030), ring(low - nor * .002, -.0305), ring(low - nor * .002, FLOOR_Z)])
    j = np.arange(k)
    j2 = (j + 1) % k
    band = lambda a: np.stack([(a + 1) * k + j, (a + 1) * k + j2, a * k + j2, a * k + j], -1)
    p.add(v, np.concatenate([band(i) for i in range(5)]), np.repeat([0, 1, 1, 1, 1], k))
    e = .5 - .008
    f = HD / 2 - .008
    p.add([(-e, -f, 0), (e, -f, 0), (e, f, 0), (-e, f, 0)], [[0, 1, 2, 3]], 0)
    return p.mesh("DIE", [silicon_material(t), sawn()], sc)


def silicon_far(sc):
    """the same silicon for the big place, where it is only a few picture points wide"""
    return silicon(sc, 26.44)


def writing(sc):
    """on the rim of our own case: the three squares and, very small, where it was put together"""
    from silicon import board
    p = Pile()
    z = RIM_Z + .0005
    board.nested(p, -.90, .785, .115, z, 0)
    board.letters(p, "assembled in new york", -.52, .790, .062, z, 0)
    board.letters(p, "80K 4116-2", .62, .790, .048, z, 0)
    m, n = material("INK")
    P = n.obj()
    n.finish(n.pbr(Base_Color=n.mix(n.noise(P, 60, 4, .7).step(.5, .7), (.035, .035, .04), (.20, .19, .18)), Roughness=.5))
    return p.mesh("WRITING", [m], sc)


def case(sc, z=0.0, mats=None):
    """gray-white ceramic, open: rim, gold frame, shelf with fingers, gold floor"""
    mats = mats or [ceramic(), gold("GOLD_PLATE", .26), gold("GOLD_WIRE", .13, .3), gold("GOLD_FLOOR", .36, 1.0, True)]
    cx, cy = .765, .575                                            # opening at the rim
    sx, sy = .565, .385                                            # opening of the deep part
    p = Pile()
    b = lambda hx, hy, r, z0, d, zz: [(hx - d * (1 - math.cos(a)), hy - d * (1 - math.cos(a)), r, z0 + zz * d * math.sin(a)) for a in np.linspace(0, math.pi / 2, 4)]
    out = [(1.10, .90, .030, FOOT_Z), (1.10, .90, .030, RIM_Z - .012)] + b(1.10, .90, .03, RIM_Z - .012, .012, 1)[1:]
    inn = [(cx + .008, cy + .008, .045, RIM_Z), (cx + .003, cy + .003, .042, RIM_Z - .003), (cx, cy, .04, RIM_Z - .008), (cx, cy, .04, SHELF_Z + .004), (cx - .004, cy - .004, .038, SHELF_Z),
           (sx + .005, sy + .005, .026, SHELF_Z), (sx + .001, sy + .001, .024, SHELF_Z - .003), (sx, sy, .022, SHELF_Z - .008), (sx, sy, .022, FLOOR_Z + .003), (sx - .004, sy - .004, .02, FLOOR_Z)]
    v, q = kit.loft(out + inn, 8)
    k = len(q)
    s = np.ones(k, bool)
    mat = np.zeros(k, int)
    mat[-36:] = 3                                                    # the floor: gold
    p.add(v, q, mat, 0, s)
    # gold frame for the lid that is missing: a thin plated layer with solder left on it
    v, q = kit.loft([(.862, .672, .06, RIM_Z - .001), (.862, .672, .06, RIM_Z + .0016), (.860, .670, .059, RIM_Z + .0024), (.792, .602, .052, RIM_Z + .0024), (.790, .600, .051, RIM_Z + .0016), (.790, .600, .051, RIM_Z - .001)], 8, cap_top=False)
    p.add(v, q, 1, .5, True)
    # fingers on the shelf
    rng = np.random.default_rng(8)
    W = wires(HD)
    for x, y, ex, ey in W:
        side = abs(abs(x) - .4805) < 1e-6
        d = np.array([np.sign(ex), 0.0]) if side else np.array([0.0, np.sign(ey)])
        n = np.array([-d[1], d[0]])
        on = lambda q: np.array([x, y]) + (np.array([ex, ey]) - (x, y)) * ((q - abs(x if side else y)) / (abs(ex if side else ey) - abs(x if side else y)))
        a, m_, far = on((sx if side else sy) + .012), on((sx if side else sy) + .072), on((cx if side else cy) - .003)
        w0, w1 = .0112, .0168
        l = np.array([a - n * w0 / 2, a + n * w0 / 2, m_ + n * w1 / 2, m_ - n * w1 / 2, far + n * w1 / 2, far - n * w1 / 2])
        z0, z1 = SHELF_Z - .0005, SHELF_Z + .0014 + rng.uniform(-.0002, .0002)
        v = np.concatenate([np.c_[l, np.full(6, z0)], np.c_[l * 1 + (m_ - l) * .02, np.full(6, z1)]])
        q = np.array([[6, 7, 8, 9], [9, 8, 10, 11], [0, 1, 7, 6], [1, 2, 8, 7], [2, 4, 10, 8], [4, 5, 11, 10], [5, 3, 9, 11], [3, 0, 6, 9]])
        c0 = v[q[0]]
        if np.cross(c0[1] - c0[0], c0[2] - c0[0])[2] < 0:
            q = q[:, ::-1]
        p.add(v, q, 1, rng.random())
    # ---- gold wires
    raw, look = [], []
    for _ in W:                                                       # all throws first, in a fixed order
        raw.append((rng.normal(size=2), rng.uniform(-1, 1), rng.uniform(-1, 1), rng.normal()))
        look.append((rng.random(), rng.uniform(.93, 1.08), rng.normal(), rng.normal(), rng.random(), rng.random()))
    for (x, y, ex, ey), (a, e, q3, r, row), (c1, fat, jx, jy, c2, c3) in zip(W, paths(HD, SHELF_Z, raw), look):
        L = np.linalg.norm(e - a)
        ze = SHELF_Z + .0016 + r * .5
        u = np.linspace(0, 1, 40)
        flat = np.interp(u, [0, .955, 1], [1, 1, .42])
        rr = r * np.interp(u, [0, .955, 1], [1, 1, 1.55])
        v, q = kit.tube(q3, rr, 10, flat)
        p.add(v, q, 2, c1, True)
        # the ball on the pad: pressed flat, a small collar on top
        h = np.array([0, .0004, .0014, .0026, .0033, .0038, .0050])
        rb = np.array([.0036, .0043, .0047, .0042, .0030, .0020, r]) * fat
        v, q = kit.tube(np.c_[np.full(7, x) + jx * .0007, np.full(7, y) + jy * .0007, h], rb, 14)
        p.add(v, q, 2, c2, True)
        d = (e - a) / L
        v, q = kit.tube(np.c_[e + d * np.linspace(-.002, .0045, 5)[:, None], np.full(5, ze - r * .35)], np.array([1.3, 1.7, 1.8, 1.5, .6]) * r, 8, np.full(5, .35))
        p.add(v, q, 2, c3, True)
    ob = p.mesh("CASE", mats, sc, (0, 0, z))
    # glue: the bead under the silicon and one drop beside it
    g = Pile()
    k = 420
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    o = kit.round_rect(.5, HD / 2, .003, 104)
    k = len(o)
    c = o / np.linalg.norm(o, axis=1)[:, None]
    n1 = np.convolve(np.tile(rng.normal(size=k), 3), np.hanning(40) / 20, "same")[k:2 * k]
    n2 = np.convolve(np.tile(rng.normal(size=k), 3), np.hanning(13) / 6, "same")[k:2 * k]
    w = np.clip(.013 + .010 * n1 + .003 * n2, .003, .040)
    nn = np.where(np.abs(o[:, :1]) >= .499, np.c_[np.sign(o[:, 0]), 0 * o[:, 0]], np.c_[0 * o[:, 0], np.sign(o[:, 1])])
    hz = FLOOR_Z + .022 + .010 * n1
    rings = [np.c_[o - nn * .001, hz], np.c_[o + nn * w[:, None] * .22, hz - (hz - FLOOR_Z) * .42], np.c_[o + nn * w[:, None] * .6, hz - (hz - FLOOR_Z) * .80], np.c_[o + nn * w[:, None], np.full(k, FLOOR_Z - .0005)]]
    j = np.arange(k)
    j2 = (j + 1) % k
    g.add(np.concatenate(rings), np.concatenate([np.stack([(i + 1) * k + j, (i + 1) * k + j2, i * k + j2, i * k + j], -1) for i in range(3)]), 0, 0, True)
    g.mesh("GLUE", [simple("EPOXY", (.030, .013, .006), .12, 0, .8, 30, .001)], sc, (0, 0, z))
    return ob


def dust(sc, n=260, seed=2):
    """crumbs and lint on the silicon, the shelf and the rim"""
    rng = np.random.default_rng(seed)
    p = Pile()
    for i in range(n):
        x, y = rng.uniform(-1.08, 1.08), rng.uniform(-.88, .88)
        ax, ay = abs(x), abs(y)
        z = 0 if ax < .5 and ay < HD / 2 else FLOOR_Z if ax < .55 and ay < .375 else SHELF_Z if ax < .76 and ay < .57 else RIM_Z + (.0024 if ax < .862 and ay < .672 else 0)
        if ax < .5 and ay < HD / 2 and rng.random() < .55:
            continue
        r = .0008 * math.exp(rng.normal() * .55)
        if ax < .5 and ay < HD / 2:
            r = min(r, .0008)                                            # pebbles on the bare silicon would spoil its size
        v, q = kit.blob((x, y, z + r * .5), r * rng.uniform(.6, 1.6, 3), 8, 5, i, .25)
        p.add(v, q, int(rng.random() < .3), rng.random(), True)
    for i in range(26):
        x, y = rng.uniform(-1.05, 1.05), rng.uniform(-.85, .85)
        ax, ay = abs(x), abs(y)
        z = .0006 if ax < .5 and ay < HD / 2 else SHELF_Z + .002 if ax < .76 and ay < .57 else RIM_Z + .003
        k = 24
        a = np.cumsum(rng.normal(size=k) * .22) + rng.uniform(0, 6.28)
        l = rng.uniform(.012, .06)
        pts = np.c_[x + np.cumsum(np.cos(a)) * l / k, y + np.cumsum(np.sin(a)) * l / k, z + np.abs(np.sin(np.linspace(0, rng.uniform(2, 7), k))) * l * .10]
        v, q = kit.tube(pts, rng.uniform(.00025, .0005), 5)
        p.add(v, q, 0, rng.random(), True)
    # a gray fibre on the shelf at the right and a few light grains beside it
    g = np.random.default_rng(31)
    k = 60
    a = np.cumsum(np.convolve(g.normal(size=k), np.hanning(9), "same") * .11) + 2.2
    q3 = np.c_[.685 + np.cumsum(np.cos(a)) * .21 / k, -.36 + np.cumsum(np.sin(a)) * .21 / k, SHELF_Z + .0035 + .010 * np.abs(np.sin(np.linspace(.2, 5, k)))]
    v, q = kit.tube(q3, .0011, 7)
    p.add(v, q, 0, .4, True)
    for i in range(9):
        r = .0016 * math.exp(g.normal() * .4)
        v, q = kit.blob((.66 + g.normal() * .035, -.33 + g.normal() * .04, SHELF_Z + r), r * g.uniform(.7, 1.4, 3), 9, 6, i, .25)
        p.add(v, q, 0, g.random(), True)
    return p.mesh("DUST", [simple("LINT", (.62, .60, .56), .7), simple("CRUMB", (.40, .385, .36), .75)], sc)


def key(t):
    return KEY * (1 + 1.0 * ss(t, 25.55, 26.3))


def studio(sc, t, scale=1.0):
    """one big soft box back left, a faint card on the right, dark room. From 26.0 s on it goes and the sun of the big place comes;
    `big` calls this too, with its own scale, so nothing jumps at 26.45 s"""
    from silicon import big
    T_ = clock(t)
    j = big.share(T_)
    here = lambda s: 1.0 if big.share(s) < 1 else 1e-5               # gone: so small that Cycles never aims at it again
    grow = lambda s: np.linalg.norm(key(s)) / np.linalg.norm(KEY)
    m, n = material("SOFTBOX")
    uv = n.node("ShaderNodeTexCoord", "Generated")
    x, y, _ = n.xyz(uv)
    fall = (((x - .5) * 2) ** 4.0 + ((y - .5) * 2) ** 4.0).step(0, 1.15, 1, .10)
    n.finish(n.node("ShaderNodeEmission", Color=(1.0, .955, .90), Strength=fall * ((13.5 + 4.5 * ss(T_, 25.6, 26.3)) * (1 - j))))
    m.cycles.emission_sampling = "FRONT_BACK"
    p = Pile()
    p.add(np.array([(-1.5, -1.0, 0), (1.5, -1.0, 0), (1.5, 1.0, 0), (-1.5, 1.0, 0)]), [[3, 2, 1, 0]], 0)
    ob = p.mesh("KEY", [m], sc)
    stand(ob, lambda s: aimed(key(s) * scale, size=grow(s) * scale * here(s)), t)
    ob.visible_camera = False
    ob.visible_shadow = False
    # a second, weak card straight behind: the silicon mirrors it in one corner, and the gleam wanders while the camera leans back
    m, n = material("CARD")
    x, y, _ = n.xyz(n.node("ShaderNodeTexCoord", "Generated"))
    fall = (((x - .5) * 2) ** 2.0 + ((y - .5) * 2) ** 2.0).sqrt().step(.15, 1.0, 1, 0)
    n.finish(n.node("ShaderNodeEmission", Color=(1.0, .97, .94), Strength=fall * (2.6 * (1 - j))))
    p = Pile()
    p.add(np.array([(-1.5, -1.3, 0), (1.5, -1.3, 0), (1.5, 1.3, 0), (-1.5, 1.3, 0)]), [[3, 2, 1, 0]], 0)
    o2 = p.mesh("CARD", [m], sc)
    stand(o2, lambda s: aimed(np.array([-1.55, 2.05, 3.2]) * scale, size=scale * here(s)), t)
    o2.visible_camera = o2.visible_shadow = False
    if scale != 1.0:
        return                                                      # big.sky mixes the room into its own world
    w = bpy.data.worlds.new("STUDIO")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    n = kit.T(w.node_tree)
    bg = room(n)
    if moving() or j > 0:
        bg = n.mixs(j, bg, n.node("ShaderNodeBackground", Color=(.085, .088, .09), Strength=1.0))
        big.sun_lamp(sc, T_)
    o = n.raw("ShaderNodeOutputWorld")
    w.node_tree.links.new(bg.s, o.inputs[0])


def room(n):
    """the dark room round the first chip"""
    x, y, z = n.xyz(n.node("ShaderNodeTexCoord", "Generated"))
    side = (x * .75 - y * .5).step(-.2, 1.0, .0, .10)
    up = z.step(0, 1, .012, .11)
    return n.node("ShaderNodeBackground", Color=n.mix(side, (.75, .85, 1.0), (1.0, .96, .92)), Strength=side + up)


def load(sc, t, q="draft"):
    T_ = clock(t)                                                    # t itself for a still, a number that follows the film otherwise
    v = kit.view("die", T_)
    silicon(sc, T_)
    if moving() or v > .30:
        case(sc)
        writing(sc)
        dust(sc)
    if moving() or v > 1.2:
        from silicon import board
        board.load(sc, t, q)
    studio(sc, t)
    if moving():
        sc.render.use_persistent_data = True                         # everything that stands still stays on the card from picture to picture
    d = v / 2 / film.HALF
    # a macro lens: the blur is a share of the picture, the same at every size
    blur = .0036 * (.45 + .55 * ss(T_, 24.2, 25.2)) * (1 + .5 * ss(T_, 25.6, 26.2))
    return {"fstop": film.LENS / 1000 / (blur * v * 6.0), "focus": d}


if __name__ == "__main__":
    pack_rooms()
