"""The five rooms behind the entrances of the tower (seen from 30 m in the still at 38.5): real surfaces and real lamps, not painted light."""
import math

import bpy
import numpy as np

from city import mats
from city.base import rng
from city.geo import Mesh, T
from city.nodes import back, mat

CLOTH = np.array([(.018, .018, .022), (.022, .028, .05), (.10, .07, .045), (.05, .05, .05), (.16, .14, .11), (.09, .02, .018), (.03, .045, .035), (.25, .23, .20)])
SKIN = np.array([(.42, .26, .18), (.25, .14, .085), (.50, .33, .25), (.12, .065, .04)])


def figure(M, x, y, rz, r, m, s=1.0, coat=None, wait=False):
    """small standing person, only for people behind glass and far away"""
    N = Mesh()
    c = CLOTH[r.integers(len(CLOTH))] if coat is None else coat
    p = CLOTH[r.integers(4)]
    k = SKIN[r.integers(4)]
    st = 0 if wait else r.uniform(.05, .22)
    for sd in (-1, 1):
        N.tube([(sd * .09, st * sd, .04), (sd * .10, st * sd * .5, .48), (sd * .09, 0, .92)], [.052, .062, .088], m, 9, col=p)
        N.box(sd * .1 - .045, sd * .1 + .045, st * sd - .17, st * sd + .08, 0, .08, m, col=(.02, .02, .02), ch=.02)
        a = r.uniform(-.2, .3)
        N.tube([(sd * .205, 0, 1.42), (sd * .26, .02 - a * .3, 1.14), (sd * .23, -.08 - a * .5, .92)], [.062, .052, .042], m, 8, col=c)
        N.tube([(sd * .23, -.08 - a * .5, .92), (sd * .225, -.11 - a * .55, .83)], [.036, .03], m, 7, col=k)
    prof = [(.0, .70, .0), (.21, .72, .15), (.19, .95, .135), (.175, 1.10, .12), (.205, 1.30, .125), (.215, 1.42, .11), (.12, 1.49, .08), (.06, 1.52, .06)]
    n = 14
    a = np.arange(n) / n * 2 * np.pi
    V = np.concatenate([np.stack([q[0] * np.cos(a) * (1 + .04 * np.sin(a * 5 + i)), q[2] * np.sin(a), np.full(n, q[1])], 1) for i, q in enumerate(prof)])
    j = np.arange(n)
    jj = (j + 1) % n
    N.add(V, np.concatenate([np.stack([i * n + j, i * n + jj, (i + 1) * n + jj, (i + 1) * n + j], 1) for i in range(len(prof) - 1)]), m, col=c, smooth=True)
    N.tube([(0, 0, 1.48), (0, -.01, 1.58)], .05, m, 8, col=k)
    N.lathe([(0, 1.54), (.055, 1.56), (.078, 1.64), (.082, 1.70), (.06, 1.77), (0, 1.80)], (0, -.015, 0), m, 12, col=k)
    N.lathe([(.082, 1.64), (.094, 1.70), (.075, 1.79), (0, 1.825)], (0, .012, 0), m, 12, col=np.array([(.02, .014, .01), (.09, .05, .025), (.15, .11, .06), (.2, .2, .2)][r.integers(4)]))
    M.join(N, T(x, y, .02, rz=rz, s=s))


GUESTS = []                                                                    # who stands in the rooms: matrix of the room, x, y, direction, person, dice, walks


def guest(F, x, y, yaw, who, seed, walk=False, does=None):
    """a real person of `people` in this place. yaw: 0 looks into the room, 180 to the street, 90 to the left. They come in scene.crowd, when all else stands.
    does: what a person made for shops does (people.scene.shoppers: shelf, counter, staff, thing, look, bag, phone); who: somebody of the square, if those are not there"""
    GUESTS.append((F, x, y, yaw, who, seed, walk, does))


def guests(sc, t):
    from common import move
    from people import crowd, stuff
    from people import scene as ps
    own = []
    for F, x, y, yaw, who, seed, walk, does in GUESTS:
        if does and hasattr(ps, "shoppers"):
            w = F @ T(x, y, .02)
            own.append((*w.translation, yaw + math.degrees(w.to_euler().z), does))
    # the rooms of the tower are seen from 33 m at 38.5 s: with single hairs; the others in the light version
    groups = [([q for q in own if (math.hypot(q[0], q[1] + 30) < 40) == fine], fine) for fine in (True, False)]

    def others(t):
        """those without a job: [(person, picture of the recording, place, direction, further words for stuff.put) or None]"""
        tk, out = back(t), []
        for F, x, y, yaw, who, seed, walk, does in GUESTS:
            if does and hasattr(ps, "shoppers"):
                continue
            A = ps.get(who)
            if A is None:
                continue
            p = dict(id=who, kind="walk" if walk else "stand", phase=(seed % 97) / 97, rate=1.0, off=(seed % 7) * .11)
            v = crowd.speed(who) if walk else 0.0
            y1 = y + v * (tk + 3) * (1 if abs(yaw) < 90 else -1)
            away = bool(walk) and not .9 < y1 < 10.4
            tt = min(tk, .6) if who[0] == "g" else tk                      # those who start walking on the square stay where they are in here
            w = F @ T(x, y1, .02)
            out.append(dict(A=A, f=ps.frame(p, A, tt), at=tuple(w.translation), yaw=yaw + math.degrees(w.to_euler().z), away=away,
                            k=dict(seed=seed, scale=1.0, tint=None if seed < 0 else ps.dye(seed), lod=1, step=0.0 if tt != tk else (60.0 if walk else float(A.get("fps", 60))), walk=v)))
        return out

    def asked(t):
        """what people.shoppers would put down at that second, without putting it down"""
        out, put = [], stuff.put

        def note(sc_, A, f, loc, yaw, **k):
            out.append(dict(A=A, f=f, at=tuple(loc), yaw=yaw, away=False, k=k))
        stuff.put = note
        try:
            for some, fine in groups:
                if some:
                    ps.shoppers(sc, some, t, near=fine)
        finally:
            stuff.put = put
        return others(t) + out
    now = asked(t)
    if not move.FILM[0]:
        for q in now:
            if not q["away"]:
                stuff.put(sc, q["A"], q["f"], q["at"], q["yaw"], **q["k"])
    else:                                                                  # a film: once, then moved like everybody else (people/moving.py)
        from people import finer, joined, moving
        seen, L = {}, []
        if finer.ON[0]:
            joined.begin()

        def at(t, i):
            if t not in seen:
                seen.clear()
                seen[t] = asked(t)
            q = seen[t][i]
            return q["f"], (*q["at"][:2], q["at"][2] - (100.0 if q["away"] else 0.0), q["yaw"])
        for i, q in enumerate(now):
            stuff.HAIR[:] = [None]
            k = {**q["k"], "hairs": False, "near": False}
            if finer.ON[0]:                                                # as fine as the picture can show from where the camera passes, and no finer
                k["lod"] = finer.level(q["A"], finer.nearest(q["at"]))
            ob = stuff.put(sc, q["A"], q["f"], q["at"], q["yaw"], **k)
            p = dict(id="room", kind="stand", scale=k.get("scale", 1.0), mirror=k.get("mirror", False), rate=1.0)
            L.append(moving.One(p, q["A"], ob, stuff.HAIR[0], k.get("lod", 0), lambda t, i=i: at(t, i)[0], place=lambda t, i=i: at(t, i)[1]))

        def all_(t):
            at(moving.real(t), 0)                                          # looked up once, before the threads ask
        if finer.ON[0]:
            joined.end()
        move.call(all_)
        moving.add(L)
    print(f"persons in the rooms: {len([q for q in now if not q['away']])} of {len(GUESTS)}", flush=True)


def bust(M, x, y, rz, c, m, wood, steel, h=.30):
    """a tailor's bust on a stand that wears a coat: neck with a wooden cap, no head"""
    N = Mesh()
    prof = [(.255, .62, .190), (.235, .80, .165), (.205, 1.00, .140), (.190, 1.12, .125), (.212, 1.28, .130), (.222, 1.38, .112), (.165, 1.455, .085), (.075, 1.495, .068), (.060, 1.53, .060)]
    n = 40
    a = np.arange(n) / n * 2 * np.pi
    V = []
    for i, q in enumerate(prof):
        k = max(0.0, 1 - i / 3.2)                                              # the skirt of the coat falls in folds
        r = 1 + k * (.055 * np.sin(a * 7 + .6) + .03 * np.sin(a * 11 + 2))
        V.append(np.stack([q[0] * np.cos(a) * r, q[2] * np.sin(a) * r, np.full(n, q[1])], 1))
    j = np.arange(n)
    N.add(np.concatenate(V), np.concatenate([np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], 1) for i in range(len(prof) - 1)]), m, col=c, smooth=True)
    for sd in (-1, 1):                                                         # empty sleeves
        N.tube([(sd * .20, 0, 1.40), (sd * .255, .0, 1.22), (sd * .268, -.015, 1.00), (sd * .262, -.05, .80)], [.066, .064, .056, .052], m, 12, col=np.asarray(c) * .92)
        N.quad((sd * .012, -.128, 1.36), (sd * .012 + sd * .075, -.118, 1.40), (sd * .012 + sd * .060, -.125, 1.16), (sd * .012, -.138, 1.02), m, uv=None, col=np.asarray(c) * .7)
    for z in (1.0, .88, .76):
        N.lathe([(0, 0), (.013, .002), (.013, .006), (0, .008)], (.03, -.165, z), wood, 8)
    N.lathe([(.060, 1.52), (.062, 1.55), (.035, 1.565), (.022, 1.60), (0, 1.612)], (0, 0, 0), wood, 16)
    N.tube([(0, 0, .02), (0, 0, .70)], .014, steel, 8)
    N.lathe([(.17, 0), (.17, .015), (.02, .03), (0, .03)], (0, 0, 0), steel, 24)
    M.join(N, T(x, y, h, rz=rz))


def shell(M, a, b, d, z1, wall, back, floor, ceil):
    M.quad((a, .2, .02), (b, .2, .02), (b, d, .02), (a, d, .02), floor, uv=None)
    M.quad((a, d, z1), (b, d, z1), (b, .2, z1), (a, .2, z1), ceil, uv=None)
    M.quad((a, d, 0), (b, d, 0), (b, d, z1), (a, d, z1), back, uv=None)
    M.quad((a, .2, 0), (a, d, 0), (a, d, z1), (a, .2, z1), wall, uv=None)
    M.quad((b, d, 0), (b, .2, 0), (b, .2, z1), (b, d, z1), wall, uv=None)


def polished(c, rough=.16):
    m, g = mat("floor")
    n = g.noise(g.uv, 2.2, 7, .6)
    j = ((g.uv.x / .9).frac() - .5).abs().ss(.493, .498).max(((g.uv.y / .9).frac() - .5).abs().ss(.493, .498))
    g.out(g.principled(color=g.mix(g.rgb(c) * n.map(.3, .7, .6, 1.3), (.02, .02, .02), j * .7), rough=n.map(.3, .7, rough * .7, rough * 1.5)))
    return m


def marble(c, vein=(.12, .10, .08)):
    m, g = mat("marble")
    p = g.uv
    n = g.noise(p + g.noise(p, .8, 5, color=True) * .8, 1.1, 8, .6)
    v = (n - .5).abs().map(0, .03, 1, 0)
    slab = ((p.x / 1.2).frac() - .5).abs().ss(.496, .499).max(((p.y / 1.75).frac() - .5).abs().ss(.497, .499))
    g.out(g.principled(color=g.mix(g.mix(c, vein, v * .5), (.03, .03, .03), slab * .8), rough=.18))
    return m


def garment(M, x, y, z, w, h, c, m, r):
    """something on a hanger: shoulders that slope, a sleeve on both sides, open or closed front, hem that waves"""
    k = 13
    t = np.linspace(-1, 1, k)
    nz = 7
    v = np.linspace(0, 1, nz)
    A, D = np.meshgrid(t, v)
    ph = r.uniform(0, 6)
    half = w / 2 * (1.0 + .10 * D)
    X0 = .030 + .022 * np.sin(A * 6 + ph) * D + .030 * np.exp(-((np.abs(A) - .86) / .16) ** 2) * np.clip(1.5 - D * 1.6, 0, 1)
    Z = z - .085 * np.abs(A) ** 1.6 * (1 - D * .6) - D * h - .012 * np.sin(A * 7 + ph) * D
    Y = y + A * half
    i = np.arange((nz - 1) * k).reshape(nz - 1, k)[:, :-1].ravel()
    f = np.stack([i, i + 1, i + k + 1, i + k], 1)
    for sg in (1, -1):
        V = np.stack([x + sg * X0, Y, Z], -1).reshape(-1, 3)
        M.add(V, f if sg < 0 else f[:, ::-1], m, col=c, smooth=True)
    for q in (0, k - 1):                                                       # closes the sides
        a = np.stack([x + X0[:, q], Y[:, q], Z[:, q]], 1)
        b = np.stack([x - X0[:, q], Y[:, q], Z[:, q]], 1)
        u = np.arange(nz - 1)
        M.add(np.concatenate([a, b]), np.stack([u, u + 1, u + 1 + nz, u + nz], 1), m, col=c * .7)
    M.tube([(x, y, z + .06), (x, y, z - .01)], .004, mats.get("steel", (.5, .5, .5), .25), 4)


def light(sc, F, x, y, z, sx, sy, col, watt):
    l = bpy.data.lights.new("room light", "AREA")
    l.shape, l.size, l.size_y, l.color, l.energy = "RECTANGLE", sx, sy, col, watt
    o = bpy.data.objects.new("room light", l)
    o.matrix_world = F @ T(x, y, z)
    o.visible_camera = o.visible_glossy = False
    sc.collection.objects.link(o)


def downlights(M, a, b, d, z, nx, ny, p=9.0, c=(1, .82, .6)):
    m = mats.get("lamp", c, p)
    for i in range(nx):
        for j in range(ny):
            x, y = a + (i + .5) * (b - a) / nx, .5 + (j + .5) * (d - .7) / ny
            M.lathe([(0, z - .012), (.05, z - .012), (.062, z - .004)], (x, y, 0), m, 12)


def campaign():
    """the picture of the coat from `signs`, as a light box; without it a plain bright one"""
    m, g = mat("campaign")
    from city import hang
    L = hang.lib()
    p = L.path("coat") if L else None
    g.out(g.emit(g.image(p, g.uv, ext="EXTEND") if p else g.rgb((.8, .7, .55)), 1.15))
    return m


MENU = (("COFFEE", ("DRIP", 4), ("DRIP, AGAIN", 4), ("FLAT WHITE", 5), ("FLATTER WHITE", 6), ("WATER, HOT", 1)),
        ("NOT COFFEE", ("HALF A BAGEL", 3), ("THE OTHER HALF", 3), ("TOAST", 4), ("SOUP, MAYBE", 7), ("WATER, COLD", 1)))


def menu(sc, F, rows, x, w, y, z0, h, m):
    """chalk on a black board: heading, dishes on the left, prices on the right"""
    from city.props import text
    n = len(rows) - 1
    top = z0 + h - .16
    o = text(sc, rows[0], .235, m, "BarlowCondensed-SemiBold.ttf", .001, "LEFT")
    o.matrix_world = F @ T(x + .07, y, top, rx=math.pi / 2)
    step = (h - .37) / n
    for q, (dish, price) in enumerate(rows[1:]):
        z = top - .245 - q * step
        for body, at, side in ((dish, x + .07, "LEFT"), (str(price), x + w - .07, "RIGHT")):
            o = text(sc, body, .170, m, "BarlowCondensed-Medium.ttf", .001, side)
            o.matrix_world = F @ T(at, y, z, rx=math.pi / 2)


def build(sc, F, bays):
    """bays: five (x0, x1)"""
    m, wood = mats.get("col", .6), mats.get("plank")
    ply = mats.get("flat", (.24, .15, .085), .4)
    black, white, steel = mats.get("flat", (.02, .02, .022), .5), mats.get("flat", (.55, .53, .49), .6), mats.get("steel", (.5, .5, .5), .25)
    glass = mats.get("glass", .012, (.88, .92, .92), .3)
    Z = 5.3
    for i, (a, b) in enumerate(bays):
        r = rng("bay", i)
        M = Mesh()
        w, d = b - a, 7.0
        mid = (a + b) / 2
        if i == 0:                                                            # coats
            shell(M, a, b, d, Z, mats.get("flat", (.40, .37, .32), .7), mats.get("flat", (.075, .085, .08), .6), polished((.20, .19, .175)), black)
            downlights(M, a, b, d, 4.35, 3, 5)
            for y in np.linspace(.6, d - .6, 4):
                M.tube([(a, y, 4.42), (b, y, 4.42)], .02, black, 6)
            for sd, x in ((1, a + .40), (-1, b - .40)):                         # one rail on both sides, as high as one can reach: the bar at 1.66
                M.tube([(x, .9, 1.66), (x, d - .5, 1.66)], .014, steel, 6)
                for y in np.linspace(.95, d - .55, 5):
                    M.tube([(x, y, 1.66), (x, y, 1.93)], .009, steel, 5)
                y = 1.0
                while y < d - .7:
                    c = CLOTH[(int(y * 2.2) + int(r.integers(2))) % len(CLOTH)] * r.uniform(1.0, 2.2) + .008
                    N = Mesh()
                    garment(N, 0, 0, 0, .46, [.78, 1.18, .98][int(y * 1.1) % 3] * r.uniform(.95, 1.05), c, m, r)
                    M.join(N, T(x, y, 1.61, rz=math.pi / 2 + r.normal(0, .06)))
                    y += r.uniform(.085, .17)
                wx = a if sd > 0 else b
                for z in (1.95, 2.42):                                         # shelves above: folded knitwear, hat boxes, hats
                    M.boxes([[min(wx, wx + sd * .42), max(wx, wx + sd * .42), .8, d - .4, z, z + .035]], ply)
                    M.boxes([[min(wx + sd * .40, wx + sd * .41), max(wx + sd * .40, wx + sd * .41), .8, d - .4, z - .012, z]], mats.get("lamp", (1, .84, .62), 3.0))
                    y = 1.05
                    while y < d - .75:
                        k, q = int(r.integers(5)), CLOTH[r.integers(len(CLOTH))] * r.uniform(1.2, 2.4) + .015
                        if k < 3:
                            for e in range(int(r.integers(3, 7))):
                                o = r.normal(0, .008)
                                M.box(wx + sd * .21 - .15, wx + sd * .21 + .15, y - .12 + o, y + .12 + o, z + .036 + e * .045, z + .078 + e * .045, m, col=q * (1 + .25 * (e % 2)), ch=.016)
                            y += .30
                        elif k == 3:
                            M.lathe([(.155, 0), (.155, .15), (.162, .15), (.162, .20), (0, .20)], (wx + sd * .21, y + .04, z + .036), m, 24, col=q * .8 + .05)
                            y += .40
                        else:
                            M.lathe([(.17, .0), (.172, .008), (.10, .014), (.098, .09), (.075, .125), (0, .12)], (wx + sd * .21, y + .03, z + .036), m, 24, col=q)
                            y += .40
            M.box(mid - .5, mid + .5, 2.6, 4.2, .02, .84, ply, ch=.015)
            for k in range(16):
                x, y = mid - .36 + .24 * (k % 4), 2.85 + .36 * (k // 4)
                for q in range(int(r.integers(2, 6))):
                    M.box(x - .10, x + .10, y - .14, y + .14, .845 + q * .034, .875 + q * .034, m, col=CLOTH[(k * 3) % 8] * 1.6 + .02, ch=.012)
            M.box(a + .06, a + .84, d - .13, d - .04, 2.40, 4.08, black, ch=.01)              # the shop's own picture, lit from behind: the man in the coat. From the middle of the square one sees only the left end of this wall
            M.quad((a + .10, d - .135, 2.44), (a + .80, d - .135, 2.44), (a + .80, d - .135, 4.04), (a + .10, d - .135, 4.04), campaign(), uv=((.505, 0), (.785, 0), (.785, 1), (.505, 1)))
            light(sc, F, mid, .95, 2.62, w * .7, .5, (1, .86, .68), 85)                       # on the two in the window
            for k, x in enumerate((a + .50, b - .52)):                          # in the window
                M.box(x - .3, x + .3, .30, .92, .02, .30, white, ch=.01)
                bust(M, x, .62, (.25, -.3)[k], [(.115, .058, .022), (.022, .026, .040)][k], m, ply, steel)
            guest(F, mid - .10, 2.35, 74, "s05", 41, does="shelf")
            guest(F, mid + .28, 4.75, -80, "g14", 12)
            guest(F, mid - .30, 5.6, 172, "s04", 77, does="staff")
        elif i == 1:                                                          # coffee and cake
            shell(M, a, b, d, Z, mats.get("brick", (.42, .40, .36), (.36, .34, .30), (.22, .21, .19), 0.0), mats.get("brick", (.42, .40, .36), (.36, .34, .30), (.22, .21, .19), 0.0), polished((.16, .11, .075)), black)
            M.box(a + .25, b - .9, 3.0, 3.75, .02, 1.02, ply, ch=.01)
            M.box(a + .2, b - .85, 2.93, 3.8, 1.02, 1.07, marble((.5, .49, .47)), ch=.01)
            q0, q1 = a + .4, a + 1.9
            M.boxes([[q0, q1, 3.0, 3.02, 1.07, 1.45], [q0, q1, 3.0, 3.6, 1.45, 1.47]], glass)
            for z in (1.09, 1.27):
                M.boxes([[q0, q1, 3.05, 3.55, z - .01, z]], steel)
                for k in range(26):
                    x = q0 + .08 + (k % 13) * .108
                    M.lathe([(.034, 0), (.042, .02), (.03, .05), (0, .055)], (x, 3.15 + .2 * (k // 13), z), m, 8, col=[(.30, .16, .06), (.42, .26, .12), (.16, .07, .04), (.45, .38, .30)][k % 4])
            M.box(b - 1.75, b - 1.05, 3.15, 3.65, 1.07, 1.55, steel, ch=.03)
            for z in (1.7, 2.1, 2.5):
                M.box(a + .3, b - .3, d - .4, d - .05, z, z + .035, ply)
                for k in range(26):
                    x = a + .4 + k * (w - .8) / 26 + r.uniform(-.02, .02)
                    s = r.uniform(.03, .05)
                    M.lathe([(s, 0), (s, s * 2.4), (s * .5, s * 3), (s * .5, s * 3.6), (0, s * 3.6)], (x, d - .22, z + .035), m, 9, col=[(.5, .48, .44), (.28, .12, .05), (.06, .09, .07), (.35, .33, .3)][int(r.integers(4))])
            for k in range(21):
                r.uniform(.4, .8)                                             # the dice go on falling as before
            for k in range(2):                                                # menu boards, chalk
                x, bw = a + .30 + k * (w - .54) / 2, (w - .6) / 2 - .03
                M.box(x, x + bw, d - .1, d - .05, 2.95, 4.40, black, ch=.01)
                M.box(x - .02, x + bw + .02, d - .085, d - .045, 2.93, 4.42, ply, ch=.01)
                menu(sc, F, MENU[k], x, bw, d - .1015, 2.95, 1.45, white)
            for k in range(4):
                x = a + .5 + k * (w - 1) / 3
                M.lathe([(0, 2.62), (.045, 2.63), (.05, 2.70), (.02, 2.74)], (x, 3.35, 0), mats.get("lamp", (1, .66, .34), 14.0), 10)
                M.lathe([(.17, 2.66), (.05, 2.80), (.02, 2.84)], (x, 3.35, 0), mats.get("paint", (.02, .05, .04), .3, 0.0), 16)
                M.tube([(x, 3.35, 2.84), (x, 3.35, Z)], .006, black, 5)
            for k, (x, y) in enumerate(((a + .7, 1.2), (b - .8, 1.5), (mid, 1.9))):
                M.lathe([(.22, .02), (.2, .04), (.025, .06), (.025, .73), (.32, .74), (.32, .77), (0, .77)], (x, y, 0), black, 20)
                for q in (0, 2.4):
                    M.lathe([(.16, .44), (.17, .46), (.16, .48), (0, .48)], (x + .5 * math.cos(q + k), y + .4 * math.sin(q + k), 0), ply, 14)
                    M.lathe([(.12, .02), (.02, .05), (.02, .44)], (x + .5 * math.cos(q + k), y + .4 * math.sin(q + k), 0), black, 10)
            guest(F, a + 1.35, 4.25, 176, "v01", -1, does="staff")                            # behind the counter, with an apron
            guest(F, b - 1.25, 2.55, 2, "g13", 5, does="counter")
            guest(F, b - .78, 1.55, -14, "s08", 23, does="phone")
            guest(F, a + .62, 2.20, -28, "s12", 31)
        elif i == 2:                                                          # hall of the tower
            d = 11.0
            mb = marble((.42, .33, .23), (.16, .10, .06))
            shell(M, a, b, d, Z, mb, mb, polished((.12, .105, .09), .08), mats.get("flat", (.32, .27, .20), .5))
            br = mats.get("steel", (.55, .36, .15), .22)
            for k in range(3):
                x = a + .35 + k * (w - .7) / 3
                ww = (w - .7) / 3 - .22
                M.box(x, x + ww, d - .12, d - .02, .02, 2.5, br, ch=.01)
                M.boxes([[x + ww / 2 - .006, x + ww / 2 + .006, d - .126, d - .12, .02, 2.5]], black)
                M.box(x - .09, x, d - .2, d, .02, 2.62, mb, ch=.01)
                M.box(x + ww, x + ww + .09, d - .2, d, .02, 2.62, mb, ch=.01)
                M.box(x + ww / 2 - .16, x + ww / 2 + .16, d - .15, d - .1, 2.7, 2.84, mats.get("lamp", (1, .30, .05), 2.0))
            M.box(a + .4, a + 2.0, 6.4, 7.0, .02, 1.12, mb, ch=.02)
            M.box(a + .35, a + 2.05, 6.33, 7.05, 1.12, 1.17, black, ch=.01)
            for x in (a + .12, b - .12):                                      # wall lamps
                for y in (3.2, 7.6):
                    M.box(x - .05, x + .05, y - .06, y + .06, 2.35, 2.75, mats.get("lamp", (1, .76, .48), 3.2), ch=.01)
            for k in range(8):                                                # small globes, hung unevenly
                x, y, z = mid + (-1.0, -.35, .4, 1.05, -.7, .1, .75, -.1)[k], (2.2, 3.4, 2.6, 3.6, 5.2, 6.0, 5.0, 4.4)[k], 3.35 + (.0, .5, .25, .62, .3, .1, .55, .8)[k]
                M.lathe([(0, z), (.10, z + .03), (.14, z + .12), (.10, z + .22), (.03, z + .25)], (x, y, 0), mats.get("lamp", (1, .80, .54), 4.5), 18)
                M.lathe([(.04, z + .24), (.04, z + .31), (0, z + .32)], (x, y, 0), br, 12)
                M.tube([(x, y, z + .3), (x, y, Z)], .006, br, 5)
            M.boxes([[mid - .9, mid + .9, .5, 3.0, .021, .035]], black)
            guest(F, a + 1.2, 7.42, 180, "s05", 90, does="counter")                             # at the desk
            guest(F, mid + .95, 4.3, 98, "g03", 64)                             # two who talk
            guest(F, mid + .28, 4.22, -84, "g06", -1)
            guest(F, b - .85, 9.5, 6, "g09", 18)                                # wait for the lift
            guest(F, b - 1.55, 9.3, -10, "g02", 52)
            guest(F, mid - .75, 1.3, 0, "w05", 7, True)                         # goes in
        elif i == 3:                                                          # sweets: jars up to the ceiling
            shell(M, a, b, d, Z, mats.get("flat", (.50, .47, .42), .6), mats.get("flat", (.50, .47, .42), .6), polished((.30, .28, .25)), white)
            downlights(M, a, b, d, 5.27, 3, 5, 10.0, (1, .92, .80))
            sweets = np.array([(.42, .03, .02), (.45, .20, .02), (.48, .38, .04), (.10, .24, .05), (.05, .10, .26), (.30, .05, .14), (.12, .05, .025), (.50, .47, .42)])
            jar = np.array([(.0, 0), (.075, .005), (.08, .03), (.08, .19), (.055, .21), (.055, .225)])
            for wallk in range(3):
                L = w - .3 if wallk == 0 else d - 1.6
                for z in np.arange(.4, 4.5, .42):
                    n = int(L / .19)
                    row = int(r.integers(8))
                    for k in range(n):
                        t = (k + .5) / n * L
                        x, y = (a + .15 + t, d - .18) if wallk == 0 else (a + .14 if wallk == 1 else b - .14, 1.2 + t)
                        c = sweets[(row + k // 5) % 8] * r.uniform(.7, 1.2)
                        M.lathe(jar[:5], (x, y, z), m, 8, col=c)
                        M.lathe([(.06, .205), (.06, .235), (0, .24)], (x, y, z), steel, 8)
                    if wallk == 0:
                        M.boxes([[a + .05, b - .05, d - .32, d - .02, z - .025, z]], white)
                    else:
                        M.boxes([[a, a + .27, 1.1, d - .3, z - .025, z]] if wallk == 1 else [[b - .27, b, 1.1, d - .3, z - .025, z]], white)
            for k in range(3):                                                # round tables with heaps
                x, y = mid + (-.5, .55, 0)[k], (1.3, 2.4, 3.9)[k]
                M.lathe([(.36, .02), (.36, .7), (.40, .72), (.40, .76), (0, .76)], (x, y, 0), white, 24)
                for q in range(46):
                    e, f = r.uniform(0, 6.28), .34 * math.sqrt(r.random())
                    N = Mesh()
                    s = r.uniform(.03, .06)
                    N.box(-s, s, -s * .8, s * .8, -s * .4, s * .4, m, col=sweets[(k * 2 + q % 3) % 8], ch=.01)
                    M.join(N, T(x + f * math.cos(e), y + f * math.sin(e), .78 + .30 * (1 - f / .36) * r.random(), rz=e, rx=r.uniform(-.6, .6)))
            guest(F, mid - .15, 2.15, 58, "h04", 33)                            # mother and child, hand in hand
            guest(F, mid - .15 + .43 * math.cos(math.radians(60)), 2.15 + .43 * math.sin(math.radians(60)), 52, "h03", -1)
            guest(F, b - .75, 3.5, -76, "s11", 14, does="thing")
            guest(F, a + .80, 4.7, 90, "s04", 8, does="shelf")
        else:                                                                 # bags and shoes in lit niches
            shell(M, a, b, d, Z, mats.get("flat", (.30, .20, .13), .55), mats.get("flat", (.26, .17, .11), .55), polished((.24, .19, .14)), black)
            downlights(M, a, b, d, 4.5, 2, 5)
            for sd in (0, 1, 2):
                L = w - .5 if sd == 0 else d - 1.6
                for z in np.arange(.55, 4.0, .62):
                    n = max(2, int(L / .62))
                    for k in range(n):
                        t = (k + .5) / n * L
                        N = Mesh()
                        dv = .26 if sd == 0 or k % 4 == 0 else .03                        # seen from the side, boards between all niches would hide everything
                        N.boxes([[-.27, .27, .0, .02, 0, .52], [-.31, .31, -.26, .02, -.03, 0], [-.29, -.27, -dv, .02, 0, .54], [.27, .29, -.26 if sd == 0 else -.03, .02, 0, .54]], ply)
                        N.boxes([[-.25, .25, -.03, -.01, .50, .515]], mats.get("lamp", (1, .84, .62), 5.0))
                        c = np.array([(.30, .05, .03), (.05, .12, .14), (.42, .24, .08), (.03, .03, .035), (.45, .40, .32), (.12, .20, .10), (.35, .14, .16), (.10, .05, .03)][int(r.integers(8))]) * r.uniform(.8, 1.3)
                        if r.random() < .6:
                            h, q = r.uniform(.17, .28), r.uniform(.12, .19)
                            N.box(-q, q, -.19, -.07, .0, h, m, col=c, ch=.03)
                            e = np.linspace(0, math.pi, 9)
                            N.tube(np.stack([q * .55 * np.cos(e), np.full(9, -.13), h + .12 * np.sin(e)], 1), .008, m, 6, col=c * .7)
                        else:
                            for e in (-.09, .07):
                                N.box(e - .04, e + .04, -.24, -.02, 0, .05, m, col=c, ch=.02)
                                N.box(e - .035, e + .035, -.10, -.02, .05, .11, m, col=c, ch=.02)
                        G = T(a + .25 + t, d - .03, z) if sd == 0 else T(a + .03, 1.2 + t, z, rz=math.pi / 2) if sd == 1 else T(b - .03, 1.2 + t, z, rz=-math.pi / 2)
                        M.join(N, G)
            M.box(mid - .35, mid + .35, 1.6, 3.4, .02, .42, mats.get("flat", (.12, .05, .035), .5), ch=.05)
            guest(F, mid + .62, 2.7, -74, "g05", 29, does="bag")
            guest(F, a + .62, 3.9, 88, "g14", 71, does="shelf")
        M.obj("bay", sc, F, True)
        c = [(1, .84, .64), (1, .74, .48), (1, .78, .52), (1, .91, .78), (1, .78, .54)][i]
        light(sc, F, mid, d * .5, Z - .95 if i != 3 else Z - .1, w * .8, d * .8, c, [900, 950, 1300, 1050, 850][i])
