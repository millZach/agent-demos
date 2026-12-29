"""The Ox's precise parts: the lens on its rails (0:35, 0:58) and the fuse-setter in the right palm (0:41)."""
import math

import bpy
import numpy as np

import kit
from kit import V, euler, frame, unit
from ox_kit import OP, Limb, fillet, rrect, smooth, spl

X, Y, Z = np.eye(3)
FL = np.stack([X, Z, -Y], 1)                                  # outlines in (x, z), pulled along y

# ==== EYE ============================================================================================
# Everything in the head frame: origin in the middle of the slit, x into the head, y = +Y, z up.
RIM = -.27                                                     # x of the front ring's face
SLIDE = 1.45                                                   # metres to each side
BLADES, IR_IN, IR_P, IR_OUT, IR_D, IR_CLOSE = 11, .262, .300, .395, .47, 43.
LAMP, LAMP_R = V(.520, .0518, -.0608), .0092                      # depth behind the ring, sideways, up; in the frame of the turning tube
GAZE = (-13., -4.)                                             # glass_tilt of 0:58: horizon just below the middle, sky above, village below, the Heron on the right

front_d = lambda r: -.127 + 1.4 - np.sqrt(1.96 - r * r) + .036 * (r / .472) ** 14        # 1.4 m radius: the whole valley (+-39 degrees), tight roll at the rim
back_d = lambda r: .010 + (.60 - np.sqrt(np.maximum(.36 - r * r, 0)))         # hollow behind: a wide-angle front lens


def element(p, d0, f, b, ra, rb, re, mat, seg=128, n=22, front=None):
    """Glass turned from two curves: front f(r) to radius ra, back b(r) to radius rb, ground edge at re."""
    r1, r2 = np.linspace(0, ra, n), np.linspace(rb, 0, n)
    if front:                                                  # rows crowd together where the rim rolls off
        r1 = ra * np.linspace(0, 1, n) ** .6
        p.lathe((RIM, 0, 0), X, [(d0 + f(r), r) for r in r1], seg, front)
    pr = ([] if front else [(d0 + f(r), r) for r in r1]) + [(d0 + f(ra), ra), (d0 + f(ra) + .004, re), (d0 + f(ra) + .004, re)]
    e = d0 + b(rb)
    pr += [(e - .004, re), (e - .004, re), (e, rb), (e, rb)] + [(d0 + b(r), r) for r in r2[1:]]
    p.lathe((RIM, 0, 0), X, pr, seg, mat)


def slot_screw(p, c, n, r=.011, mat='ox_ring', turn=None):
    """Cheese-head screw with a real slot."""
    R = frame(n, p.kit.rng.normal(0, 1, 3) if turn is None else turn)
    p.lathe(c, n, [(0, r * 1.02), (r * .35, r)], 24, mat)
    w = .16
    for s in (-1, 1):
        a0 = math.asin(w)
        a = np.linspace(a0, math.pi - a0, 13)
        o = np.stack([np.cos(a), np.sin(a) * s], 1) * r
        p.extr(o, r * .33, r * .72, R, c, r * .1, 1, mat)
    p.box(V(c) + unit(n) * r * .34, (r * 1.9, r * w * 2.2, r * .02), R, 0.0001, 'dark')


def eye(K, HEAD, O):
    J = lambda q: O + HEAD @ V(q)
    K.joint('look', O, axis=HEAD[:, 1], parent='headnod')                         # slides along its own z = the rail
    K.joint('glass', J((RIM + .05, 0, 0)), axis=HEAD[:, 0], x=HEAD[:, 1], parent='look')      # ball seat: the whole optical tube turns in the ring

    p = OP(K, 'rails', HEAD, O)
    for z in (-.30, .30):                                                           # two thick rails
        p.cyl((.10, -2.58, z), (.10, 2.58, z), .056, 44, .004, 'ox_rail')
        for y in (-2.42, 2.42):
            p.rbox((.13, y, z), (.24, .26, .24), None, .03, 3, None, 'steel')
            for e in (-1, 1):
                p.rivet((.005, y + e * .085, z + .08), -X, .017, 'ox_rivet', True)
    p.done('headnod')

    # ---- hollow behind the slit: dark, with real things in it
    p = OP(K, 'eyebox', HEAD, O)
    lp = lambda x, a, b, r: np.column_stack([np.full(32, x), rrect(-a, a, -b, b, r, 7)])[::-1]
    p.loft([lp(-.345, 2.24, .55, .15), lp(-.345, 2.60, .98, .1), lp(1.75, 2.60, .98, .1)], 'dark', (False, False))
    p.add(lp(1.75, 2.60, .98, .1), [tuple(range(32))], 'dark')
    p.rbox((.34, 0, -.62), (.07, 5.1, .05), None, .008, 2, None, 'steel')               # toothed rack
    for y in np.arange(-2.5, 2.5, .034):
        p.box((.298, y, -.62), (.022, .016, .05), None, .003, 'steel')
    for i, z in enumerate((.62, .70, .78)):                                            # contact bars, brass, on insulators
        p.box((1.05, 0, z), (.012, 5.0, .035), None, .003, 'brass')
    for y in np.linspace(-2.3, 2.3, 9):
        p.rbox((1.12, y, .70), (.12, .07, .26), None, .015, 2, None, 'rubber')
    rng = K.rng
    for y in (-2.1, -1.55, -1.0, 1.05, 1.6, 2.15):                                      # frames and braces on the back wall
        p.rbox((1.55, y, 0), (.3, .10, 1.9), None, .015, 2, None, 'paint_dark')
        for z in (-.7, -.2, .35):
            p.rivet((1.40, y, z + rng.uniform(-.03, .03)), -X, .02, 'ox_rivet')
    p.rbox((1.45, 0, .12), (.12, 5.1, .16), None, .015, 2, None, 'paint_dark')
    p.rbox((1.45, 0, -.62), (.2, 5.1, .10), None, .015, 2, None, 'paint_dark')
    for k, (y0, y1, z) in enumerate(((-2.55, 2.5, .38), (-2.55, 1.4, .46), (-1.8, 2.5, .30))):
        n = 11
        t = np.linspace(0, 1, n)
        p.cable(np.stack([np.full(n, 1.36 + .02 * k), y0 + (y1 - y0) * t, z - .10 * np.sin(t * math.pi * 3) ** 2 + rng.normal(0, .01, n)], 1), .022 - .003 * k, 10, 'rubber', 4)
    for y, z in ((-1.75, -.25), (1.3, -.2), (2.0, .05)):
        p.rbox((1.32, y, z), (.22, .34, .42), None, .03, 3, None, 'paint_dark')
        for a in (-.13, .13):
            for b in (-.17, .17):
                slot_screw(p, V(1.21, y + a, z + b), -X, .012, 'steel')
        p.cable([V(1.3, y, z - .2), V(1.25, y + .05, z - .4), V(1.4, y + .2, z - .5)], .018, 8, 'rubber')
    p.done('headnod')

    # ---- carriage: clamps on the rails, big worn ring, lens tube
    p = OP(K, 'carriage', HEAD, O)
    for s in (-1, 1):
        p.rbox((.075, s * .655, 0), (.17, .125, .98), None, .016, 3, None, 'ox_ring')        # bracket plate beside the ring
        p.rbox((-.005, s * .665, 0), (.035, .165, 1.02), None, .010, 2, None, 'ox_ring')
        for z in (-.30, .30):
            p.rbox((.10, s * .78, z), (.19, .15, .19), None, .022, 3, None, 'ox_ring')
            p.ring((.10, s * .86, z), Y, .082, .057, .03, 36, .004, 'steel')
            for e in (-1, 1):
                p.rivet((.006, s * .78, z + e * .062), -X, .0125, 'ox_rivet', True)
        for z in (-.455, -.17, 0, .17, .455):
            p.rivet((-.021, s * .685, z), -X, .0165, 'ox_rivet', True)
        p.rbox((-.01, s * .765, .095), (.05, .05, .11), None, .008, 2, None, 'ox_ring')
        slot_screw(p, V(-.035, s * .765, .12), -X, .013)
        p.rbox((-.005, s * .762, -.10), (.04, .055, .075), None, .008, 2, None, 'steel')
        for z in (-.30, .30):                                                             # rollers on the rail
            p.cyl((.10 + .087, s * .78, z - .1), (.10 + .087, s * .78, z + .1), .03, 24, .005, 'steel')
    p.lathe((RIM, 0, 0), X, [(.24, .499), (.0, .499), (.0, .499), (-.012, .503), (-.017, .510), (-.019, .522), (-.019, .522), (-.013, .526), (-.013, .526), (-.013, .532), (-.013, .532), (-.021, .537),
                             (-.023, .548), (-.019, .560), (-.008, .571), (.006, .577), (.02, .580), (.02, .580), (.125, .580), (.125, .580), (.13, .572), (.13, .572), (.145, .572), (.145, .572), (.15, .580), (.15, .580),
                             (.25, .580), (.25, .580), (.262, .570), (.262, .570), (.262, .515), (.262, .515), (1.30, .515), (1.30, .515), (1.32, .49), (1.32, 0)], 160, 'ox_ring')
    p.lathe((RIM, 0, 0), X, [(1.29, 0), (1.29, .4985), (1.29, .4985), (.02, .4985)], 128, 'ox_baffle')                 # black lining behind the gap of the ball seat
    for i in range(10):
        a = 2 * math.pi * (i + .37) / 10
        slot_screw(p, V(RIM - .0225, .549 * math.cos(a), .549 * math.sin(a)), -X, .0085)
    p.done('look')

    # optical tube seen from the front: a light trap of matt black steps, each with a dull thin lip
    p = OP(K, 'tube', HEAD, O)
    ds = [(.165, .434), (.20, .416), (.235, .398), (.27, .381), (.305, .365), (.34, .349), (.40, .338), (.425, .318), (.445, .300), (.46, .272)]
    for k, (d, r) in enumerate(ds):
        rn = ds[k - 1][1] if k else .470
        p.lathe((RIM, 0, 0), X, [(d + .002, r), (d + .002, rn)], 128, 'ox_baffle')         # step facing us
        dn = ds[k + 1][0] if k + 1 < len(ds) else .455
        p.lathe((RIM, 0, 0), X, [(max(dn, d + .003), r + .003), (d + .002, r)], 128, 'ox_baffle')
        p.lathe((RIM, 0, 0), X, [(d + .002, r - .0016), (d - .0015, r + .0004), (d - .0015, r + .0040), (d + .002, r + .0045)], 128, 'ox_lip')
    p.lathe((RIM, 0, 0), X, [(.505, .30), (.505, .42)], 96, 'ox_baffle')                      # behind the iris
    ds = [(.505, .300), (.55, .292), (.60, .284), (.65, .276), (.70, .268), (.76, .260), (.82, .250), (.89, .240), (.96, .230), (1.04, .215), (1.12, .20)]
    for k in range(len(ds) - 1):
        (d, r), (e, q) = ds[k], ds[k + 1]
        p.lathe((RIM, 0, 0), X, [(e, r), (d, r)], 96, 'ox_baffle')
        p.lathe((RIM, 0, 0), X, [(e, q), (e, r)], 96, 'ox_baffle')
        p.lathe((RIM, 0, 0), X, [(e, q - .0012), (e - .0015, q), (e - .0015, q + .003)], 96, 'ox_lip')
    p.lathe((RIM, 0, 0), X, [(1.12, 0), (1.12, .20)], 96, 'ox_baffle')
    p.lathe((RIM, 0, 0), X, [(1.10, .0), (1.10, .06), (1.10, .06), (1.12, .065)], 48, 'ox_blade')       # sensor plate far behind
    p.done('glass')

    p = OP(K, 'lens_inner', HEAD, O)
    element(p, .355, lambda r: -.030 + r * r / 3.2, lambda r: .030 - r * r / 7., .325, .325, .343, 'ox_glass_in', 112, 14)
    element(p, .640, lambda r: -.012 + r * r / 1.9, lambda r: .020 + r * r / 5., .245, .245, .262, 'ox_glass_in', 96, 12)
    p.done('glass')

    p = OP(K, 'lens_front', HEAD, O)
    element(p, 0., front_d, back_d, .4615, .385, .4635, 'ox_glass', 224, 52, 'ox_mirror')
    p.done('glass')
    p = OP(K, 'lens_ring', HEAD, O)                                                         # seat that turns with the front glass
    ball = [(.05 + d, math.sqrt(.4925 ** 2 - d * d)) for d in np.linspace(-.062, .115, 14)]                      # turns inside the big ring like an eyeball
    p.lathe((RIM, 0, 0), X, [(.006, .4622), (-.0075, .4635), (-.0095, .4660), (-.0095, .4660), (-.0115, .4675), (-.0115, .4720), (-.0095, .4735), (-.0095, .4735), (-.0085, .4800), (-.0085, .4800)] + [(ball[0][0], ball[0][1] - .0015), ball[0], ball[0]] + ball[1:] + [(.167, .468), (.167, .39)], 192, 'ox_ring2')
    p.lathe((RIM, 0, 0), X, [(-.002, .4600), (-.0062, .4610), (-.0062, .4635), (-.0040, .4645)], 192, 'rubber')
    for i in range(6):
        a = 2 * math.pi * (i + .2) / 6
        d = V(0, math.cos(a), math.sin(a))
        p.box(V(RIM - .0105, 0, 0) + d * .4697, (.006, .016, .0045), np.stack([X, np.cross(d, X), d], 1), .0008, 'dark')
    p.done('glass')

    # ---- iris: eleven thin blades, each turns about its own pin; they lie like a fan, never in one plane
    P0 = V(RIM + IR_D, 0, 0)
    for i in range(BLADES):
        a0 = 2 * math.pi * i / BLADES
        Q = np.stack([X, V(0, math.cos(a0), math.sin(a0)), V(0, -math.sin(a0), math.cos(a0))], 1)      # x in, y to the pin
        piv = P0 + Q @ V(0, IR_P + .012, 0)
        K.joint(f'iris_{i + 1}', J(piv), axis=HEAD[:, 0], parent='glass')
        p = OP(K, f'iris_{i + 1}', HEAD @ Q, J(P0))
        t = np.radians(np.linspace(-9, 152, 30))
        w = np.minimum(1, np.minimum((t - t[0]) / .22, (t[-1] - t) / .5)) ** .5
        mid, half = (IR_IN + IR_OUT) / 2, (IR_OUT - IR_IN) / 2
        lift = .0245 * np.degrees(t) / 180
        rows = []
        for off, dd in ((-1, .0), (-.985, -.0007), (.985, -.0007), (1, .0), (.985, .0007), (-.985, .0007)):
            r = mid + off * half * np.maximum(w, .12)
            rows.append(np.stack([lift + dd, r * np.cos(t), r * np.sin(t)], 1))
        p.loft(np.array(rows).transpose(1, 0, 2)[:, ::-1], 'ox_blade')
        p.cyl(V(-.0015, IR_P + .012, 0), V(.006, IR_P + .012, 0), .006, 12, .001, 'steel')
        p.done(f'iris_{i + 1}')

    # ---- the small signal lamp, off by default: one round point deep in the tube, facing the camera of 0:58
    q = V(RIM + LAMP[0], LAMP[1], LAMP[2])
    ax = unit(V(-1, -.08, .06))
    k = LAMP_R
    p = OP(K, 'lamp_socket', HEAD, O)
    p.lathe(q - ax * .030, ax, [(-.03, 0), (-.03, k * 1.2), (0, k * 1.3), (.026, k * 1.45), (.026, k * 1.45), (.032, k * 1.4), (.032, k * 1.06), (.032, k * 1.06), (.026, k * 1.05)], 40, 'ox_blade')
    p.beam(q - ax * .045, V(RIM + LAMP[0] + .02, LAMP[1] * 1.3, -.29), .016, .010, mat='ox_baffle')
    p.done('glass')
    p = OP(K, 'lamp', HEAD, O)
    t = np.linspace(0, math.pi / 2, 10)
    p.lathe(q, ax, [(-.004, k)] + [(.0022 * math.sin(b), k * math.cos(b)) for b in t], 48, 'ox_lamp')      # flat round lens: a disc from every side
    p.done('glass')

    drops(K, HEAD, O)


CLEAR = ((0., -.025, .06), (-.13, .13, .11), (-.05, .12, .07))                            # no drops over the lamp and the sky where the sock is mirrored


def drops(K, HEAD, O):
    """Water as geometry: on the front glass, on the ring and hanging from the rails."""
    g = np.random.default_rng(41)

    def bead(p, c, n, down, r, h, run=1., seg=14, rows=6):
        f = np.stack([down, np.cross(n, down), n], 1)
        a = np.arange(seg) * 2 * math.pi / seg
        w = 1 + g.uniform(.02, .12) * np.cos(2 * a + g.uniform(0, 6)) + g.uniform(0, .07) * np.cos(3 * a + g.uniform(0, 6))
        out = []
        for q in np.linspace(0, 1, rows + 1)[:-1]:
            k = math.sqrt(max(0, 1 - q ** 2.2))
            x = r * k * w * np.cos(a)
            x = np.where(x < 0, x * run, x) + r * .10 * q
            out.append(np.stack([x, r * k * w * np.sin(a) * (1 - .35 * (run > 1.5) * (np.cos(a) < 0) * np.abs(np.cos(a))), np.full(seg, h * q - .0003)], 1))
        out.append(np.stack([.02 * r * np.cos(a) + r * .1, .02 * r * np.sin(a), np.full(seg, h)], 1))
        p.loft(np.array(out) @ f.T + c, 'ox_water', (True, True))
    p = OP(K, 'drops', HEAD, O)
    pts = []

    def place(r, tries=60):
        for _ in range(tries):
            q, a = .446 * math.sqrt(g.uniform()), g.uniform(0, 2 * math.pi)
            y, z = q * math.cos(a), q * math.sin(a)
            if g.uniform() < (.35 + .65 * (q / .43) ** 2) * (1.15 if z > 0 else .8) and all((y - b) ** 2 + (z - c) ** 2 > (r + d) ** 2 * 1.5 for b, c, d in pts) \
                    and all((y - b) ** 2 + (z - c) ** 2 > (d + r) ** 2 for b, c, d in CLEAR):
                pts.append((y, z, r))
                return y, z
        return None
    e = 1e-4
    for i in range(330):
        r = float(np.clip(np.exp(g.normal(-5.9, .62)), .0008, .0105)) if i > 34 else g.uniform(.0055, .0115)
        s = place(r)
        if s is None:
            continue
        y, z = s
        q = math.hypot(y, z)
        slope = (front_d(q + e) - front_d(max(q - e, 0))) / (e + min(q, e))
        n = unit(V(-1, slope * y / max(q, 1e-6), slope * z / max(q, 1e-6)))
        dn = unit(-Z - n * (-Z @ n))
        bead(p, V(RIM + front_d(q), y, z), n, dn, r, r * g.uniform(.42, .62), g.uniform(1., 1.35) if r < .006 or g.uniform() < .6 else g.uniform(1.8, 4.5))
    p.done('glass')
    p = OP(K, 'drops_ring', HEAD, O)
    for i in range(150):
        a = g.uniform(0, 2 * math.pi)
        r = float(np.clip(np.exp(g.normal(-5.9, .5)), .001, .007))
        d = V(0, math.cos(a), math.sin(a))
        if g.uniform() < .55:
            c, n = V(RIM - .0225, 0, 0) + d * g.uniform(.541, .556), unit(-X + d * .1)
        else:
            c, n = V(RIM + .001, 0, 0) + d * g.uniform(.566, .572), unit(-X + d * 1.0)
        bead(p, c, n, unit(-Z - n * (-Z @ n)), r, r * .5, 1.2, 12, 4)
    for i in range(16):                                                                     # hanging from the ring's lowest edge
        a = math.radians(270 + g.normal(0, 16))
        r = g.uniform(.004, .008)
        c = V(RIM + g.uniform(.03, .10), .580 * math.cos(a), .580 * math.sin(a))
        bead(p, c, V(0, math.cos(a), math.sin(a)), X, r, r * g.uniform(.9, 1.5), 1., 12, 6)
    p.done('look')
    p = OP(K, 'drops_rail', HEAD, O)
    for z in (-.30, .30):
        for i in range(70):
            y = g.uniform(-2.2, 2.2)
            r = float(np.clip(np.exp(g.normal(-5.2, .35)), .003, .009))
            bead(p, V(.10, y, z - .056), -Z, X, r * .8, r * g.uniform(.8, 1.6), 1., 12, 6)
        for i in range(160):
            y, a = g.uniform(-2.2, 2.2), math.radians(g.uniform(95, 200))
            n = V(math.cos(a), 0, math.sin(a))
            r = float(np.clip(np.exp(g.normal(-6., .5)), .001, .005))
            bead(p, V(.10, y, z) + n * .056, n, unit(-Z - n * (-Z @ n) + X * 1e-4), r, r * .5, 1.2, 10, 4)
    p.done('headnod')


def look(K, s):
    K.turn('look', slide=(0, 0, float(np.clip(s, -1, 1)) * SLIDE))


def glass_tilt(K, x=None, y=None):
    """Turns the optical tube with its front glass in the ball seat; without numbers: the gaze of the last shot."""
    x, y = GAZE if x is None else (x, y or 0.)
    k = min(1., 13.7 / max(math.hypot(x, y), 1e-6))                     # more would run the tube into the ring
    K.turn('glass', x=-x * k, y=-y * k)


def iris(K, t):
    t = float(np.clip(t, 0, 1))
    r = .035 + (IR_IN - .035) * t                              # opening radius, even to the eye
    a = 2 * math.degrees(math.asin((IR_IN - r) / (2 * (IR_P + .012))))
    for i in range(BLADES):
        K.turn(f'iris_{i + 1}', a)


def lamp(K, v):
    m = bpy.data.materials.get('ox_lamp')
    if m:
        m.node_tree.nodes['strength'].outputs[0].default_value = v


# ==== FUSE-SETTER ======================================================================================
# Hand frame: x out of the palm, y towards the thumb, z towards the fingers; origin in the wrist.
# A telescope of bare steel lies along the palm behind two small doors, swings out about a pin at its root,
# then runs out in five stages. At its end: dial ring, hub and three thin jointed jaws.
BASE = V(.16, 0, 1.12)
STAGES = ((.0625, .74), (.0515, .62), (.0415, .62), (.0325, .62), (.0240, .60))             # radius, tube length
STEP = .47                                                       # each of the four inner stages runs out this far
KNEE, HUB = 2.722, 2.782                                         # wrist hinge and jaw hub, metres from the pivot when out
OUT_ANGLE = 62.                                                  # out: this many degrees from the fingers' direction
BAY = (.90, 2.93, .35)
JAW_DIR = V(math.sin(math.radians(OUT_ANGLE)), 0, math.cos(math.radians(OUT_ANGLE)))
# jaw linkage in its own plane (r from the axis, z forward), measured from the hub: pin, elbow, tip
J_PIN, J_ELB, J_IN, J_LEN, PAD = V(.030, 0, 0), V(.066, 0, .082), math.radians(24.6), .164, .1415
J_TIP = J_ELB + J_LEN * V(-math.sin(J_IN), 0, math.cos(J_IN))
TIP = HUB + J_TIP[2]                                             # pivot to jaw tips when out
GRAB = J_TIP[2] - .010                                           # middle of the ridged pads, from the hub
PADW = .0048                                                     # half width of a pad


def pad_line(t):
    """Gripping face of a jaw opened by t: two points (r, z) in the plane of the jaw, measured from the hub."""
    a, b = math.radians(24 * t), math.radians(-5 * t)
    rot = lambda q, c, w: c + np.array([(q - c)[0] * math.cos(w) + (q - c)[1] * math.sin(w), (q - c)[1] * math.cos(w) - (q - c)[0] * math.sin(w)])
    d, o = np.array([-math.sin(J_IN), math.cos(J_IN)]), np.array([math.cos(J_IN), math.sin(J_IN)])
    e, p = J_ELB[[0, 2]], J_PIN[[0, 2]]
    out = []
    for v in (PAD + .001, J_LEN - .002):
        q = e + d * v + o * (-.0051 + math.tan(J_IN) * (v - PAD))                    # tops of the ridges
        out.append(rot(rot(q, e, b), p, a))
    return np.array(out)


def close_on(points):
    """points: surface points of the held thing in the frame of the hub. -> opening of each jaw that just touches it."""
    out = []
    for k in range(3):
        q = 2 * math.pi * k / 3 + math.pi / 2
        u, w, z = points @ V(math.cos(q), math.sin(q), 0), points @ V(-math.sin(q), math.cos(q), 0), points[:, 2]
        lo, hi = 0., 1.
        for _ in range(30):
            t = (lo + hi) / 2
            (r0, z0), (r1, z1) = pad_line(t)
            m = (np.abs(w) < PADW) & (z > z0) & (z < z1)
            hit = m.any() and (u[m] > r0 + (z[m] - z0) / (z1 - z0) * (r1 - r0)).any()
            lo, hi = (t, hi) if hit else (lo, t)
        out.append(hi)
    return out


def bar(p, a, b, w, t, side, ra, rb, mat='ox_fine', neck=.72):
    """Forged flat link from a to b with a round eye at each end; w wide in the plane, t thick along 'side'."""
    a, b, side = V(a), V(b), unit(side)
    d, L = unit(b - a), np.linalg.norm(V(b) - V(a))
    M = np.stack([np.cross(side, d), d, side], 1)
    o = [(ra * math.cos(q), ra * math.sin(q)) for q in np.linspace(math.pi * 1.08, math.pi * 1.92, 11)]
    o += [(w / 2, ra * 1.25), (w / 2 * neck, L * .5), (w / 2, L - rb * 1.25)]
    o += [(rb * math.cos(q), L + rb * math.sin(q)) for q in np.linspace(math.pi * .08, math.pi * .92, 11)]
    o += [(-w / 2, L - rb * 1.25), (-w / 2 * neck, L * .5), (-w / 2, ra * 1.25)]
    p.extr(np.array(o), -t / 2, t / 2, M, a, min(t, w) * .16, 2, mat)


def pin(p, c, side, h, r, mat='ox_polish', cap=1.55):
    """Hinge pin with a turned head on both sides."""
    c, side = V(c), unit(side)
    p.cyl(c - side * h, c + side * h, r, 20, r * .1, mat)
    for s in (-1, 1):
        p.lathe(c + side * s * h * .86, side * s, [(0, r * cap), (h * .16, r * cap), (h * .16, r * cap), (h * .24, r * cap * .86), (h * .24, r * .62), (h * .24, r * .62), (h * .18, r * .5), (h * .18, 0)], 20, 'ox_fine')


def setter_build(K, R, P):
    J = lambda q: P + R @ V(q)
    par = 'yaw_R'
    z0, z1, bw = BAY
    for s, n in ((1, 'a'), (-1, 'b')):                               # two small doors
        K.joint('door_' + n, J((.652, s * (bw + .012), 0)), axis=R[:, 2], parent=par)
        p = OP(K, 'door_' + n, R, P)
        q = rrect(.012, bw - .006, z0 + .015, z1 - .015, .035, 4)
        M = np.stack([s * Y, Z, X], 1)
        p.extr(q, .604, .650, M, (0, 0, 0), .008, 2, 'paint')
        p.extr(rrect(.05, bw - .05, z0 + .07, z1 - .07, .03, 4), .590, .606, M, (0, 0, 0), .005, 2, 'ox_bay')
        for z in np.linspace(z0 + .10, z1 - .10, 9):
            p.rivet((.650, s * (bw - .045), z), X, .013, 'ox_rivet', True)
            p.rivet((.650, s * .045, z), X, .010, 'ox_rivet', True)
        for z in (z0 + .22, (z0 + z1) / 2, z1 - .22):
            p.cyl((.652, s * (bw + .012), z - .10), (.652, s * (bw + .012), z + .10), .016, 16, .003, 'ox_fine')
        p.done('door_' + n)

    p = OP(K, 'set_foot', R, P)                                       # bearing in the floor of the bay
    p.rbox(BASE + V(-.155, 0, -.01), (.05, .34, .34), None, .012, 2, None, 'ox_fine')
    for s in (-1, 1):
        o = fillet([(-.15, -.13), (-.15, .13), (.0, .085), (.075, .05), (.085, 0), (.075, -.05), (.0, -.085)], .03, 4)
        p.extr(o, -s * .108 - .014, -s * .108 + .014, FL, BASE, .003, 2, 'ox_fine')
        p.lathe(BASE + Y * s * .122, Y * s, [(0, .046), (.008, .046), (.008, .046), (.011, .043), (.011, .043), (.011, .028), (.011, .028), (.020, .027), (.020, .027), (.022, .024), (.022, 0)], 40, 'ox_brass')
        for b in (.09, -.09):
            slot_screw(p, BASE + V(-.115, s * .122, b), Y * s, .008, 'ox_fine')
    for a in (-.13, .13):
        for b in (-.13, .11):
            slot_screw(p, BASE + V(-.130, a, b), X, .010, 'ox_fine')
    for z in (1.75, 2.35):                                              # rests for the folded tube, felt-lined
        p.extr(fillet([(-.11, -.04), (-.085, -.04), (-.085, .0), (.085, .0), (.085, -.04), (.11, -.04), (.11, .13), (-.11, .13)], .012, 2), z - .02, z + .02, np.stack([Y, -X, Z], 1), V(.09, 0, 0), .003, 1, 'ox_fine')
    p.cable([V(.02, -.26, 1.0), V(.03, -.24, 1.5), V(.02, -.27, 2.1), V(.03, -.25, 2.8)], .014, 10, 'rubber')
    p.cable([V(.02, -.22, 1.0), V(.03, -.205, 1.5), V(.02, -.23, 2.1), V(.03, -.21, 2.8)], .009, 10, 'ox_brass')
    p.done(par)

    # stages, built out to full length along the swing arm's z; stowed they sit inside each other
    K.joint('set_1', J(BASE), axis=R[:, 1], parent=par)
    par, end = 'set_1', 0.
    for i, (r, L) in enumerate(STAGES):
        a0 = 0. if i == 0 else end - .14                                 # tube starts inside the one before
        if i:
            K.joint(f'set_{i + 1}', J(BASE), axis=R[:, 2], parent=par)
            par = f'set_{i + 1}'
        end = (.0 if i == 0 else start) + (L if i == 0 else STEP + .055)
        start = end - .055 if i else L - .055
        end = L if i == 0 else start + .055
        p = OP(K, f'set_{i + 1}', R, J(BASE))
        if i == 0:
            p.cyl((0, -.092, 0), (0, .092, 0), .062, 48, .005, 'ox_fine')
            p.cyl((0, -.135, 0), (0, .135, 0), .026, 28, .003, 'ox_polish')
            T = Limb([(-.02, 0, 0, .14, .172, 5), (.05, 0, 0, .150, .160, 5), (.12, 0, 0, .148, .142, 3.2), (.17, 0, 0, .140, .140, 2)])
            T.solid(p, -.02, .17, nu=40, nz=8, mat='ox_fine', r=.004)
            for k in range(10):
                q = 2 * math.pi * (k + .5) / 10
                slot_screw(p, V(.0585 * math.cos(q), .0585 * math.sin(q), .172), Z, .0045, 'ox_fine')
            p.lathe((0, 0, 0), Z, [(.168, .069), (.174, .069), (.174, .069), (.176, .066), (.176, r), (.176, r), (L - .02, r)], 96, 'ox_fine')
        else:
            p.lathe((0, 0, 0), Z, [(a0, 0), (a0, r), (end - .02, r)], 80, 'ox_polish')
        # knurled collar at the outer end of each tube, with a brass wiper ring in front
        c, w = r + .0085 - .0008 * i, .034 - .003 * i
        z = end - w - .012
        inner = STAGES[i + 1][0] + .0006 if i < 4 else 0
        p.lathe((0, 0, 0), Z, [(z - .012, r), (z - .012, c - .003), (z - .010, c - .001), (z - .010, c - .001), (z - .003, c - .001), (z - .003, c - .004), (z, c - .004), (z, c - .0008), (z + w, c - .0008), (z + w, c - .004), (z + w + .003, c - .004),
                               (z + w + .003, c - .001), (z + w + .010, c - .001), (z + w + .010, c - .001), (z + w + .012, c - .003), (z + w + .012, c - .003), (z + w + .012, inner + .003)], 96, 'ox_fine')
        n = int(2 * math.pi * c / .0040)
        for k in range(n):
            q = 2 * math.pi * k / n
            d = V(math.cos(q), math.sin(q), 0)
            p.box(d * (c - .0003) + Z * (z + w / 2), (.0021, .0021, w - .002), np.stack([d, np.cross(Z, d), Z], 1) @ euler(0, 0, 45), .0004, 'ox_fine')
        if i < 4:
            p.lathe((0, 0, 0), Z, [(end, inner + .0032), (end + .003, inner + .0026), (end + .004, inner + .0006), (end + .004, inner), (end - .01, inner)], 64, 'ox_brass')
        p.done(par)
    TOOL = end                                                           # here the last tube ends (measured from the pivot)

    # small wrist: dial ring with a worn scale that rolls, a hinge, a hub that spins
    K.joint('set_roll', J(BASE), axis=R[:, 2], parent=par)
    p = OP(K, 'set_dial', R, J(BASE))
    z, r = TOOL, STAGES[4][0]
    a, b = z + .006, z + .036
    p.lathe((0, 0, 0), Z, [(z, 0), (z, r + .005), (z + .001, r + .0065), (z + .001, r + .0065), (z + .005, r + .0065), (z + .005, r + .0065), (a, .0375), (a, .0375), (a + .0015, .039), (a + .0015, .039), (a + .005, .0395), (a + .005, .0395), (b - .003, .0320), (b - .003, .0320), (b, .0305), (b, 0)], 120, 'ox_dial')
    slope = unit(V(-(.0395 - .0320), 0, (b - .003) - (a + .005)))
    Ls = np.linalg.norm(V(.0395 - .0320, 0, (b - .003) - (a + .005)))
    for i in range(60):
        q = 2 * math.pi * i / 60
        d = V(math.cos(q), math.sin(q), 0)
        L = Ls * (.74 if i % 5 == 0 else .40)
        al = d * slope[0] + Z * slope[2]
        nn = np.cross(np.cross(d, Z), al)
        nn = nn if nn @ d > 0 else -nn
        m = d * .0395 + Z * (a + .005) + al * (L / 2 + .0008)
        p.box(m + nn * .00003, (.0003, .0008 if i % 5 == 0 else .0005, L), np.stack([nn, np.cross(al, nn), al], 1), .00008, 'ox_scale')
    p.lathe((0, 0, 0), Z, [(b - .001, .0285), (b + .006, .0285), (b + .006, .0285), (b + .0075, .0265), (b + .0075, 0)], 72, 'ox_fine')
    for s in (-1, 1):                                                       # fork
        o = fillet([(-.0185, b + .005), (.0185, b + .005), (.0165, KNEE - .012), (.0155, KNEE + .006), (.009, KNEE + .0155), (-.009, KNEE + .0155), (-.0155, KNEE + .006), (-.0165, KNEE - .012)], .005, 4)
        p.extr(o, -s * .0185 - .0035, -s * .0185 + .0035, FL, (0, 0, 0), .001, 2, 'ox_fine')
    pin(p, Z * KNEE, Y, .0245, .0062)
    p.done('set_roll')
    K.joint('set_wrist', J(BASE + Z * KNEE), axis=R[:, 1], parent='set_roll')
    K.joint('set_spin', J(BASE + Z * KNEE), axis=R[:, 2], parent='set_wrist')
    p = OP(K, 'set_knuckle', R, J(BASE))
    p.cyl(Z * KNEE - Y * .0142, Z * KNEE + Y * .0142, .0138, 40, .0012, 'ox_fine')
    p.lathe((0, 0, 0), Z, [(KNEE, 0), (KNEE, .0118), (KNEE + .018, .0118), (KNEE + .018, .0118), (KNEE + .020, .0195), (KNEE + .020, .0195), (KNEE + .021, .0205), (KNEE + .021, .0205), (KNEE + .0245, .0205), (KNEE + .0245, 0)], 56, 'ox_fine')
    p.done('set_wrist')
    p = OP(K, 'set_head', R, J(BASE))
    b = KNEE + .025
    p.lathe((0, 0, 0), Z, [(b, 0), (b, .0245), (b + .001, .0262), (b + .001, .0262), (b + .008, .0262), (b + .008, .0262), (b + .010, .0215), (b + .010, .0215), (HUB - .012, .0185), (HUB - .012, .0185), (HUB + .006, .0185), (HUB + .006, .0185), (HUB + .009, .0155), (HUB + .009, .010), (HUB + .009, .010), (HUB + .022, .0085), (HUB + .024, .006), (HUB + .024, 0)], 72, 'ox_fine')
    for i in range(6):
        q = 2 * math.pi * (i + .5) / 6
        d = V(math.cos(q), math.sin(q), 0)
        slot_screw(p, d * .0260 + Z * (b + .0045), d, .0022, 'ox_fine')
    for k in range(3):
        q = 2 * math.pi * k / 3 + math.pi / 2
        F = np.stack([V(math.cos(q), math.sin(q), 0), V(-math.sin(q), math.cos(q), 0), Z], 1)
        c = F @ J_PIN + Z * HUB
        for s in (-1, 1):                                                   # lugs of the hub
            o = fillet([(.012, -.012), (.026, -.013), (.0375, -.004), (.0375, .004), (.030, .0085), (.012, .010)], .004, 3)
            p.extr(o, -s * .0082 - .0017, -s * .0082 + .0017, F @ FL, Z * HUB, .0005, 2, 'ox_fine')
        pin(p, c, F[:, 1], .0122, .0030)
        for s in (-1, 1):                                                   # small eye further back for the pull rod
            o = fillet([(.018, -.040), (.030, -.040), (.041, -.033), (.041, -.027), (.030, -.022), (.018, -.022)], .004, 3)
            p.extr(o, -s * .0055 - .0011, -s * .0055 + .0011, F @ FL, Z * HUB, .0004, 1, 'ox_fine')
    p.done('set_spin')

    # jaws: upper link outwards, lower link inwards to a slim ridged tip, pull rod beside the upper link
    for k in range(3):
        q = 2 * math.pi * k / 3 + math.pi / 2
        F = np.stack([V(math.cos(q), math.sin(q), 0), V(-math.sin(q), math.cos(q), 0), Z], 1)
        G, at = R @ F, J(BASE) + R @ (Z * HUB)
        K.joint(f'jaw_{k + 1}', at + G @ J_PIN, axis=G[:, 1], parent='set_spin')
        K.joint(f'jawtip_{k + 1}', at + G @ J_ELB, axis=G[:, 1], parent=f'jaw_{k + 1}')
        p = OP(K, f'jaw_{k + 1}', G, at)
        bar(p, J_PIN, J_ELB, .0105, .0100, Y, .0066, .0068)
        for s in (-1, 1):                                                       # fork at the elbow
            bar(p, J_PIN * .32 + J_ELB * .68 + Y * s * .0066, J_ELB + Y * s * .0066, .0092, .0030, Y, .0040, .0068)
        pin(p, J_ELB, Y, .0108, .0028)
        pin(p, J_PIN * .42 + J_ELB * .58, Y, .0066, .0014, 'ox_brass', 1.5)
        u = unit(np.cross(Y, J_ELB - J_PIN))
        u = u if u[0] > 0 else -u
        a, b = J_PIN + u * .0098 + V(0, 0, .004), J_ELB + u * .0090 - unit(J_ELB - J_PIN) * .012
        p.cyl(a, b, .0017, 12, .0003, 'ox_polish')
        p.cyl(a * .8 + b * .2, a * .35 + b * .65, .0026, 14, .0004, 'ox_brass')
        for c in (a, b):
            p.cyl(c - Y * .0042, c + Y * .0042, .0030, 14, .0005, 'ox_fine')
            p.beam(c, c - u * .0085, .0036, .0030, unit(J_ELB - J_PIN), .0004, 'ox_fine')
        p.done(f'jaw_{k + 1}')

        p = OP(K, f'jawtip_{k + 1}', G, at)
        d, L = unit(J_TIP - J_ELB), np.linalg.norm(J_TIP - J_ELB)
        M = np.stack([np.cross(Y, d), Y, d], 1)                                  # x outwards, z along the finger
        L = J_LEN
        s = np.array([.010, .03, .06, .10, .125, PAD - .0015, PAD, L - .010, L - .004, L])
        thk = np.array([.0105, .0098, .0088, .0078, .0072, .0066, .0078, .0064, .0054, .0034])
        wid = np.array([.0104, .0100, .0096, .0092, .0090, .0090, .0098, .0096, .0088, .0070])
        inn = np.array([-.0052, -.0050, -.0046, -.0042, -.0038, -.0032, -.0044, -.0044, -.0042, -.0030])
        kink = lambda v: math.tan(J_IN) * max(0., v - PAD)                           # the pad runs parallel to the axis
        fi, ft, fw = (lambda v: float(np.interp(v, s, inn)) + kink(v)), (lambda v: float(np.interp(v, s, thk))), (lambda v: float(np.interp(v, s, wid)))
        zz = np.unique(np.concatenate([np.linspace(.010, PAD - .0015, 26), [PAD], np.linspace(PAD + .0006, L, 14)]))
        rings = [np.column_stack([rrect(float(fi(v)), float(fi(v) + ft(v)), -float(fw(v)) / 2, float(fw(v)) / 2, min(float(ft(v)), float(fw(v))) * .26, 4), np.full(20, v)]) for v in zz]
        p.loft(np.array(rings) @ M.T + J_ELB, 'ox_fine')
        bar(p, J_ELB, J_ELB + d * .016, .0098, .0098, Y, .0066, .0050)
        for v in np.arange(PAD + .0018, L - .003, .0016):                               # ridges on the gripping face
            w, i = float(fw(v)) * .44, float(fi(v))
            t = np.array([[(i + .0006, -w, v + .0006), (i + .0004, -w, v - .0006), (i - .0007, -w, v)], [(i + .0004, w, v + .0006), (i + .0004, w, v - .0006), (i - .0007, w, v)]])
            p.loft(t @ M.T + J_ELB, 'ox_fine')
        for v in (.135, .128):
            c = J_ELB + M @ V(float(fi(v) + ft(v) / 2), 0, v)
            p.cyl(c - Y * (float(fw(v)) / 2 + .0004), c + Y * (float(fw(v)) / 2 + .0004), .0012, 12, .0002, 'ox_brass')
        p.done(f'jawtip_{k + 1}')
    K.joint('grip', J(BASE) + R @ (Z * (HUB + GRAB)), axis=R[:, 2], x=R[:, 0], parent='set_spin')


def setter(K, t):
    """0 = folded, doors shut; the doors open, the tube swings out, then the stages run out one after another."""
    t = np.array(float(np.clip(t, 0, 1)))
    d = 116 * float(smooth(t, 0., .26))
    K.turn('door_a', d)
    K.turn('door_b', -d)
    K.turn('set_1', OUT_ANGLE * float(smooth(t, .20, .60)))
    for i in range(4):
        K.turn(f'set_{i + 2}', slide=(0, 0, -STEP * (1 - float(smooth(t, .48 + .08 * i, .76 + .08 * i)))))


def jaws(K, t):
    """0 = tips together, 1 = wide open; or one opening per jaw. The two links of a jaw move together."""
    for k, q in enumerate(np.broadcast_to(t, 3)):
        q = float(np.clip(q, 0, 1))
        K.turn(f'jaw_{k + 1}', 24 * q)
        K.turn(f'jawtip_{k + 1}', -5 * q)


def wrist(K, roll=0., bend=0., spin=0.):
    """The small wrist behind the jaws: roll about the rod, bend of the hinge, spin of the hub (degrees)."""
    K.turn('set_roll', roll)
    K.turn('set_wrist', bend)
    K.turn('set_spin', spin)
