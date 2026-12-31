"""Between the galaxies, 28.95 to about 32.3 s: our wafer, thousands of others, the web, black space. Unit: one diameter of our wafer."""
import sys

import bpy
import numpy as np

from common import film, move
from cosmos import cast, wafer, wires
from cosmos.nodes import G, Num

SIZE = 2560                                                            # the finest detail is chosen for this width, at every size


def ramp(t, a, b):
    x = np.clip((t - a) / (b - a), 0, 1)
    return float(x * x * (3 - 2 * x))


def lights(sc, unit=1.0, sun=1.1, sky=.40):
    l = bpy.data.lights.new("SUN", "SUN")
    l.angle, l.color = np.radians(1.2), (1.0, .93, .84)
    if callable(sun):
        move.num(l, "energy", sun)
    else:
        l.energy = sun
    o = bpy.data.objects.new("SUN", l)
    from mathutils import Vector
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector(cast.SUN).to_track_quat("Z", "Y")
    sc.collection.objects.link(o)
    # space is black. Only mirrors see something: a wide soft light round the sun and a faint one across, as metal needs it
    w = bpy.data.worlds.new("SPACE")
    sc.world = w
    w.use_nodes = True
    g = G(w.node_tree)
    d = g.geo("Incoming")
    c = g.dot(d, tuple(-cast.SUN))                                      # Incoming points back along the ray
    e = g.dot(d, tuple(-cast.unit(np.array([-.75, -.45, .5]))))
    lobe = c.max(0.0) ** 14 * .85 + c.max(0.0) ** 3 * .10
    cool = e.max(0.0) ** 6 * .07
    col = g.vadd(g.scale((1.0, .88, .74), lobe), g.scale((.70, .82, 1.0), cool))
    cam = g.path("Is Camera Ray")
    n = g.new("ShaderNodeBackground")
    g.put(n.inputs[0], col)
    g.put(n.inputs[1], (1 - cam) * sky)
    o = g.new("ShaderNodeOutputWorld")
    g.t.links.new(n.outputs[0], o.inputs[0])


# Two small faults that the lead found in the rehearsal (12-30). A word of run.py, tidy=0: as before. 1: the wires are gold down to their feet, and the two dark discs close to the lens
# (cast.NEAR 1 and 2) that slid over plates and wires at 31.2 to 31.4 s are not built. 2: nor are the third one (cast.NEAR 0, over the
# wire beside the heart at 31.25 s) and LOOSE, a pale one of the grown web (over a gold wire and a small galaxy at the upper left, 31.37 to 31.43 s; yes of the lead). These four and one half
# of the heart are the only wafers that no wire holds. LOOSE counts for this universe only (cast.GONE stops the build if it is another one)
TIDY = 2
AWAY = {0: [], 1: [1, 2], 2: [0, 1, 2]}
LOOSE = 60475
T0, T1 = 28.66, 32.1                                                    # this place is built for all of these seconds at once, whichever is drawn first


def ways(x, s, place, t, unit=1.0, size=(2560, 1440)):
    """how far outside the middle of the picture the near edge of each is (1 = at the rim), distance along the view, place of the camera"""
    pos, r, u, f = cast.cam_axes(place, t)
    pos = pos / unit
    d = x - pos
    z = d @ f
    k = np.maximum(z, 1e-6) * film.HALF
    rad = s * .9
    e = np.maximum((np.abs(d @ r) - rad) / k, (np.abs(d @ u) - rad) / (k * size[1] / size[0]))
    return np.where(z > .02, e, 1e3), np.maximum(np.linalg.norm(d, axis=1), 1e-3), pos


def seen(e):
    """1 in the picture, 0 a good way outside: a wire comes softly when the wafer it hangs on comes"""
    return 1 - wires.soft(1.06, 1.30, e)


def both(a, b):
    """the larger of two, without a corner where they cross"""
    return (a ** 8 + b ** 8) ** .125


def OWN(s):
    """how strongly the lights of our own wafer shine. A first soft rise while the chip of `silicon` goes over (else the joined film sinks into the dark at 29.9 s), then the full light"""
    return .008 + both(.165 * ramp(s, 29.27, 30.10), .992 * ramp(s, 29.98, 30.65))


def HUES(s):
    """how strong its rainbow is, in the same way"""
    return .10 + both(.21 * ramp(s, 29.35, 30.10), .90 * ramp(s, 29.98, 30.5))


def GOLD(s):
    """how far the gold of our own wafer has run out (`own` in wires.Web.set). It begins to show at about 30.17 s and grows for a quarter of a second until it leaves the picture
    (yes of the lead, 12-30; before that it was there within three pictures: ramp(s, 30.15, 30.65))"""
    return min(both(.36 * ramp(s, 29.95, 30.55), ramp(s, 30.28, 30.72)), 1.0)


def FEET(s):
    """how much gold the wires keep above their welds (`foot` in wires.surface): only while one can see them, 30.95 to 31.6 s"""
    return ramp(s, 30.55, 30.95) * (1 - ramp(s, 31.6, 31.95))


def build(sc, t, q="draft"):
    from cosmos import block
    U = cast.all_wafers()
    tidy = int(next((w[5:] for w in sys.argv if w.startswith("tidy=")), TIDY))
    print("TIDY", tidy, flush=True)
    fpx = SIZE / 2 / film.HALF
    x, size = U["x"].astype(np.float64), U["size"].astype(np.float64)
    looks, most, ever = [], np.zeros(len(size)), np.linalg.norm(x, axis=1) < 16       # mirrors show what is behind the camera: keep the near ones
    for s in np.linspace(T0, T1, 61):
        e, d, pos = ways(x, size, "wafer", s)
        see = e < 1.06
        most = np.maximum(most, fpx * size / d * see)
        ever |= see
        looks.append((pos, seen(e)))
    away = [len(size) - len(cast.NEAR) + k for k in AWAY[tidy]] + [LOOSE] * (tidy > 1)
    ever[away], most[away] = False, 0                                    # neither the wafer nor the light round it
    idx = np.nonzero(ever)[0]
    print("wafers", len(idx), flush=True)
    look = block.look_at
    blue = lambda s: look(s)["blue"]
    m = wafer.surface(blue=blue, gain=1.55, thin=lambda s: ramp(s, 31.6, 32.05), own=lambda s: OWN(s), hues=lambda s: HUES(s))
    discs = wafer.build(sc, U, idx, most[idx], "WAFERS", m)
    bits = wafer.splinters(sc, U, m)
    glows = wafer.Halos(sc, U, np.nonzero((most > 9) & (U["work"] > .5))[0], wafer.halo_surface(blue))
    web = wires.Web(sc, U, wires.surface(blue, lambda s: look(s)["wires"], close=True, foot=FEET if tidy else 0.0), looks, fpx, feet=tidy > 0)
    balls = wires.Balls(sc, U, wires.gold())

    def in_picture(p):
        k = np.zeros(len(p), bool)
        for s in np.linspace(31.5, T1, 13):
            k |= ways(p, .1, "wafer", s)[0] < 1.06
        return k
    dust = wafer.Dust(sc, blue, need=in_picture)
    up = bpy.data.objects.new("UP", None)
    up.scale = (block.L,) * 3
    sc.collection.objects.link(up)
    cloud = block.web_volume(sc, up, block.L, lambda s: look(s)["web"])
    first = np.linalg.norm(cast.cam_axes("wafer", 31.15)[0])

    def far(s):
        """how far the camera is, 1 at 31.15 s"""
        return np.linalg.norm(cast.cam_axes("wafer", s)[0]) / first

    def step(s):
        e, d, pos = ways(x, size, "wafer", s)
        # Around 31.15 s it is a photograph of single things: a lens with depth, far ones weaker
        life = ramp(s, 30.0, 30.4) * (1 - ramp(s, 31.45, 31.9))
        px, weak = fpx * size / d, 1 + life * (np.clip(d / far(s) / 14, 1, 9) ** -.5 - 1)
        young, old, sheen = (U[k] * weak for k in ("young", "old", "sheen"))
        i = discs.idx
        discs.put(wafer.attributes(U, i, px[i], life, young[i], old[i], sheen[i]))
        discs.grow(np.maximum(1, wafer.WANT / px[i]))
        if bits:
            i = bits.idx
            bits.put(wafer.attributes(U, i, np.full(len(i), 60.0), life, young[i], old[i], sheen[i]))
        i = glows.i
        glows.set(pos, px[i], life, young[i], old[i])
        # `silicon` hands over at about 30.2 s: a dark chip without wires. Our galaxy lights up and its wires come in just after that
        own = GOLD(s)
        web.set(pos, seen(e), even=ramp(s, 31.7, 32.1), own=own, late=ramp(s, 30.75, 31.05), solid=ramp(s, 31.3, 31.6))
        balls.set(pos, wires.soft(.05, .30, own))
        dust.set(pos, fpx, look(s)["dust"])
        if cloud:                                                        # waits far away until the web begins to shine: an empty cloud costs as much as a full one
            cloud.location = (0, 0, 0 if look(s)["web"] > 1e-5 else -1e4)
    move.call(step)
    lights(sc)
    lens = lambda s: max(ramp(s, 30.25, 30.75) * (1 - ramp(s, 31.35, 31.75)), .003)
    soft = next((float(w[5:]) for w in sys.argv if w.startswith("near=")), 0.0)    # a test: near=.5 keeps the lens a little open until 32.05 s and looks farther away, so that only what passes close to it gets soft
    if soft:
        old = lens
        lens = lambda s: max(old(s), soft * ramp(s, 31.30, 31.55) * (1 - ramp(s, 31.93, 32.06)))
    sharp = lambda s: (4.3 + (8.0 * ramp(s, 31.30, 31.60) if soft else 0)) * far(s)
    return {"fstop": Num(lambda s: film.LENS * .001 / (.0075 * far(s) * lens(s))), "focus": Num(sharp)}
