"""A great white pelican, built by script, with a small linear-blend rig.

Bird space: +X forward, +Y left, +Z up, feet on z = 0. Build with `Pelican(pose=...)`, move the whole
bird with `bird.root`, and re-pose with `bird.pose(...)` (any keys of STAND).

Pose keys
  body, pitch              body centre and breast-up angle (rad)
  head, head_yaw, head_pitch (+ = bill down), head_roll
  neck1, neck2             two control points of the S of the neck
  beak_open (rad), pouch (sag scale)
  feet [left, right]       foot base points; foot_pitch, foot_yaw per foot; tarsus per foot (vector)
  wing                     0 folded .. 1 spread
  wing_lift [left, right]  rad: swings the whole wing out and up about the shoulder
  body_roll                rad, + = right side down (the waddle)
  fear 0..1                eye wide, iris small with white round it, crest up
  blink 0..1, gaze (yaw, pitch rad), crest 0..1
"""

from assets.hide import hide as _hide
import math

import bpy
import numpy as np
from mathutils import Matrix

from . import mats
from . import quick as geo
from .feathers import FeatherSet, loose_barbs, realise
from .geo import Builder, V, catmull, frames, loft, norm, rot_x, rot_y, rot_z, smoothstep

NECK_BONES = 8
BONES = (['body'] + ['neck%d' % i for i in range(NECK_BONES)] + ['head', 'jaw']
         + [n + s for s in 'LR' for n in ('thigh', 'shank', 'tarsus', 'foot')] + ['wingL', 'wingR', 'tail'])
BI = {n: i for i, n in enumerate(BONES)}

STAND = dict(
    body=(0.0, 0.0, 0.43), pitch=0.32,
    head=(0.215, 0.0, 0.965), head_yaw=0.0, head_pitch=0.62, head_roll=0.0,
    neck1=(0.295, 0.0, 0.665), neck2=(0.125, 0.0, 0.825),
    beak_open=0.0, pouch=1.0,
    feet=((-0.030, 0.088, 0.022), (-0.030, -0.088, 0.022)), foot_pitch=(0.0, 0.0), foot_yaw=(0.14, -0.14),
    tarsus=((-0.045, 0.0, 0.112), (-0.045, 0.0, 0.112)),
    wing=0.0, wing_lift=(0.0, 0.0), body_roll=0.0, fear=0.0, blink=0.0, gaze=(0.0, 0.0), crest=0.0,
    # dilate: the pupil wide open (closeup birds). dress, muzzle: how far a straitjacket and a bill harness
    # are on, for a bird built with one; 1 is buckled.
    dilate=0.0, dress=1.0, muzzle=1.0,
    # splay: wings flung out flat and the plumage soaked, for a bird built with sprawl; 1 is lying crashed
    # wet: soaked and rolled in the road but on its feet: the clumps and the colour of splay without its wings
    splay=0.0, wet=0.0,
)

# x, half width, top, bottom, centre z (body space)
BODY = np.array([
    (-0.345, 0.014, 0.016, 0.012, -0.045),
    (-0.285, 0.064, 0.052, 0.052, -0.034),
    (-0.185, 0.122, 0.098, 0.112, -0.016),
    (-0.060, 0.160, 0.136, 0.156, 0.000),
    (0.070, 0.163, 0.142, 0.164, 0.004),
    (0.165, 0.138, 0.126, 0.146, 0.016),
    (0.235, 0.098, 0.094, 0.108, 0.036),
    (0.285, 0.040, 0.044, 0.052, 0.056),
])
NECK_R = np.array([(0.0, 0.096), (0.16, 0.076), (0.34, 0.057), (0.6, 0.043), (0.84, 0.036), (1.0, 0.033)])
HEAD = np.array([
    (-0.062, 0.012, 0.014, 0.014, 0.000),
    (-0.050, 0.027, 0.031, 0.028, 0.000),
    (-0.030, 0.037, 0.043, 0.037, 0.002),
    (-0.004, 0.040, 0.047, 0.039, 0.003),
    (0.022, 0.036, 0.042, 0.035, 0.002),
    (0.044, 0.031, 0.036, 0.030, 0.001),
    (0.062, 0.026, 0.030, 0.026, -0.001),
    (0.076, 0.019, 0.022, 0.019, -0.003),
    (0.086, 0.009, 0.011, 0.009, -0.004),
])
BILL_L = 0.355
# lower jaw along the bill (u = fraction of its length, negative runs back under the face):
# u, outer half width, top edge below the upper tomium, depth of the blade, thickness
LOWER = np.array([
    (-0.125, 0.0230, 0.0070, 0.0120, 0.0060),
    (-0.060, 0.0262, 0.0042, 0.0200, 0.0074),
    (0.000, 0.0260, 0.0012, 0.0225, 0.0074),
    (0.100, 0.0212, 0.0008, 0.0195, 0.0064),
    (0.250, 0.0164, 0.0006, 0.0165, 0.0058),
    (0.450, 0.0151, 0.0006, 0.0150, 0.0056),
    (0.650, 0.0160, 0.0006, 0.0142, 0.0058),
    (0.800, 0.0180, 0.0006, 0.0138, 0.0058),
    (0.900, 0.0152, 0.0008, 0.0122, 0.0060),
    (0.945, 0.0100, 0.0016, 0.0100, 0.0058),
    (0.972, 0.0046, 0.0032, 0.0056, 0.0042),
])
# pouch below the lower edge of the jaw: one smooth belly, empty and shut
POUCH = np.array([(-0.30, 0.000), (-0.16, 0.007), (0.00, 0.025), (0.12, 0.039), (0.28, 0.046), (0.50, 0.038),
                  (0.70, 0.024), (0.86, 0.0105), (0.93, 0.0036), (0.955, 0.0004)])
BILL_W = np.array([(0, .0265), (.08, .0225), (.25, .0170), (.55, .0160), (.78, .0190), (.89, .0165), (.96, .0100), (1, .0040)])
BILL_H = np.array([(0, .0290), (.08, .0215), (.25, .0125), (.55, .0095), (.80, .0095), (.90, .0105), (.96, .0080), (1, .0030)])
# Build-time proportions. DRAWN is the bird of the opening drawing (a flatter back, a far bigger bill and
# sack of a pouch, a tall crest), so that the rider fills the same outline when the drawing turns real.
SHAPE = dict(body_h=1.0, bill_len=1.0, bill_w=1.0, bill_h=1.0, pouch=POUCH, swell=0.0, crest=1.0, crest_back=0.35, eye=1.0, plume=1.0,
             tint=(1.0, 1.0, 1.0), crest_col=(0.82, 0.76, 0.55))     # tint: over the white of feathers and down
DRAWN = dict(body_h=0.82, bill_len=1.52, bill_w=1.18, bill_h=1.35, swell=0.22, crest=2.2, crest_back=1.05, eye=1.55, plume=0.66,
             pouch=np.array([(-0.30, 0.000), (-0.16, 0.040), (0.00, 0.118), (0.12, 0.168), (0.28, 0.176),
                             (0.50, 0.132), (0.70, 0.066), (0.86, 0.020), (0.93, 0.005), (0.955, 0.0004)]))
# head space: (height z, how far forward x the feathers reach at that height)
FEATHER_LINE = np.array([(-0.045, -0.018), (-0.030, -0.004), (-0.014, 0.006), (0.000, 0.007), (0.012, 0.009),
                         (0.022, 0.016), (0.030, 0.033), (0.040, 0.056)])
EYE_L = V(0.025, 0.0285, 0.012)
EYE_R = 0.0108


def iris_colours(rho, Z, pupil, limbus, fear=0.0):
    """Colour of a close-up eyeball, flat (n, 3). rho: metres from the eye's axis, Z: angle round it, same
    shape. The iris is drawn between the pupil's radius and the limbus's, so it draws together as a real
    one does when the pupil opens."""
    circ = np.stack([np.cos(Z), np.sin(Z), 0 * Z], axis=-1)
    up = np.array((0.0, 0.0, 1.0))

    def streaks(k, run, seed, s):       # noise stretched out from the pupil
        return geo.noise(circ * k + up * (s * run)[..., None], 1.0, seed)

    edge = pupil * (1 + 0.055 * (geo.noise(circ * 34.0, 1.0, 70) - 0.5))
    s = (rho - edge) / (limbus - edge)      # 0 at the pupil's edge, 1 at the limbus
    wavy = circ + 0.010 * (geo.noise(circ * 20.0 + up * (s * 6.0)[..., None], 1.0, 50) - 0.5)[..., None] * circ[..., ::-1]
    circ = wavy
    f1, f2, f3 = streaks(17.0, 2.4, 41, s), streaks(48.0, 4.0, 42, s), streaks(110.0, 6.0, 43, s)
    f4 = streaks(230.0, 9.0, 51, s)
    k = smoothstep(0.10, 0.34, s + (f1 - 0.5) * 0.26)[..., None]
    col = V(0.62, 0.24, 0.022) * (1 - k) + V(0.74, 0.60, 0.24) * k
    k = smoothstep(0.55, 0.95, s)[..., None]
    col = col * (1 - k) + V(0.33, 0.27, 0.115) * k
    # patches of another colour, so that it is no clean ring
    patch = smoothstep(0.52, 0.72, streaks(3.4, 2.2, 52, s))[..., None]
    col = col * (1 - 0.55 * patch) + V(0.30, 0.36, 0.22) * 0.55 * patch
    patch = smoothstep(0.55, 0.75, streaks(5.0, 3.0, 53, s))[..., None]
    col = col * (1 - 0.5 * patch) + V(0.72, 0.34, 0.040) * 0.5 * patch
    # the fibres, coarse to very fine
    col = col * ((0.40 + 1.20 * f1) * (0.55 + 0.90 * f2) * (0.66 + 0.68 * f3) * (0.82 + 0.36 * f4))[..., None]
    ridge = np.exp(-((s - 0.26 - 0.14 * (geo.noise(circ * 26.0, 1.0, 44) - 0.5)) / 0.034) ** 2)[..., None]
    col = col + (V(0.90, 0.72, 0.34) * (0.5 + f2)[..., None] - col) * ridge * 0.62
    crypt = smoothstep(0.60, 0.74, streaks(15.0, 5.5, 45, s)) * smoothstep(0.28, 0.40, s) * smoothstep(0.82, 0.60, s)
    col = col * (1 - 0.70 * crypt)[..., None]
    for at in (0.62, 0.80):             # the furrows it folds along
        ring = np.exp(-((s - at - 0.08 * (geo.noise(circ * 8.0, 1.0, 46) - 0.5)) / 0.015) ** 2)
        col = col * (1 - 0.34 * ring)[..., None]
    fleck = smoothstep(0.70, 0.80, streaks(62.0, 24.0, 47, s))[..., None]
    col = col * (1 - 0.40 * fleck) + V(0.16, 0.070, 0.015) * 0.40 * fleck
    ruff = smoothstep(0.085, 0.01, s)[..., None]
    col = col * (1 - ruff) + V(0.12, 0.048, 0.010) * ruff
    k = smoothstep(0.020, -0.012, s)[..., None]
    col = col * (1 - k) + V(0.0011, 0.0009, 0.0008) * k
    k = smoothstep(0.86, 1.02, s)[..., None]
    col = col * (1 - k) + V(0.030, 0.012, 0.006) * k
    white = V(0.16, 0.060, 0.045) * (1 - fear) + V(0.72, 0.66, 0.56) * fear
    k = smoothstep(1.04, 1.16, s)[..., None]
    return (col * (1 - k) + white * k).reshape(-1, 3)


def open_wide(dilate):
    """0 to 1: how far a close-up eye has opened, from its pupil's dilation."""
    return float(smoothstep(0.0, 1.0, dilate))


def eye_height(rho, apex, k):
    """How far along the eye's axis the front of a close-up eyeball is, rho metres out from it."""
    ball = 0.0118 + (0.0150 - 0.0118) * k       # flatter as it opens; the front stays where it was
    return apex - (ball - np.sqrt(np.maximum(ball * ball - rho * rho, 0.0)))


def lid_radius(phi, k, fear):
    """The aperture between the lids: a slightly long oval, wider as the eye opens."""
    a = (0.0087 + (0.0108 - 0.0087) * k) * (1 + 0.10 * fear * (1 - k))
    return a / np.sqrt((np.cos(phi) / 1.065) ** 2 + (np.sin(phi) / 0.975) ** 2)


def body_matrix(p):
    return rot_x(p.get('body_roll', 0.0)) @ rot_y(-p['pitch'])


def head_matrix(p):
    return rot_z(p['head_yaw']) @ rot_y(p['head_pitch']) @ rot_x(p['head_roll'])


def frame4(origin, x, hint_y):
    x = norm(np.asarray(x, float))
    y = np.asarray(hint_y, float) - x * np.dot(hint_y, x)
    y = norm(y)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, np.cross(x, y), origin
    return m


def rigid(rot, origin):
    m = np.eye(4)
    m[:3, :3] = rot
    m[:3, 3] = origin
    return m


def neck_curve(p, n=64):
    c, rb = V(*p['body']), body_matrix(p)
    h, rh = V(*p['head']), head_matrix(p)
    pts = [c + rb @ V(0.085, 0, 0.0), c + rb @ V(0.185, 0, 0.075), V(*p['neck1']), V(*p['neck2']),
           h + rh @ V(-0.066, 0, -0.036), h + rh @ V(-0.028, 0, -0.008)]
    return catmull(pts, n)


def two_bone(a, c, l1, l2, pole):
    """Middle joint of a two bone chain from a to c, bending toward pole."""
    d = c - a
    dist = np.linalg.norm(d)
    u = d / max(dist, 1e-9)
    dist = min(dist, (l1 + l2) * 0.999)
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - x * x, 0))
    q = pole - u * np.dot(pole, u)
    return a + u * x + norm(q) * h


def leg_points(p, i):
    c, rb = V(*p['body']), body_matrix(p)
    s = 1 if i == 0 else -1
    # a pelican's hips are far back and low; femur and knee stay inside the body, short tarsus below
    hip = c + rb @ V(-0.095, 0.080 * s, -0.070)
    foot = V(*p['feet'][i])
    rf = rot_z(p['foot_yaw'][i]) @ rot_y(p['foot_pitch'][i])
    ankle = foot + rot_z(p['foot_yaw'][i]) @ V(*p['tarsus'][i])
    # a long stride or a far pedal draws the leg out rather than letting the foot come away
    k = max(1.0, float(np.linalg.norm(ankle - hip)) / ((0.105 + 0.175) * 0.985))
    knee = two_bone(hip, ankle, 0.105 * k, 0.175 * k, V(1.0, 0.15 * s, -0.10))
    return hip, knee, ankle, foot, rf


def leg_lengths(p, i):
    hip, knee, ankle, foot, _ = leg_points(p, i)
    return tuple(float(np.linalg.norm(b - a)) for a, b in ((hip, knee), (knee, ankle), (ankle, foot)))


def skeleton(p):
    c, rb = V(*p['body']), body_matrix(p)
    h, rh = V(*p['head']), head_matrix(p)
    sk = {'body': rigid(rb, c)}
    curve = neck_curve(p, 200)
    base = c + rb @ V(0.185, 0, 0.075)
    start = int(np.argmin(np.linalg.norm(curve - base, axis=1)))
    neck = catmull(curve[start::3].tolist() + [curve[-1].tolist()], NECK_BONES + 1)
    for i in range(NECK_BONES):
        t = (i + 0.5) / NECK_BONES
        left = (1 - t) * (rb @ V(0, 1, 0)) + t * (rh @ V(0, 1, 0))
        sk['neck%d' % i] = frame4(neck[i], neck[i + 1] - neck[i], left)
    sk['head'] = rigid(rh, h)
    hinge = V(0.018, 0, -0.016)
    j = np.eye(4)
    j[:3, :3] = rot_y(p['beak_open'])
    j[:3, 3] = hinge - j[:3, :3] @ hinge
    sk['jaw'] = sk['head'] @ j
    for i, side in enumerate('LR'):
        hip, knee, ankle, foot, rf = leg_points(p, i)
        left = rb @ V(0, 1, 0)
        sk['thigh' + side] = frame4(hip, knee - hip, left)
        sk['shank' + side] = frame4(knee, ankle - knee, left)
        sk['tarsus' + side] = frame4(ankle, foot - ankle, rf @ V(0, 1, 0))
        sk['foot' + side] = rigid(rf, foot)
    sk['wingL'] = sk['wingR'] = sk['tail'] = sk['body']
    return sk, neck


def get_colour(ob):
    """(n, 3) of the 'col' of a mesh (one to a point) or of hair (one to a strand)."""
    a = ob.data.attributes['col'].data
    c = np.empty(len(a) * 4, np.float32)
    a.foreach_get('color', c)
    return c.reshape(-1, 4)[:, :3]


def set_colour(ob, c):
    rgba = np.ones((len(c), 4), np.float32)
    rgba[:, :3] = c
    ob.data.attributes['col'].data.foreach_set('color', rgba.ravel())
    ob.data.update_tag()


class Part:
    """One bound object. A part that follows a single bone is moved by its object transform, so its mesh
    is never rewritten; the others are skinned vertex by vertex, only when a bone they use has moved."""

    def __init__(self, ob, rest, idx, wt):
        self.ob, self.rest = ob, np.asarray(rest, np.float32)
        self.bones = np.unique(idx[wt > 1e-5])
        self.rigid = int(self.bones[0]) if len(self.bones) == 1 else None
        self.local = None       # extra 4x4 in bind space, applied before the bone (eye gaze)
        self.dirty = False      # rest shape changed by a morph
        self.written = False    # the mesh holds posed points, not rest points
        self._groups = None     # (some set this to None when they change `rest`; nothing hangs on it any more)
        # which points each bone moves, and how much: small numbers only, a bird has two million points
        self.sets = []
        for b in self.bones if self.rigid is None else ():
            w = np.where(idx == b, wt, 0.0).sum(axis=1).astype(np.float32)
            sel = np.flatnonzero(w > 1e-5).astype(np.int32)
            self.sets.append((int(b), None, w[:, None]) if len(sel) == len(w) else (int(b), sel, w[sel][:, None]))

    def write(self, data):
        data = np.asarray(data, np.float32).ravel()
        if self.ob.type == 'CURVES':
            self.ob.data.attributes['position'].data.foreach_set('vector', data)
            self.ob.data.update_tag()
        else:
            self.ob.data.vertices.foreach_set('co', data)
            self.ob.data.update()

    def skinned(self, M):
        rest = np.asarray(self.rest, np.float32)
        out = np.zeros((len(rest), 3), np.float32)
        for b, sel, w in self.sets:
            m = np.asarray(M[b], np.float32)
            for a in range(0, len(w), 32768):           # in pieces that stay in the processor's own memory
                q = slice(a, a + 32768)
                p = q if sel is None else sel[q]
                out[p] += (rest[p] @ m[:3, :3].T + m[:3, 3]) * w[q]
        return out

    def skin(self, M):
        self.write(self.skinned(M))


def wing_blade(B, lead, low, out, rng, lod=0, tint=(1.0, 1.0, 1.0), paint=None, bone=(0.014, 0.011, 0.007), turn=0):
    """A wing carried forward to take hold of something, built into B: coverts shingled back from the
    leading edge `lead`, black flight feathers along the lower edge `low`. lead and low are control points,
    shoulder to wrist and flank to just under the wrist; out points away from the body that bears it.
    paint(colours, along, across): recolour by where each piece lies, along 0 at the shoulder to 1 at the
    tip, across 0 at the leading edge to 1 at the lower one (a feather by its middle). bone: radius of the
    muscle along the front at the shoulder, the middle and the tip. turn: 1 or -1 says which way the feathered side
    faces for a wing that moves (decided picture by picture from `out` it turns over in one of them)."""
    paint = paint or (lambda col, along, across: col)
    n = 48
    A, Z = catmull(lead, n), catmull(low, n)
    u = np.linspace(0, 1, n)
    chord = Z - A
    h = np.linalg.norm(chord, axis=1)
    C = chord / np.maximum(h, 1e-5)[:, None]
    T = norm(np.gradient(A, axis=0))
    N = norm(np.cross(T, C))
    if turn < 0 or not turn and np.sum(N @ out) < 0:
        N = -N

    def table(arr, x):
        return np.stack([np.interp(x, u, arr[:, k]) for k in range(3)], axis=1)

    def at(x, f, lift):
        a, z = table(A, x), table(Z, x)
        return a + (z - a) * f[:, None] + table(N, x) * (lift + 0.014 * np.sin(math.pi * np.clip(f, 0, 1)))[:, None]

    white = V(0.85, 0.835, 0.79) * np.array(tint)
    black = V(0.017, 0.014, 0.012)
    # a soft layer behind the feathers so that no gap shows through, and the muscle along the front
    X, F = np.meshgrid(u, np.linspace(0.0, 0.56, 14), indexing='ij')
    B.add(at(X.ravel(), F.ravel(), np.full(X.size, -0.004)), quads=geo.grid_faces(n, 14),
          color=paint(np.tile(white * 0.80, (X.size, 1)), X.ravel(), F.ravel()))
    v, q, t = geo.tube(A + N * 0.002, np.interp(u, [0, 0.4, 1], bone), 16)   # under them
    along = np.argmin(np.linalg.norm(v[:, None, :] - A[None, :, :], axis=2), axis=1) / (n - 1)
    B.add(v, q, t, color=paint(np.tile(white * 0.90, (len(v), 1)), along, np.zeros(len(v))))
    thin = 0.6 if lod else 1.0
    rows = (  # count, f from, f to, length per chord, length, width per length, lift, kind, barbs, colour
        (150, -0.03, 0.14, 0.16, 0.026, 0.48, 0.020, 'vane', 10, white),
        (60, 0.16, 0.32, 0.26, 0.032, 0.40, 0.014, 'vane', 12, white),
        (34, 0.33, 0.47, 0.36, 0.038, 0.30, 0.009, 'blade', 16, white * 0.97),
        (32, 0.50, 0.65, 0.44, 0.050, 0.25, 0.004, 'flight', 24, black),
    )
    for count, f0, f1, per, add, wide, lift, kind, nbarbs, colour in rows:
        m = int(count * thin)
        x = np.clip((np.arange(m) + rng.uniform(0.2, 0.8, m)) / m * 0.98, 0, 1)
        if count == 150:                                # the lesser coverts go round the front edge too
            f = f0 + (f1 - f0) * ((np.arange(m) * 0.618034) % 1.0)
        else:
            f = f0 + (f1 - f0) * rng.uniform(0.0, 1.0, m)
        length = (add + per * np.interp(x, u, h)) * rng.uniform(0.9, 1.1, m)
        # each feather lies back toward the shoulder and down toward the lower edge
        d = norm(table(C, x) * 0.80 - table(T, x) * 0.60 + rng.normal(0, 0.035, (m, 3)))
        fs = FeatherSet()
        fs.add(at(x, f, lift + rng.uniform(-0.0015, 0.0015, m)), d, table(N, x) + d * 0.08, length, length * wide,
               paint(colour * (1 + rng.normal(0, 0.025, m))[:, None], x,
                     f + 0.5 * length / np.maximum(np.interp(x, u, h), 1e-3)),
               curl=rng.normal(-0.012, 0.012, m), tip=0.75 if kind == 'flight' else 0.92)
        realise(fs, kind, max(6, nbarbs // 2) if lod else nbarbs, rng, B, count=4, nseg=2 if lod else 3)
    return B


class Pelican:
    def __init__(self, name='pelican', pose=None, jacket=False, beak_strap=False, seed=3,
                 scruff=1.0, detail=1.0, parent=None, lod=0, garment=None, shape=None, grips=None, closeup=False,
                 sprawl=False, tip_drip=True):
        """lod 0 for a bird the camera comes close to, 1 for one across the room (about half the mesh).
        garment: a class built over the skin (the straitjacket, an orderly's coat); wings then stay under it.
        shape: proportions that differ from SHAPE (DRAWN for the rider). grips: (left, right) points in
        bird space where the wing tips take hold of something. closeup: eyes and the skin round them fine
        enough to fill the frame. sprawl: also build what a crashed bird needs (see the splay pose key)."""
        self.shape = dict(SHAPE, **(shape or {}))
        h = self.shape['body_h']
        self.body_table = BODY * np.array((1.0, 1.0, h, h, 1.0))
        if jacket and garment is None:
            from .jacket import Jacket
            garment = Jacket
        jacket = garment is not None
        self.name, self.jacketed, self.seed, self.scruff, self.detail = name, jacket, seed, scruff, detail
        self.lod, self.morphs, self._last_M, self._morphed = lod, [], None, None
        self.macro = closeup            # an eye of this one fills the frame: the finest mesh there is
        self._muzzled = None
        self.closeup, self.muzzle_obs = closeup or (not lod and self.shape['eye'] == 1.0), []     # muzzle_obs: (object, muzzle amounts it goes on between, its points part-way on)
        self.eye_faces = []                             # closeup eyes: where the bare skin round them lies
        self.p = dict(STAND)
        self.p.update(pose or {})
        self.rng = np.random.default_rng(seed)
        self.root = geo.empty(name, parent)
        self.parts = []
        self.jacket = None
        self.hand_obs, self.has_grips = [], grips is not None
        self.is_rider = shape is DRAWN and self.has_grips
        self.splay_obs, self.splay_tufts, self.splay_dry, self._splay_away = [], None, [], []
        self._frames()
        self.bind, self.neck_pts = skeleton(self.p)
        self.bind_len = [leg_lengths(self.p, i) for i in (0, 1)]
        self.built_wing = (self.p['wing'], 0.0)
        strap_u = (0.30, 0.70) if beak_strap else ()
        # long down on head and neck
        self.downy = True
        self.slick = self.shape.get('slick', False)     # soaked black birds: the attendants
        self.worn = []                                  # what is buckled on over the skin: down stays under it
        self._skin()
        if jacket:
            self.jacket = self._wear(lambda: garment(self))
        self._eyes()
        self._bill(strap_u)
        if beak_strap:
            from .jacket import beak_harness
            self._wear(lambda: beak_harness(self, strap_u))
        self._kit()
        if not lod:
            self._wet(strap_u, tip_drip)
        self._body_feathers()
        if not jacket:
            self._wings()
        if not self.slick:              # an attendant's is under its cape
            self._tail()
        self._down()
        if self.downy:
            self._head_down()
        for i in (0, 1):
            self._leg(i)
        if grips is not None:
            self._hands(grips)
        if sprawl and not jacket:
            self._sprawl()
        if any(self.p[k] != STAND[k] for k in ('fear', 'blink', 'crest', 'gaze', 'wing_lift', 'dilate', 'dress',
                                               'muzzle', 'splay')):
            self.pose()

    def _kit(self):
        """What else a bird has on, for a kind of its own (patients.Patient): made before the down grows round it."""

    def _wear(self, make):
        had = set(self.root.children_recursive)
        made = make()
        self.worn += [o for o in self.root.children_recursive if o not in had and o.type == 'MESH']
        return made

    # ------------------------------------------------------------ frames

    def _frames(self):
        p = self.p
        self.c, self.rb = V(*p['body']), body_matrix(p)
        self.h, self.rh = V(*p['head']), head_matrix(p)
        self.curve = neck_curve(p, 160)
        s = geo.arclen(self.curve)
        base = self.c + self.rb @ V(0.185, 0, 0.075)
        i0 = int(np.argmin(np.linalg.norm(self.curve - base, axis=1)))
        self.curve_t = np.clip((s - s[i0]) / (s[-1] - s[i0]), 0, 1)
        self.curve_T = norm(np.gradient(self.curve, axis=0))
        self.curve_kd = geo.kd(self.curve)

    def to_head(self, pts):
        return (pts - self.h) @ self.rh

    def from_head(self, pts):
        return pts @ self.rh.T + self.h

    def to_body(self, pts):
        return (pts - self.c) @ self.rb

    def from_body(self, pts):
        return pts @ self.rb.T + self.c

    def body_point(self, x, theta, off=0.0):
        """Point and outward normal on the analytic body surface (body space angles)."""
        x = np.atleast_1d(np.asarray(x, float))
        theta = np.broadcast_to(theta, x.shape)
        w, t, b, z = geo.profile(self.body_table, x)
        ct, st = np.cos(theta), np.sin(theta)
        rz = np.where(st > 0, t, b)
        p = np.stack([x, w * ct, z + rz * st], axis=1)
        w2, t2, b2, _ = geo.profile(self.body_table, x + 0.004)
        ws, rs = np.maximum(w, 0.02), np.maximum(rz, 0.02)
        slope = (ct * ct * (w2 - w) / ws + st * st * np.where(st > 0, t2 - t, b2 - b) / rs) / 0.004
        n = norm(np.stack([-slope, ct / ws, st / rs], axis=1))
        p = p + n * np.asarray(off)[..., None]
        return self.from_body(p), n @ self.rb.T

    def classify(self, pts):
        """Region of skin points: 0 head, 1 neck, 2 body; plus neck parameter."""
        idx = geo.nearest_index(self.curve_kd, pts)
        t = self.curve_t[idx]
        dn = np.linalg.norm(pts - self.curve[idx], axis=1)
        bl = self.to_body(pts)
        w, top, bot, z = geo.profile(self.body_table, bl[:, 0])
        zr = bl[:, 2] - z
        rn = np.sqrt((bl[:, 1] / w) ** 2 + (zr / np.where(zr > 0, top, bot)) ** 2)
        rn = np.where((bl[:, 0] > BODY[-1, 0]) | (bl[:, 0] < BODY[0, 0]), 9.0, rn)
        hl = self.to_head(pts)
        head = np.linalg.norm(hl / V(0.082, 0.060, 0.066), axis=1) < 1.0
        rneck = np.interp(t, NECK_R[:, 0], NECK_R[:, 1])
        neck = (dn < rneck + 0.018) & ((rn > 1.07) | (t > 0.22))
        region = np.where(head, 0, np.where(neck, 1, 2))
        return region, t, idx, bl, hl

    def bare_mask(self, hl):
        """Naked face skin: everything forward of a clean feather line that curves round the eye."""
        x, z = hl[:, 0], hl[:, 2]
        line = geo.profile(FEATHER_LINE, z)[0] + (geo.noise(hl, 330.0, 5) - 0.5) * 0.0034 + (geo.noise(hl, 120.0, 6) - 0.5) * 0.0040
        face = smoothstep(-0.0012, 0.0012, x - line)
        near = smoothstep(0.085, 0.070, np.linalg.norm(hl - V(0.030, 0, 0), axis=1))
        return face * near

    def grows(self, hl):
        """Where on and around the head feathers or down may root."""
        keep = self.bare_mask(hl) < 0.5
        for s in (1, -1):
            keep &= np.linalg.norm(hl - EYE_L * V(1, s, 1), axis=1) > EYE_R * (1.50 if self.closeup and self.downy else 1.95)
        return keep

    def face_color(self, pts):
        """Colour of the bare face skin at a point. The bill bases blend from the same function."""
        hl = self.to_head(pts)
        col = np.tile(V(0.50, 0.285, 0.205), (len(pts), 1))
        low = smoothstep(0.010, -0.018, hl[:, 2])[:, None]
        col = col * (1 - low) + V(0.52, 0.335, 0.130) * low
        sore = smoothstep(0.46, 0.74, geo.fbm(hl, 120.0, 4, 61))[:, None]
        col = col * (1 - 0.50 * sore) + V(0.40, 0.135, 0.095) * 0.50 * sore
        pale = smoothstep(0.50, 0.76, geo.fbm(hl, 210.0, 4, 62))[:, None]
        col = col * (1 - 0.40 * pale) + V(0.62, 0.46, 0.33) * 0.40 * pale
        cold = smoothstep(0.52, 0.74, geo.fbm(hl, 70.0, 3, 66))[:, None]
        col = col * (1 - 0.35 * cold) + V(0.27, 0.215, 0.225) * 0.35 * cold
        de = self._eye_distance(hl)
        col = col * np.array(self.shape.get('flesh', (1.0, 1.0, 1.0)))
        socket = smoothstep(EYE_R * 2.3, EYE_R * 1.0, de)[:, None]
        col = col * (1 - 0.50 * socket) + V(0.215, 0.105, 0.098) * 0.50 * socket
        return col

    # ------------------------------------------------------------ rig plumbing

    def weights(self, pts):
        """Smooth weights over body, neck and head bones."""
        segs = [(self.from_body(V(-0.28, 0, -0.02)[None])[0], self.from_body(V(0.20, 0, 0.03)[None])[0], 0.165)]
        for i in range(NECK_BONES):
            r = float(np.interp((i + 0.5) / NECK_BONES, NECK_R[:, 0], NECK_R[:, 1]))
            segs.append((self.neck_pts[i], self.neck_pts[i + 1], r))
        segs.append((self.from_head(V(-0.030, 0, 0)[None])[0], self.from_head(V(0.070, 0, 0)[None])[0], 0.046))
        ids = np.array([BI['body']] + [BI['neck%d' % i] for i in range(NECK_BONES)] + [BI['head']])
        D = np.empty((len(pts), len(segs)))
        for k, (a, b, r) in enumerate(segs):
            ab = b - a
            t = np.clip(((pts - a) @ ab) / max(np.dot(ab, ab), 1e-9), 0, 1)
            D[:, k] = np.linalg.norm(pts - (a + ab * t[:, None]), axis=1) / r
        w = np.clip(1 - (D - D.min(axis=1, keepdims=True)) / 0.55, 0, 1) ** 2
        order = np.argsort(-w, axis=1)[:, :4]
        wt = np.take_along_axis(w, order, axis=1)
        return ids[order], wt / wt.sum(axis=1, keepdims=True)

    def bind_part(self, ob, bone=None, weights=None):
        """Remember an object (mesh or curves) so pose() can move it."""
        if ob.type == 'CURVES':
            a = ob.data.attributes['position']
            n = len(a.data)
            rest = np.empty(n * 3, np.float32)
            a.data.foreach_get('vector', rest)
        else:
            n = len(ob.data.vertices)
            rest = np.empty(n * 3, np.float32)
            ob.data.vertices.foreach_get('co', rest)
        rest = rest.reshape(-1, 3)
        if weights is None:
            weights = (np.full((n, 1), BI[bone]), np.ones((n, 1)))
        self.parts.append(Part(ob, rest, weights[0], weights[1]))
        return ob

    def part(self, ob):
        return next(q for q in self.parts if q.ob == ob)

    def shoulder(self, side):
        """Bind-space point the whole wing turns about."""
        return self.from_body(V(0.13, 0.135 * side, 0.060)[None])[0]

    def bone_matrices(self):
        """4x4 per bone, taking bind space to the current pose (bird space)."""
        new, _ = skeleton(self.p)
        for i, side in enumerate('LR'):
            for bone, now, then in zip(('thigh', 'shank', 'tarsus'), leg_lengths(self.p, i), self.bind_len[i]):
                if abs(now / then - 1.0) > 1e-4:
                    new[bone + side] = new[bone + side] @ np.diag((now / then, 1.0, 1.0, 1.0))
        M = np.stack([new[b] @ np.linalg.inv(self.bind[b]) for b in BONES])
        for k, (side, bone) in enumerate(((1, 'wingL'), (-1, 'wingR'))):
            lift = self.p['wing_lift'][k]
            if lift:
                q = self.shoulder(side)
                R = self.rb @ rot_x(lift * side) @ self.rb.T
                M[BI[bone]] = M[BI[bone]] @ rigid(R, q - R @ q)
        return M

    def moved(self, pts, bone):
        """Bind-space points carried by a bone in the current pose."""
        m = self.bone_matrices()[BI[bone]]
        return np.atleast_2d(pts) @ m[:3, :3].T + m[:3, 3]

    def eye(self, side=1):
        """(centre, outward axis) of an eye in bird space for the current pose; side 1 = left."""
        h = head_matrix(self.p)
        return V(*self.p['head']) + h @ (EYE_L * V(1, side, 1)), norm(h @ V(0.34, 1.0 * side, 0.07))

    def place(self, x, y, heading, z=0.0):
        """Stand the bird in the world; heading in degrees anticlockwise from +X."""
        self.root.location = (x, y, z)
        self.root.rotation_euler = (0.0, 0.0, math.radians(heading))

    def pose(self, **changes):
        self.p.update(changes)
        M = self.bone_matrices()
        wings = (self.p['wing'], self.p['splay'] if self.splay_obs else 0.0)
        if wings != self.built_wing and not self.jacketed:
            self._wing_shape(*wings)
        if hasattr(self.jacket, 'dress'):
            self.jacket.dress(self.p['dress'])      # before the parts move: it changes their rest shapes
        if self.p['muzzle'] != self._muzzled:
            self._muzzled = self.p['muzzle']
            for ob, (start, end), on in self.muzzle_obs:
                g = float(smoothstep(start, end, self._muzzled))
                _hide(ob, g <= 0.0)
                if g > 0.0:         # drawn round the bill, never just there; at 1 exactly as it was made
                    part = self.part(ob)
                    if not hasattr(part, 'made'):
                        part.made = part.rest
                    part.rest = part.made if g >= 1.0 else np.asarray(on(g), np.float32)
                    part.write(part.rest)
                    part.written, part.dirty = False, True
        self._morph()
        if self._last_M is None:
            changed = np.ones(len(BONES), bool)
        else:
            changed = np.any(np.abs(M - self._last_M) > 1e-7, axis=(1, 2))
        self._last_M = M
        soft = [q for q in self.parts if q.rigid is None and (q.dirty or changed[q.bones].any())]
        for part, data in zip(soft, geo.each(lambda q: q.skinned(M), soft)):
            part.write(data)
            part.dirty = False
        for part in self.parts:
            if part.rigid is not None:
                m = M[part.rigid] if part.local is None else M[part.rigid] @ part.local
                if np.abs(m[:3, :3] @ m[:3, :3].T - np.eye(3)).max() < 1e-4:
                    if part.written:
                        part.write(part.rest)
                        part.written = False
                    part.ob.matrix_basis = Matrix(m.tolist())
                else:           # a stretched bone shears: an object transform cannot hold that
                    part.ob.matrix_basis = Matrix.Identity(4)
                    part.write(part.rest @ m[:3, :3].T + m[:3, 3])
                    part.written = True
                part.dirty = False
        if self.jacket is not None and hasattr(self.jacket, 'pose'):
            self.jacket.pose()
        self.hold()
        self._sprawl_update()

    def _morph(self):
        """Eyes, lids and crest: shapes that bones cannot make."""
        gaze = self.p['gaze']
        for ob, centre in self.eye_obs:
            R = self.rh @ rot_z(gaze[0]) @ rot_y(gaze[1]) @ self.rh.T
            self.part(ob).local = rigid(R, centre - R @ centre)
        state = (self.p['fear'], self.p['blink'], max(self.p['crest'], self.p['fear']) * (1 - 0.85 * self.p['wet']))      # a soaked crest lies down
        if (state, self.p['dilate']) == self._morphed:
            return
        self._morphed = (state, self.p['dilate'])
        for kind, ob, fn in self.morphs:
            data = fn(*state)
            if kind == 'colour':
                rgba = np.ones((len(data), 4), np.float32)
                rgba[:, :3] = data
                ob.data.attributes['col'].data.foreach_set('color', rgba.ravel())
                ob.data.update()
            else:
                part = self.part(ob)
                part.rest = data
                part._groups = None
                part.dirty = True
                if part.rigid is not None:
                    part.write(data)

    # ------------------------------------------------------------ skin

    def _skin(self):
        B = Builder()
        # body
        xs = np.linspace(BODY[0, 0], BODY[-1, 0], 60)
        w, t, b, z = geo.profile(self.body_table, xs)
        cen = self.from_body(np.stack([xs, 0 * xs, z], axis=1))
        N = np.tile(self.rb @ V(0, 0, 1), (len(xs), 1))
        S = np.tile(self.rb @ V(0, 1, 0), (len(xs), 1))
        v, q, tr, _, _ = loft(cen, N, S, w, t, b, 64)
        B.add(v, q, tr)
        # neck
        curve = catmull(self.curve.tolist(), 80)
        tt = np.interp(np.linspace(0, 1, 80), geo.arclen(self.curve) / geo.arclen(self.curve)[-1], self.curve_t)
        r = np.interp(tt, NECK_R[:, 0], NECK_R[:, 1])
        r[:8] *= np.linspace(0.75, 1.0, 8)
        T, Nn, Sn = frames(curve, up=self.rb @ V(-1, 0, 0))
        v, q, tr, _, _ = loft(curve, Nn, Sn, r * 0.92, r, r, 40)
        B.add(v, q, tr)
        # head
        xs = np.linspace(HEAD[0, 0], HEAD[-1, 0], 40)
        w, t, b, z = geo.profile(HEAD, xs)
        cen = self.from_head(np.stack([xs, 0 * xs, z], axis=1))
        N = np.tile(self.rh @ V(0, 0, 1), (len(xs), 1))
        S = np.tile(self.rh @ V(0, 1, 0), (len(xs), 1))
        v, q, tr, _, _ = loft(cen, N, S, w, t, b, 48, power=0.92)
        B.add(v, q, tr)
        # thighs
        for s in (1, -1):
            v, q = geo.ellipsoid((0, 0, 0), (0.085, 0.055, 0.075), nu=16, nv=24)
            B.add(self.from_body(v + V(-0.065, 0.078 * s, -0.078)), q)

        v, n, tris = geo.voxel_union(B, voxel=0.0050 if self.lod else 0.0036, smooth_iters=7, smooth_factor=0.6)
        hl = self.to_head(v)
        bare = self.bare_mask(hl)
        # feathered skin is lumpy, bare skin wrinkles
        # lumps under the body feathers only: head and neck stay smooth, the bare face barely wrinkles
        base = self.c + self.rb @ V(0.20, 0, 0.07)
        body = smoothstep(0.03, 0.10, np.linalg.norm(v - base, axis=1)) * smoothstep(
            0.30, 0.20, np.linalg.norm(v - self.c, axis=1))
        d = (geo.fbm(v, 38.0, 3, 2) - 0.5) * (0.0015 + 0.0045 * body) * (1 - bare)
        wr = geo.noise(v + geo.noise(v, 60.0, 9)[:, None] * 0.02, 210.0, 3)
        d += bare * (np.abs(wr - 0.5) * -0.0011 + 0.0002)
        for s in (1, -1):
            e = self.from_head((EYE_L * V(1, s, 1))[None])[0]
            de = np.linalg.norm(v - e, axis=1)
            d -= 0.0042 * smoothstep(EYE_R * 2.1, EYE_R * 1.0, de)
            d += 0.0016 * np.exp(-((de - EYE_R * 1.75) / 0.0028) ** 2)
        v = v + n * d[:, None]
        n = geo.vertex_normals(v, tris)
        self.skin_v, self.skin_n, self.skin_tris = v, n, tris

        col = np.tile(V(0.62, 0.57, 0.50) * np.array(self.shape['tint']), (len(v), 1))
        if self.closeup:
            bare = np.maximum(bare, smoothstep(0.034, 0.029, self._eye_distance(hl)))
        col = col * (1 - bare[:, None]) + self.face_color(v) * bare[:, None]
        bald = self.bald_mask(v)
        col = col * (1 - bald[:, None]) + self._raw_colour(v) * bald[:, None]
        ob = geo.mesh_obj(self.name + '_skin', v, f3=tris, color=col, mat=mats.skin('face'), parent=self.root)
        self.skin_idx = geo.kd(v)
        self.skin_bvh = geo.bvh(v, tris)
        self.skin_w = self.weights(v)
        self.skin_ob = self.bind_part(ob, weights=self.skin_w)

    def bald_mask(self, pts):
        """Plucked patches: a patient that has been at its own breast."""
        bl = self.to_body(pts)
        zone = smoothstep(0.06, 0.14, bl[:, 0]) * smoothstep(0.02, 0.07, np.abs(bl[:, 1] - 0.03))
        a = np.linalg.norm(pts - (self.c + self.rb @ V(0.20, 0.07, 0.03)), axis=1)
        a = a + (geo.noise(pts, 70.0, 31) - 0.5) * 0.05
        return smoothstep(0.045, 0.025, a) * self.scruff

    def _raw_colour(self, pts):
        return V(0.50, 0.27, 0.21)

    def _collar(self, pts):
        """1 where the neck leaves the body, 0 a hand's breadth away: plumage changes over gradually."""
        base = self.c + self.rb @ V(0.215, 0, 0.075)
        return smoothstep(0.165, 0.095, np.linalg.norm(pts - base, axis=1) + (geo.noise(pts, 42.0, 77) - 0.5) * 0.030)

    def rooted(self, pts):
        return geo.nearest_index(self.skin_idx, pts)

    # ------------------------------------------------------------ eyes

    def _eyes(self):
        self.eye_obs = []
        er = EYE_R * self.shape['eye']
        for s in (1, -1):
            e = self.from_head((EYE_L * V(1, s, 1))[None])[0]
            axis = norm(self.rh @ V(0.34, 1.0 * s, 0.07))
            e = e + axis * (er - EYE_R) * 0.45
            u = norm(self.rh @ V(1, 0, 0) - axis * np.dot(self.rh @ V(1, 0, 0), axis))
            w = np.cross(axis, u)
            if np.dot(w, self.rh @ V(0, 0, 1)) < 0:
                w = -w
            (self._eye_close if self.closeup else self._eye_far)(e, axis, u, w, er)

    def _eye_far(self, e, axis, u, w, er):
        al = np.concatenate([np.linspace(0, 1.45, 48), np.linspace(1.55, math.pi, 8)])
        az = np.linspace(0, geo.TAU, 96, endpoint=False)
        A, Z = np.meshgrid(al, az, indexing='ij')
        r = er * (1 + 0.075 * smoothstep(0.92, 0.0, A))
        d = (np.cos(A)[..., None] * axis + np.sin(A)[..., None] * (np.cos(Z)[..., None] * u + np.sin(Z)[..., None] * w))
        v = e + d * r[..., None]
        circ = np.stack([np.cos(Z), np.sin(Z), 0 * Z], axis=-1)
        streak = geo.noise(circ * 9.0 + A[..., None] * 1.5, 1.6, 41)
        fine = geo.noise(circ * 26.0 + A[..., None] * 5.0, 1.0, 42)

        def paint(iris_r, pupil_r, white):
            col = np.zeros(A.shape + (3,))
            B_ = A / iris_r        # the same iris drawn smaller when the eye goes wide
            iris = V(0.62, 0.55, 0.27) * (0.55 + 0.9 * streak[..., None]) * (0.75 + 0.5 * fine[..., None])
            inner = smoothstep(0.46, 0.31, B_)[..., None]
            col[:] = iris * (1 - inner) + V(0.65, 0.30, 0.035) * inner
            pupil = smoothstep(pupil_r, pupil_r - 0.045, A)[..., None]
            col = col * (1 - pupil) + V(0.0015, 0.0012, 0.001) * pupil
            limb = smoothstep(0.71, 0.82, B_)[..., None]
            col = col * (1 - limb) + V(0.035, 0.012, 0.007) * limb
            scl = smoothstep(0.90, 1.05, B_)[..., None]
            return (col * (1 - scl) + np.asarray(white) * scl).reshape(-1, 3)

        calm = paint(1.0, 0.30, V(0.20, 0.07, 0.055))
        scared = paint(0.64, 0.17, V(0.72, 0.66, 0.56))

        def colour(fear):
            return calm + (scared - calm) * fear
        ob = geo.mesh_obj(self.name + '_eye', v.reshape(-1, 3), geo.grid_faces(len(al), len(az), True),
                          color=colour(0.0), mat=mats.eye(), parent=self.root)
        self.bind_part(ob, 'head')
        self.eye_obs.append((ob, e))
        self.morphs.append(('colour', ob, lambda fear, blink, crest, fn=colour: fn(fear)))
        # lids: a heavy upper rim and a thinner lower one
        phi = np.linspace(0, geo.TAU, 97)[:-1]

        def lids(fear, blink, crest):
            B = Builder()
            up = np.sin(phi) > 0
            for alpha_u, alpha_l, wide, tr, scale in ((0.80, 1.02, 0.30, 0.0026, 1.045),
                                                      (1.17, 1.30, 0.12, 0.0017, 1.0)):
                au = alpha_u + wide * fear
                al2 = np.where(up, au + (alpha_l + 0.10 * fear - au) * (1 - np.sin(phi)) ** 2, alpha_l + 0.10 * fear)
                path = e + er * scale * (np.cos(al2)[:, None] * axis + np.sin(al2)[:, None]
                                         * (np.cos(phi)[:, None] * u + np.sin(phi)[:, None] * w))
                T = norm(np.roll(path, -1, 0) - np.roll(path, 1, 0))
                N = norm(path - e)
                N = norm(N - T * np.sum(N * T, axis=1)[:, None])
                S = np.cross(N, T)
                m = 12
                th = np.linspace(0, geo.TAU, m, endpoint=False)
                rr = tr * (1 + 0.25 * geo.noise(path, 700.0, 7))
                ring = (path[:, None, :] + S[:, None, :] * (np.cos(th) * rr[:, None] * 1.25)[..., None]
                        + N[:, None, :] * (np.sin(th) * rr[:, None])[..., None])
                k = len(phi)
                i = np.arange(k)[:, None]
                j = np.arange(m)[None, :]
                faces = np.stack([i * m + j, i * m + (j + 1) % m, ((i + 1) % k) * m + (j + 1) % m,
                                  ((i + 1) % k) * m + j], axis=-1).reshape(-1, 4)
                shade = 0.75 + 0.5 * geo.noise(ring.reshape(-1, 3), 500.0, 8)[:, None]
                B.add(ring.reshape(-1, 3), faces, color=V(0.34, 0.16, 0.12) * shade)
            # the upper lid itself, drawn down over the ball
            nx, ny = 30, 14
            reach = math.sin(1.12)
            x = np.linspace(-reach, reach, nx) * 0.999
            top = np.sqrt(reach ** 2 - x ** 2)
            edge_open = np.sqrt(np.maximum(math.sin(0.86 + 0.30 * fear) ** 2 - x ** 2, 0))
            edge_open = np.minimum(edge_open, top)
            edge = edge_open + (-0.62 * top - edge_open) * blink
            y = edge[:, None] + (top - edge)[:, None] * np.linspace(0, 1, ny)[None, :]
            z = np.sqrt(np.maximum(1 - x[:, None] ** 2 - y ** 2, 0.0))
            rad = er * (1.035 + 0.075 * smoothstep(0.55, 0.95, z) + 0.02 * np.linspace(1, 0, ny)[None, :])
            d = x[:, None, None] * u + y[..., None] * w + z[..., None] * axis
            cap = e + d * rad[..., None]
            shade = 0.8 + 0.4 * geo.noise(cap.reshape(-1, 3), 420.0, 9)[:, None]
            B.add(cap.reshape(-1, 3), geo.grid_faces(nx, ny), color=V(0.50, 0.25, 0.17) * shade)
            return B

        lid = lids(0.0, 0.0, 0.0).object(self.name + '_lids', mats.skin('bare'), self.root)
        self.bind_part(lid, 'head')
        self.morphs.append(('shape', lid, lambda f, b, c, fn=lids: fn(f, b, c).arrays()[0]))

    def _eye_close(self, e, axis, u, w, er):
        """An eye that can fill the frame: a broad fibred iris in a shallow ball, one thin lid rim, matte
        pored skin round it and a few short feathers further out. It opens wider as the pupil dilates."""
        apex = er * 1.075
        nr, na = (190, 840) if self.macro else (76, 320)
        f = np.linspace(0, 1, nr)
        Z = np.linspace(0, geo.TAU, na, endpoint=False)
        F, ZZ = np.meshgrid(f, Z, indexing='ij')
        radial = np.cos(ZZ)[..., None] * u + np.sin(ZZ)[..., None] * w

        def ball_rho(fear):
            k = open_wide(self.p['dilate'])
            reach = float(lid_radius(0.0, k, fear)) * 1.07
            return k, F * reach

        def ball(fear, blink, crest):
            k, rho = ball_rho(fear)
            z = eye_height(rho, apex, k)
            v = e + axis * z[..., None] + radial * rho[..., None]
            skirt = v[-1] - axis * 0.003
            return np.concatenate([v.reshape(-1, 3), skirt])

        def colour(fear, blink, crest):
            d = self.p['dilate']
            k, rho = ball_rho(fear)
            pupil = 0.0034 + (0.0020 - 0.0034) * fear
            pupil = pupil + (0.00617 - pupil) * d
            limbus = max(float(lid_radius(0.0, k, fear)) * 0.985 * (1.0 - 0.22 * fear * (1 - k)), pupil + 0.0016)
            col = iris_colours(rho, ZZ, pupil, limbus, fear)
            return np.concatenate([col, np.tile((0.03, 0.012, 0.006), (na, 1))])

        # the catchlights, painted: soft ones up toward the bill and a small one low behind
        k, rho = ball_rho(0.0)
        x, y = rho * np.cos(ZZ), rho * np.sin(ZZ)
        reach = float(lid_radius(0.0, k, 0.0)) * 1.07

        def blob(cx, cy, rx, ry):
            return np.exp(-(((x - cx * reach) / (rx * reach)) ** 2 + ((y - cy * reach) / (ry * reach)) ** 2) ** 1.6)
        glint = (0.85 * blob(0.27, 0.30, 0.085, 0.070) + 0.07 * blob(0.27, 0.30, 0.22, 0.19)
                 + 0.20 * blob(-0.33, -0.22, 0.050, 0.045)
                 + 0.035 * blob(0.0, 0.46, 0.46, 0.14))
        glint = np.concatenate([glint.ravel(), np.zeros(na)])
        faces = geo.grid_faces(nr + 1, na, True)
        ob = geo.mesh_obj(self.name + '_eye', ball(self.p['fear'], 0, 0), faces,
                          color=colour(self.p['fear'], 0, 0), mat=mats.eye_wet(), parent=self.root,
                          attrs={'glint': (glint, 'FLOAT')})
        self.bind_part(ob, 'head')
        self.eye_obs.append((ob, e))
        self.morphs.append(('shape', ob, ball))
        self.morphs.append(('colour', ob, colour))

        # ---- the lids: one thin rim, and the upper lid that a blink draws down
        phi = np.linspace(0, geo.TAU, 480 if self.macro else 200, endpoint=False)

        def lids(fear, blink, crest):
            k = open_wide(self.p['dilate'])
            a = lid_radius(phi, k, fear)
            out = np.cos(phi)[:, None] * u + np.sin(phi)[:, None] * w
            path = e + axis * (eye_height(a, apex, k) + 0.00018)[:, None] + out * a[:, None]
            T = norm(np.roll(path, -1, 0) - np.roll(path, 1, 0))
            N = norm(axis - T * np.sum(T * axis, axis=1)[:, None])
            S = np.cross(N, T)
            S = np.where((np.sum(S * out, axis=1) < 0)[:, None], -S, S)        # S points away from the pupil
            m = 20 if self.macro else 10
            th = np.linspace(0, geo.TAU, m, endpoint=False)
            rr = 0.00040 * (1 + 0.20 * geo.noise(path, 520.0, 7))
            ring = (path[:, None, :] + S[:, None, :] * (np.cos(th) * rr[:, None] * 1.35)[..., None]
                    + N[:, None, :] * (np.sin(th) * rr[:, None])[..., None])
            ring = ring + norm(ring - path[:, None, :]) * ((geo.noise(ring, 1900.0, 22) - 0.5) * 0.00016)[..., None]
            n = len(phi)
            i = np.arange(n)[:, None]
            j = np.arange(m)[None, :]
            faces = np.stack([i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m,
                              i * m + (j + 1) % m], axis=-1).reshape(-1, 4)
            if np.dot(np.cross(u, w), axis) < 0:
                faces = faces[:, ::-1]
            # dark and wet-looking along the inner edge, skin colour outward
            inner = smoothstep(0.2, -0.8, np.cos(th))[None, :, None]
            col = V(0.40, 0.19, 0.085) * (1 - inner) + V(0.040, 0.016, 0.010) * inner
            col = col * (0.72 + 0.56 * geo.noise(ring, 900.0, 8))[..., None]
            B = Builder().add(ring.reshape(-1, 3), faces, color=col.reshape(-1, 3))
            nx, ny = (150, 56) if self.macro else (72, 30)
            x = np.linspace(-0.999, 0.999, nx)
            top = np.sqrt(1 - x * x)
            edge = top * (0.74 + 0.30 * k + 0.2 * fear)        # a little hooded until it opens
            edge = np.minimum(edge, top)
            edge = edge + (-top - edge) * blink
            y = edge[:, None] + (top - edge)[:, None] * np.linspace(0, 1, ny)[None, :]
            half = float(lid_radius(0.0, k, fear)), float(lid_radius(math.pi / 2, k, fear))
            xx, yy = x[:, None] * half[0] * np.ones((1, ny)), y * half[1]
            rho = np.hypot(xx, yy)
            cap = e + axis * (eye_height(rho, apex, k) + 0.00035)[..., None] + u * xx[..., None] + w * yy[..., None]
            fold = np.sin(np.linspace(0, 1, ny)[None, :] * 17 + 5.0 * geo.noise(cap, 200.0, 14))
            cap = cap + axis * (0.00012 * fold)[..., None]
            shade = (0.85 + 0.3 * geo.noise(cap, 800.0, 9) + 0.10 * fold)[..., None]
            tone = V(0.46, 0.20, 0.095) * shade
            lead = smoothstep(0.10, 0.0, np.linspace(0, 1, ny))[None, :, None]       # a dark edge to the lid
            tone = tone * (1 - 0.75 * lead)
            faces = geo.grid_faces(nx, ny)
            if np.dot(np.cross(u, w), axis) < 0:
                faces = faces[:, ::-1]
            B.add(cap.reshape(-1, 3), faces, color=tone.reshape(-1, 3))
            return B

        lid = lids(self.p['fear'], self.p['blink'], 0).object(self.name + '_lids', mats.skin_matte(), self.root)
        self.bind_part(lid, 'head')
        self.morphs.append(('shape', lid, lambda f_, b, c, fn=lids: fn(f_, b, c).arrays()[0]))
        self._eye_skin(e, axis, u, w, apex)

    def _eye_skin(self, e, axis, u, w, apex):
        """Bare skin from the lid rim out into the face: matte, pored, one soft fold, and short feathers
        starting further out. The face's own skin is too coarse and too shiny to fill a frame."""
        tree = self.skin_bvh
        nphi, ng = (640, 150) if self.macro else (330, 90)
        phi = np.linspace(0, geo.TAU, nphi, endpoint=False)
        out = np.cos(phi)[:, None] * u + np.sin(phi)[:, None] * w
        far = 0.034
        # how high the face stands, on a coarse polar grid
        rho_s = np.linspace(0.007, far, 70)
        phi_s = np.linspace(0, geo.TAU, 180, endpoint=False)
        way = np.cos(phi_s)[:, None] * u + np.sin(phi_s)[:, None] * w
        d = geo.distances(tree, (e + axis * 0.05 + way[:, None, :] * rho_s[None, :, None]).reshape(-1, 3), -axis, 0.10)
        H = np.where(np.isnan(d), -0.002, 0.05 - d).reshape(len(phi_s), len(rho_s))
        env = H.copy()              # a smooth surface lying on the facets of the coarse skin
        for _ in range(20):
            env = np.maximum(H, (env + np.roll(env, 1, 0) + np.roll(env, -1, 0) + np.hstack([env[:, :1], env[:, :-1]])
                                 + np.hstack([env[:, 1:], env[:, -1:]])) / 5)

        def face_height(a, r):
            """env at (angle, radius) arrays."""
            fi = (a % geo.TAU) / geo.TAU * len(phi_s)
            i0 = np.floor(fi).astype(int) % len(phi_s)
            i1 = (i0 + 1) % len(phi_s)
            ta = fi - np.floor(fi)
            fj = np.clip((r - rho_s[0]) / (rho_s[1] - rho_s[0]), 0, len(rho_s) - 1.001)
            j0 = fj.astype(int)
            tr = fj - j0
            lo = env[i0, j0] * (1 - tr) + env[i0, j0 + 1] * tr
            hi = env[i1, j0] * (1 - tr) + env[i1, j0 + 1] * tr
            return lo * (1 - ta) + hi * ta

        self.eye_faces.append((e, axis, u, w, face_height))

        def surface(a, r, rim, k):
            """Height along the axis of the skin at (angle, radius), where the lid rim is at radius rim."""
            gap = r - rim
            z_rim = eye_height(rim, apex, k) + 0.00005
            to_face = smoothstep(0.0, 0.0085, gap)
            z = z_rim * (1 - to_face) + (face_height(a, r) + 0.0007 - 0.0005 * smoothstep(0.020, far - 0.002, r)) * to_face
            z = z + 0.00055 * np.sin(np.clip(gap / 0.0030, 0, 1) * math.pi) \
                - 0.00028 * np.exp(-((gap - 0.0042) / 0.0009) ** 2)
            ball = np.where(r < rim * 1.09, eye_height(np.minimum(r, 0.0117), apex, k) + 0.00012, -1.0)
            z = np.maximum(z, ball)
            # nor may the head under it come through, which it did in flat pale pieces on the way out
            z = z + np.maximum(face_height(a, r) + 0.00020 - z, 0.0) * smoothstep(0.0006, 0.0030, gap)
            return z - 0.0011 * smoothstep(far - 0.0022, far, r)

        g = np.linspace(0, 1, ng)

        def skin(fear, blink, crest):
            k = open_wide(self.p['dilate'])
            rim = lid_radius(phi, k, fear) + 0.00030
            r = rim[:, None] + (far - rim[:, None]) * (g[None, :] ** 1.45)
            a = phi[:, None] * np.ones((1, ng))
            z = surface(a, r, rim[:, None], k)
            P = e + axis * z[..., None] + out[:, None, :] * r[..., None]
            gap = r - rim[:, None]
            # loose skin in rings round the eye, crossed by crow's feet behind it
            wander = geo.fbm(P, 170.0, 3, 21)
            ring = np.abs(np.sin(gap * 1750.0 * (1 - 14.0 * gap) + 7.5 * wander + 0.9 * np.sin(3 * a)))
            feet = np.abs(np.sin(a * 19.0 + 6.0 * geo.noise(P, 210.0, 23)))
            fold = smoothstep(0.0005, 0.0022, gap) * smoothstep(0.019, 0.006, gap)
            behind = smoothstep(0.1, -0.8, np.cos(a)) * smoothstep(0.0015, 0.005, gap) * smoothstep(0.018, 0.009, gap)
            P = P + axis * (0.00052 * fold * (ring ** 0.55 - 0.62) + 0.00030 * behind * (feet ** 0.5 - 0.6))[..., None]
            P = P + axis * ((geo.noise(P, 1500.0, 19) - 0.5) * 0.00022 + (geo.noise(P, 520.0, 20) - 0.5) * 0.00032)[..., None]
            return P.reshape(-1, 3)

        P = skin(self.p['fear'], 0, 0)
        gap = (g[None, :] ** 1.45 * (far - 0.0100)) * np.ones((nphi, 1))
        col = self.face_color(P).reshape(nphi, ng, 3)
        Q = P.reshape(nphi, ng, 3)
        inside = smoothstep(far - 0.002, far - 0.012, gap + 0.010)[..., None]
        # dirt lies in the folds
        wander = geo.fbm(Q, 170.0, 3, 21)
        ring = np.abs(np.sin(gap * 1750.0 * (1 - 14.0 * gap) + 7.5 * wander + 0.9 * np.sin(3 * phi)[:, None]))
        fold = smoothstep(0.0005, 0.0022, gap) * smoothstep(0.019, 0.006, gap) * smoothstep(0.42, 0.05, ring)
        col = col * (1 - 0.55 * fold[..., None])
        # raw where it meets the lid, wet and red
        raw = np.exp(-(gap / 0.0021) ** 2)[..., None]
        col = col * (1 - 0.72 * raw) + V(0.34, 0.058, 0.040) * 0.72 * raw
        vein = np.abs(geo.noise(Q + (geo.noise(Q, 300.0, 65)[..., None] - 0.5) * 0.004, 420.0, 67) - 0.5)
        vein = (smoothstep(0.035, 0.0, vein) * smoothstep(0.013, 0.003, gap))[..., None]
        col = col * (1 - 0.45 * vein) + V(0.27, 0.035, 0.040) * 0.45 * vein
        freck = smoothstep(0.76, 0.82, geo.noise(Q, 780.0, 63))[..., None] * inside
        col = col * (1 - 0.35 * freck) + V(0.13, 0.055, 0.030) * 0.35 * freck
        col = col * (0.90 + 0.20 * geo.noise(Q, 2200.0, 64))[..., None]
        faces = geo.grid_faces(ng, nphi, True)
        faces = (faces % nphi) * ng + faces // nphi     # here the rows of points are angles
        if np.dot(np.cross(u, w), axis) < 0:
            faces = faces[:, ::-1]
        ob = geo.mesh_obj(self.name + '_eyeskin', P, faces, color=col.reshape(-1, 3), mat=mats.skin_matte(),
                          parent=self.root)
        self.bind_part(ob, 'head')
        self.morphs.append(('shape', ob, skin))

    # ------------------------------------------------------------ bill and pouch

    def _bill(self, strap_u):
        p = self.p
        h, rh = self.h, self.rh
        rbill = rh @ rot_y(0.045)
        org = self.from_head(V(0.060, 0, 0.002)[None])[0]
        self.bill_origin, self.bill_R = org, rbill
        shape = self.shape
        L = BILL_L * shape['bill_len']

        def zax(u):
            return -0.005 * np.sin(np.pi * np.clip(u, 0, 1)) - 0.012 * smoothstep(0.86, 1.0, u) ** 2

        def bw(pts):
            return pts @ rbill.T + org

        # upper mandible
        u = np.concatenate([np.linspace(-0.058, 0.88, 124), np.linspace(0.884, 1.0, 40)])
        th = np.linspace(0, geo.TAU, 64, endpoint=False)
        U, TH = np.meshgrid(u, th, indexing='ij')
        w = geo.profile(BILL_W, u)[0][:, None] * shape['bill_w']
        hh = geo.profile(BILL_H, u)[0][:, None] * shape['bill_h']
        st, ct = np.sin(TH), np.cos(TH)
        y = w * np.sign(ct) * np.abs(ct) ** 0.85
        up = hh * np.abs(st) ** 0.75
        ridge = 0.0045 * (1 - 0.45 * U) * np.exp(-((TH - math.pi / 2) / 0.24) ** 2)
        groove = 0.0017 * np.exp(-((np.abs(TH - math.pi / 2) - 0.50) / 0.11) ** 2) * smoothstep(0.02, 0.2, U)
        z = np.where(st >= 0, up + ridge - groove, -0.0048 * np.abs(st) ** 1.6) + zax(U)
        # behind the nostrils the section follows the head surface and eases into the bill's own shape,
        # so there is no end ring, ridge or step where the two meet
        skin = self.skin_bvh
        follow = (1 - smoothstep(-0.035, 0.15, U)) * smoothstep(-0.75, -0.15, st)
        for i in np.where(u < 0.15)[0]:
            core = bw(V(u[i] * L, 0, zax(u[i]))[None])[0]
            for j in np.where(follow[i] > 1e-3)[0]:
                off_ax = np.array((0.0, y[i, j], z[i, j] - zax(u[i])))
                want = float(np.linalg.norm(off_ax))
                if want < 1e-5:
                    continue
                way = rbill @ (off_ax / want)
                hit, _, dist = geo.ray(skin, core, way, 0.07)
                if hit is None:
                    continue
                grow = max(dist + 0.0007 - want, 0.0) * follow[i, j]
                y[i, j] += off_ax[1] / want * grow
                z[i, j] += off_ax[2] / want * grow
        local = np.stack([U * L, y, z], axis=-1).reshape(-1, 3)
        local[:, 2] += (geo.noise(local, 420.0, 11) - 0.5) * 0.0006 * smoothstep(0.05, 0.2, U).reshape(-1)
        v = bw(local)
        # on the forehead the horn runs in under the feathers: their own ragged line ends it, not the bill's cut edge
        hl = self.to_head(v)
        x = hl[:, 0] - geo.profile(FEATHER_LINE, hl[:, 2])[0] - (geo.noise(hl, 330.0, 5) - 0.5) * 0.0034 - (geo.noise(hl, 120.0, 6) - 0.5) * 0.0040
        sink = smoothstep(0.0045, -0.0010, x) * smoothstep(0.012, 0.022, hl[:, 2]) * smoothstep(0.080, 0.070, hl[:, 0])
        core = bw(np.stack([U.reshape(-1) * L, 0 * U.reshape(-1), zax(U).reshape(-1)], axis=1))
        v += norm(core - v) * (0.0032 * sink)[:, None]
        # the root of a close-up bird's bill lies under the bare skin round the eye: the two were laid at
        # one height, and the smooth root cut through the pored skin in flat pale pieces
        for e, axis, eu, ew, face_height in self.eye_faces:
            d = v - e
            high = d @ axis
            pu, pw = d @ eu, d @ ew
            r = np.hypot(pu, pw)
            under = np.maximum(high - (face_height(np.arctan2(pw, pu), r) - 0.0001), 0.0)
            v -= axis * (under * (high > -0.02) * (1 - smoothstep(0.029, 0.034, r)))[:, None]
        n_u = len(u)
        faces = geo.grid_faces(n_u, 64, True)
        tip = bw(V(L * 1.004, 0, zax(1.0) - 0.001)[None])[0]
        v = np.vstack([v, tip])
        last = (n_u - 1) * 64
        capf = np.array([(len(v) - 1, last + j, last + (j + 1) % 64) for j in range(64)])

        side = (1 - np.abs(st))
        col = np.zeros(U.shape + (3,))
        col[:] = (0.46, 0.335, 0.215)
        def mix(mask, c):
            col[:] = col * (1 - mask[..., None]) + np.array(c) * mask[..., None]
        patch = geo.noise(local, 55.0, 12).reshape(U.shape)
        mix(smoothstep(0.35, 0.75, patch) * 0.6, (0.33, 0.265, 0.245))
        mix(np.exp(-((TH - math.pi / 2) / 0.42) ** 2) * smoothstep(0.0, 0.1, U), (0.215, 0.185, 0.205))
        mix(smoothstep(0.80, 0.97, side) * (st > -0.2) * 0.85, (0.42, 0.135, 0.065))
        mix(np.where(st < -0.05, 0.9, 0.0), (0.30, 0.09, 0.06))
        mix(smoothstep(0.865, 0.955, U + (patch - 0.5) * 0.09), (0.27, 0.048, 0.022))
        blend = smoothstep(0.015, 0.20, U).reshape(-1)[:, None]
        horny = np.array(shape.get('horn', (1.0, 1.0, 1.0)))         # an attendant's bill is near black
        col = self.face_color(v[:-1]) * (1 - blend) + col.reshape(-1, 3) * horny * blend
        col = np.vstack([col, (0.27, 0.048, 0.022)])
        horn = np.append(smoothstep(0.0, 0.22, U).reshape(-1), 1.0)
        buv = np.vstack([local, (L * 1.004, 0, zax(1.0))]).astype(np.float32)
        ob = geo.mesh_obj(self.name + '_bill', v, faces, capf, color=col, mat=mats.skin('face'), parent=self.root,
                          attrs={'horn': (horn, 'FLOAT'), 'buv': (buv, 'FLOAT_VECTOR')})
        self.bind_part(ob, 'head')
        # the hooked nail
        zt = zax(0.955)
        path = catmull([(L * 0.945, 0, zax(0.945) + 0.005), (L * 0.985, 0, zt + 0.004), (L * 1.012, 0, zt - 0.006),
                        (L * 1.012, 0, zt - 0.017), (L * 0.998, 0, zt - 0.024)], 30)
        rad = np.interp(np.linspace(0, 1, 30), [0, 0.3, 0.75, 1], [0.0072, 0.0062, 0.0032, 0.0004])
        v, q, t = geo.tube(bw(path), rad, 20)
        t_col = np.interp(np.linspace(0, 1, len(v)), [0, 1], [0, 1])[:, None]
        B = Builder().add(v, q, t, color=V(0.26, 0.050, 0.024) * (1 - t_col) + V(0.36, 0.20, 0.085) * t_col)
        self.bind_part(B.object(self.name + '_nail', mats.skin('nail'), self.root), 'head')

        # lower jaw: two deep blades the length of the bill, fused just behind the upper hook
        jaw = np.eye(3) if p['beak_open'] == 0 else rot_y(p['beak_open'])
        hinge = V(0.018, 0, -0.016)

        def jawed(world):
            hl = self.to_head(world)
            return self.from_head((hl - hinge) @ jaw.T + hinge)

        def lower(u):
            y_out, drop, depth, thick = geo.profile(LOWER, u)
            return y_out * shape['bill_w'], zax(u) - drop, depth * shape['bill_h'], thick

        nu_j, nt_j = 170, 40
        uj = np.concatenate([np.linspace(-0.125, 0.86, 120), np.linspace(0.866, 0.972, 50)])
        ang = np.linspace(0, geo.TAU, nt_j, endpoint=False)
        ct, st = np.cos(ang), np.sin(ang)
        y_out, top, depth, thick = lower(uj)
        for s in (1, -1):
            lat = (thick / 2)[:, None] * (np.sign(ct) * np.abs(ct) ** 0.72)[None, :]
            ver = (depth / 2)[:, None] * (np.sign(st) * np.abs(st) ** 0.62)[None, :]
            # a shallow furrow along the outer face gives the blade an edge of its own
            furrow = 0.0009 * np.exp(-((st - 0.30) / 0.24) ** 2) * (ct > 0)
            lat = lat - furrow[None, :] * smoothstep(0.02, 0.18, uj)[:, None] * smoothstep(0.93, 0.8, uj)[:, None]
            local = np.stack([np.repeat((uj * L)[:, None], nt_j, 1),
                              s * ((y_out - thick / 2)[:, None] + lat),
                              (top - depth / 2)[:, None] + ver], axis=-1).reshape(-1, 3)
            v = jawed(bw(local))
            col = np.zeros((nu_j, nt_j, 3))
            col[:] = (0.50, 0.335, 0.125)
            U = np.repeat(uj[:, None], nt_j, 1)
            patch = geo.noise(local, 70.0, 13 + s).reshape(nu_j, nt_j)

            def mix(mask, c):
                col[:] = col * (1 - mask[..., None]) + np.array(c) * mask[..., None]
            mix(smoothstep(0.40, 0.75, patch) * 0.55, (0.36, 0.195, 0.085))
            mix(smoothstep(0.78, 0.94, U + (patch - 0.5) * 0.08) * 0.9, (0.34, 0.105, 0.040))
            mix(smoothstep(-0.45, -0.85, st)[None, :] * np.ones((nu_j, 1)) * 0.8, (0.56, 0.41, 0.20))
            faces = geo.grid_faces(nu_j, nt_j, True, flip=s < 0)
            ends = []
            for row, flip in ((0, s > 0), (nu_j - 1, s < 0)):
                ring = [row * nt_j + k for k in range(nt_j)]
                for k in range(1, nt_j - 1):
                    tri = (ring[0], ring[k], ring[k + 1])
                    ends.append(tri[::-1] if flip else tri)
            blend = smoothstep(0.0, 0.18, U).reshape(-1)[:, None]
            col = self.face_color(v) * (1 - blend) + col.reshape(-1, 3) * horny * blend
            ob = geo.mesh_obj(self.name + '_ramus', v, faces, np.array(ends), color=col,
                              mat=mats.skin('face'), parent=self.root,
                              attrs={'horn': (smoothstep(0.0, 0.22, U).reshape(-1), 'FLOAT'),
                                     'buv': ((local + V(0.0, 0.31, 0.17 * s)).astype(np.float32), 'FLOAT_VECTOR')})
            self.bind_part(ob, 'jaw')

        # the seam goes with the upper jaw (it moves with the head): left on the lower one, a bird built with
        # its bill open was left with a black wire hanging in its gape as the jaw moved on
        self._mouth_line(s_path=lambda uq, s: bw(np.stack([
            uq * L, s * (lower(uq)[0] - 0.0005), lower(uq)[1] - 0.0003], axis=-1)))

        # pouch: hung from the lower edge of both blades, running back into the throat
        Q = self.from_head(V(-0.040, 0, -0.017)[None])[0]

        def edge(uq, s):
            y_out, top, depth, thick = lower(uq)
            return jawed(bw(np.stack([uq * L, s * (y_out - thick * 0.55), top - depth + 0.0024], axis=-1)))

        nu, nv = 190, 90
        uu = np.linspace(-0.30, 0.955, nu)
        # the pouch hangs from the whole length of the jaw, back under the face too (no slot between them),
        # and only behind the jaw's root does it gather into the throat
        root_u = -0.11
        pl = edge(np.maximum(uu, root_u), 1)
        pr = edge(np.maximum(uu, root_u), -1)
        neg = uu < root_u
        tt = ((root_u - uu[neg]) / (root_u + 0.30))[:, None]
        j0 = (pl[neg][-1] + pr[neg][-1]) / 2
        mid_ctrl = self.from_head(V(-0.008, 0, -0.027)[None])[0]
        centre = (1 - tt) ** 2 * j0 + 2 * (1 - tt) * tt * mid_ctrl + tt ** 2 * Q
        half = ((pl[neg][-1] - pr[neg][-1]) / 2)[None, :] * (1 - 0.82 * tt)
        pl[neg] = centre + half
        pr[neg] = centre - half
        mid, hs = (pl + pr) / 2, (pl - pr) / 2
        depth = geo.profile(shape['pouch'], uu)[0] * p['pouch']
        jup = (rh @ rot_y(0.045 + p['beak_open'])) @ V(0, 0, 1)
        down = norm(-0.45 * jup + V(0, 0, -0.55))
        vv = np.linspace(0, 1, nv)
        phi = vv * math.pi
        sp = np.sin(phi)
        P = (mid[:, None, :] + hs[:, None, :] * (np.cos(phi) * (1 + 0.22 * sp))[None, :, None]
             + down[None, None, :] * (depth[:, None] * sp[None, :] ** 0.8)[..., None])
        if shape['swell']:      # a deep sack also bellies out sideways
            P = P + (rh @ V(0, 1, 0))[None, None, :] * (depth[:, None] * shape['swell']
                                                        * (np.cos(phi) * sp ** 0.6)[None, :])[..., None]
        # creases run the length of the pouch and deepen toward the throat
        nz = geo.noise(P, 38.0, 14)
        crease = np.sin(phi[None, :] * 30.0 + 7.0 * nz + 3.0 * uu[:, None])
        amp = np.interp(uu, [-0.3, -0.1, 0.1, 0.5, 0.9], [0.0012, 0.0030, 0.0024, 0.0015, 0.0004])
        nrm = norm(norm(hs)[:, None, :] * np.cos(phi)[None, :, None] + down[None, None, :] * sp[None, :, None])
        off = amp[:, None] * (np.abs(crease) ** 0.5 - 0.6 + 1.1 * (geo.noise(P, 95.0, 15) - 0.5)) * sp[None, :] ** 0.4
        # each muzzle band presses a shallow channel and the soft skin swells either side of it
        station = ((P - org) @ rbill[:, 0]) / L
        press = np.zeros_like(station)
        for us in strap_u:
            d = station - us
            near = np.exp(-(d / 0.027) ** 2)
            press += -near + 0.6 * np.exp(-((np.abs(d) - 0.060) / 0.025) ** 2)
            off = off * (1 - 0.8 * near)
        P = P + nrm * (off + 0.0042 * press * sp[None, :] ** 0.35)[..., None]
        v = P.reshape(-1, 3)
        col = np.zeros((nu, nv, 3))
        col[:] = (0.44, 0.215, 0.075)
        Ug = np.broadcast_to(uu[:, None], (nu, nv))
        patch = geo.noise(P, 30.0, 16)

        def mix(mask, c):
            col[:] = col * (1 - mask[..., None]) + np.array(c) * mask[..., None]
        mix(smoothstep(0.30, 0.75, patch) * 0.55, (0.36, 0.125, 0.065))
        mix(smoothstep(0.55, 0.95, Ug), (0.40, 0.19, 0.070))
        mix(smoothstep(0.55, 0.0, np.broadcast_to(sp[None, :], (nu, nv))) * 0.65, (0.30, 0.075, 0.045))
        mix(smoothstep(0.62, 0.85, geo.noise(P, 13.0, 17)) * 0.8, (0.20, 0.08, 0.045))
        blend = smoothstep(-0.10, 0.16, Ug).reshape(-1)[:, None]
        col = self.face_color(v) * (1 - blend) + col.reshape(-1, 3) * horny * blend
        ob = geo.mesh_obj(self.name + '_pouch', v, geo.grid_faces(nu, nv), color=col,
                          mat=mats.skin('pouch'), parent=self.root)
        # its back moves exactly as the throat skin it lies on does, whatever the head does on the neck: on a
        # neck bone of its own it was dragged off the jaw into a loose prong when the head turned
        back = smoothstep(-0.03, -0.19, Ug.reshape(-1))
        near = geo.nearest_index(self.skin_idx, v)
        idx = np.concatenate([np.full((len(v), 1), BI['jaw']), self.skin_w[0][near]], axis=1)
        wt = np.concatenate([(1 - back)[:, None], self.skin_w[1][near] * back[:, None]], axis=1)
        self.bind_part(ob, weights=(idx, wt))

        self.bill_axis = lambda uq: bw(np.stack([np.asarray(uq) * L, 0 * np.asarray(uq),
                                                  zax(np.asarray(uq))], axis=-1).reshape(-1, 3))
        # one surface for strap fitting
        allv, allf = [], []
        off_n = 0
        for o in [c for c in self.root.children if c.name.startswith(self.name + '_')
                  and c.name.split('_')[-1].split('.')[0] in ('bill', 'ramus', 'pouch')]:
            co, _, tri = geo.mesh_arrays(o.data)
            allv.append(co)
            allf.append(tri + off_n)
            off_n += len(co)
        self.bill_v = np.vstack(allv)
        self.bill_bvh = geo.bvh(self.bill_v, np.vstack(allf))
        self._slices = self._bill_slices()

    def _mouth_line(self, s_path):
        """The shut gape: a dark seam between the jaws, carried back across the face to under the eye."""
        uq = np.linspace(0.0, 0.952, 110)
        tree = self.skin_bvh
        B = Builder()
        for s in (1, -1):
            path = s_path(uq, s)
            back = []
            for x, z in ((0.027, -0.0085), (0.040, -0.0045), (0.052, -0.0015)):
                core = self.from_head(V(x, 0, z)[None])[0]
                out = self.rh @ V(0, s, 0)
                hit, _, _ = geo.ray(tree, core + out * 0.12, -out, 0.12)
                back.append((core + out * 0.024 if hit is None else hit) + out * (-0.0002 if self.closeup else 0.0005))
            line = catmull(back + path[4::3].tolist(), 150)
            # close to, the end on the face fades into the skin instead of ending as a black wire
            r = np.interp(np.linspace(0, 1, len(line)), [0, 0.35 if self.closeup else 0.2, 0.9, 1],
                          [0.00005 if self.closeup else 0.0002, 0.0010, 0.0010, 0.0006])
            v, q, t = geo.tube(line, r, 10)
            B.add(v, q, t, color=(0.050, 0.014, 0.006))
        self.bind_part(B.object(self.name + '_gape', mats.skin('nail'), self.root), 'head')

    def _bill_slices(self):
        """The bill and pouch as boxes along the bill's own axis: a quick no for whatever is nowhere near them."""
        q = (self.bill_v - self.bill_origin) @ self.bill_R
        at = np.linspace(q[:, 0].min(), q[:, 0].max(), 41)
        k = np.clip(np.searchsorted(at, q[:, 0], 'right') - 1, 0, 39)
        lo, hi = np.full((40, 2), 9.0), np.full((40, 2), -9.0)
        np.minimum.at(lo, k, q[:, 1:])
        np.maximum.at(hi, k, q[:, 1:])
        step = at[1] - at[0]
        lo = np.minimum(lo, np.minimum(np.vstack([lo[1:], lo[-1:]]), np.vstack([lo[:1], lo[:-1]]))) - 0.002
        hi = np.maximum(hi, np.maximum(np.vstack([hi[1:], hi[-1:]]), np.vstack([hi[:1], hi[:-1]]))) + 0.002
        return at[:-1] - step * 0.5, at[1:] + step * 0.5, lo, hi

    def pierces(self, lines):
        """Which polylines (m, k, 3) cross the bill or pouch, or end inside. A bird presses these flat."""
        lines = np.asarray(lines, float)
        hit = np.zeros(len(lines), bool)
        if not len(lines):
            return hit
        x0, x1, lo, hi = self._slices
        q = (lines - self.bill_origin) @ self.bill_R
        a, b = q.min(axis=1), q.max(axis=1)
        near = np.where((b[:, 0] > x0[0]) & (a[:, 0] < x1[-1]) & (b[:, 1] > lo[:, 0].min()) & (a[:, 1] < hi[:, 0].max())
                        & (b[:, 2] > lo[:, 1].min()) & (a[:, 2] < hi[:, 1].max()))[0]
        a, b = a[near][:, None], b[near][:, None]
        near = near[((b[..., 0] > x0) & (a[..., 0] < x1) & np.all((b[..., 1:] > lo) & (a[..., 1:] < hi), axis=2)).any(axis=1)]
        side = self.rh @ V(0, 1, 0)
        for k in range(lines.shape[1] - 1):
            a, b = lines[near, k], lines[near, k + 1]
            bad = geo.crossing(self.bill_bvh, a, b)
            # shut in: the bill on both sides of its end
            r = q[near, k + 1]
            i = np.where(~bad & (r[:, 1] > lo[:, 0].min()) & (r[:, 1] < hi[:, 0].max()))[0]
            for s in (1.0, -1.0):
                i = i[~np.isnan(geo.distances(self.bill_bvh, b[i], side * s, 0.10))]
            bad[i] = True
            hit[near[bad]] = True
            near = near[~bad]
        return hit

    def _wet(self, strap_u, tip_drip):
        """The small surface beads are independent of the drop under the hook."""
        rng = np.random.default_rng(self.seed + 5)
        R = self.bill_R
        side, up = R[:, 1], R[:, 2]
        B = Builder()
        for _ in range(int(230 * self.detail)):
            u = rng.uniform(0.06, 0.93)
            if any(abs(u - s) < 0.045 for s in strap_u):
                continue
            a = rng.uniform(-1.1, math.pi + 1.1)
            c = self.bill_axis([u])[0] - up * 0.006
            d = side * math.cos(a) + up * math.sin(a)
            hit, nor, _ = geo.ray(self.bill_bvh, c + d * 0.16, -d, 0.17)
            if hit is None:
                continue
            nor = nor if np.dot(nor, d) > 0 else -nor
            r = 0.00035 + 0.0012 * rng.random() ** 2.5
            v, q = geo.ellipsoid(hit + nor * r * 0.30, (r, r, r * 0.85), nu=7, nv=10)
            B.add(v, q)
        if tip_drip:
            tip = self.bill_axis([0.995])[0] - up * 0.0245
            for off, r, rz in ((0.0, 0.0011, 1.8), (-0.0042, 0.0029, 1.15)):
                v, q = geo.ellipsoid(tip + V(0, 0, off), (r, r, r * rz), nu=12, nv=16)
                B.add(v, q)
        self.bind_part(B.object(self.name + '_beads', mats.droplet(), self.root), 'head')

    # ------------------------------------------------------------ body feathers

    def _body_feathers(self):
        """Real feathers everywhere that is not under cloth: long on the body, short and flat up the neck,
        tiny on the head, ending on the face in a clean line."""
        rng = self.rng
        v, n, tris = self.skin_v, self.skin_n, self.skin_tris

        def info(pts):
            region, t, idx, bl, hl = self.classify(pts)
            x, z = bl[:, 0], bl[:, 2]
            lb = np.full(len(pts), 0.074)
            lb = np.where(z > 0.055, 0.068, lb)
            lb = lb + (0.052 - lb) * smoothstep(0.06, 0.17, x)
            lb = lb + (0.100 - lb) * smoothstep(-0.14, -0.25, x)
            lb = lb + (0.034 - lb) * self._collar(pts)      # they shorten toward the neck, whose own begin there
            length = np.where(region == 2, lb, np.where(
                region == 1, np.interp(t, [0, 0.2, 0.45, 0.72, 1.0], [0.042, 0.031, 0.021, 0.0155, 0.0125]),
                0.0075 + 0.0050 * smoothstep(0.025, -0.040, hl[:, 0])))
            return region, t, idx, bl, hl, length

        def radius(pts):
            region, t, idx, bl, hl, length = info(pts)
            r = length * np.where(region == 2, 0.160, 0.200) / math.sqrt(self.detail) * (1.22 if self.lod else 1.0)
            if self.jacket is not None:
                r = np.where(self.jacket.covered(pts, margin=-0.006), 0, r)
            r = np.where(self.bald_mask(pts) > 0.4, 0, r)
            if self.downy:                              # nothing that would only be shed again below
                r = np.where((region == 0) | ((region == 1) & (t > 0.60 + 0.30 * geo.noise(pts, 23.0, self.seed + 74))), 0, r)
            return np.where(self.grows(hl), r, 0)

        pts, nor, near, _ = geo.surface_sample(v, n, tris, radius, rng)
        region, t, idx, bl, hl, length = info(pts)
        m = len(pts)
        body, neck, head = region == 2, region == 1, region == 0
        calm = np.where(body, 1.0, 0.12)
        back = -(self.rb @ V(1, 0, 0))
        flank = smoothstep(0.03, 0.12, np.abs(bl[:, 1]))
        d = np.tile(back, (m, 1))
        d[:, 2] -= 0.38 * flank + 0.1
        d[neck] = -self.curve_T[idx[neck]] + V(0, 0, -0.12)
        d[head] = -(self.rh @ V(1, 0, 0.12))
        f = d - nor * np.sum(d * nor, axis=1)[:, None]
        bad = np.linalg.norm(f, axis=1) < 0.2
        f[bad] = V(0, 0, -1) - nor[bad] * nor[bad, 2:3]
        f = norm(f)
        # the body lies flat and closed, as a white pelican's does; only a few feathers are out of place
        lift = np.where(body, np.where(bl[:, 0] > 0.12, 0.060, 0.038) * self.shape['plume'], 0.055) \
            + np.abs(rng.normal(0, 0.045, m)) * np.where(body, 0.30, 0.4)
        ruffle = geo.noise(pts, 16.0, 21)
        lift = lift + self.scruff * smoothstep(0.70, 0.86, ruffle) * np.where(body, 0.07, 0.034)
        wild = (rng.random(m) < 0.006 * self.scruff) & body
        lift = lift + wild * rng.uniform(0.15, 0.40, m)
        yaw = rng.normal(0, 0.05, m) + wild * rng.normal(0, 0.35, m) \
            + (geo.noise(pts, 11.0, 22) - 0.5) * np.where(body, 0.25, 0.084) * self.scruff
        side = np.cross(nor, f)
        f = f * np.cos(yaw)[:, None] + side * np.sin(yaw)[:, None]
        X = f * np.cos(lift)[:, None] + nor * np.sin(lift)[:, None]
        L = length * rng.uniform(0.88, 1.12, m) * np.where(wild, 1.2, 1.0) * np.where(body, self.shape['plume'], 1.0)
        W = L * np.where(body, 0.46, 0.36) * rng.uniform(0.88, 1.12, m)
        if self.lod:
            L, W = L * 1.08, W * 1.18

        col = np.tile(V(0.80, 0.775, 0.72), (m, 1))
        col[body] = (0.86, 0.845, 0.805)
        col *= (1 + rng.normal(0, 0.018, m))[:, None]

        def mix(mask, c):
            col[:] = col * (1 - mask[:, None]) + np.array(c) * mask[:, None]
        mix(smoothstep(0.04, 0.13, bl[:, 2]) * 0.20, (0.78, 0.775, 0.75))
        grime = smoothstep(-0.05, -0.18, bl[:, 2]) * 0.30 * body
        grime = np.maximum(grime, smoothstep(0.62, 0.84, geo.fbm(pts, 9.0, 4, 23)) * 0.22)
        mix(grime, (0.52, 0.43, 0.29))
        base = self.c + self.rb @ V(0.235, 0, 0.055)
        tuft = smoothstep(0.13, 0.05, np.linalg.norm((pts - base) * V(1, 1.3, 1), axis=1))
        mix(0.55 * tuft * smoothstep(0.35, 0.75, geo.fbm(pts, 45.0, 3, 24) + tuft * 0.2), (0.62, 0.50, 0.27))
        col *= np.array(self.shape['tint'])

        root = pts - nor * np.where(body, 0.0012, 0.0003)[:, None]
        half = norm(np.cross(nor, X)) * (W * 0.5)[:, None]
        mid, tip = root + X * (L * 0.45)[:, None], root + X * L[:, None]
        clear = ~(self.pierces(np.stack([root, mid, tip], axis=1))
                  | self.pierces(np.stack([root, mid + half, tip], axis=1))
                  | self.pierces(np.stack([root, mid - half, tip], axis=1)))
        nb_short, nb_long, nseg = (4, 6, 2) if self.lod else (7, 14, 3)
        # torso feathers that only follow the body bone cost nothing to re-pose: keep them apart
        still = (self.skin_w[0][near, 0] == BI['body']) & (self.skin_w[1][near, 0] > 0.995)
        # Under the long down the head has no contour feathers, nor has the neck above its lowest 40%.
        shed = np.zeros(m, bool)
        if self.downy:
            # Stagger the last row of contour feathers to break the line across the lit throat.
            shed = head | (neck & (t > 0.55 + 0.30 * geo.noise(pts, 23.0, self.seed + 74)))
        for sel, nb in ((~body & clear, nb_short), (body & clear & still, nb_long), (body & clear & ~still, nb_long)):
            if not sel.any():
                continue
            fs = FeatherSet()
            fs.add(root[sel], X[sel], nor[sel], L[sel], W[sel], col[sel],
                   curl=rng.normal(-0.015, 0.016, sel.sum()) * calm[sel],
                   bend=rng.normal(0, 0.025, sel.sum()) * calm[sel], tip=np.where(body[sel], 0.95, 0.90))
            B = Builder()
            on_body = nb == nb_long
            owner = realise(fs, 'vane' if on_body else 'contour', nb, rng, B, nseg=nseg)
            # shed after realise, not before: every other feather then draws the same random numbers
            v_, col_, f4, _ = B.arrays()
            stay = ~shed[sel][owner]
            f4 = (np.cumsum(stay) - 1)[f4[stay[f4].all(axis=1)]]
            ob = geo.mesh_obj(self.name + '_plumage', v_[stay], f4, color=col_[stay],
                              mat=mats.slick() if self.slick else mats.plume() if on_body else mats.feather(), parent=self.root, smooth=True,
                              attrs={'fuv': (B.fuv()[stay], 'FLOAT_VECTOR')})
            near_i = near[sel][owner[stay]]
            self.bind_part(ob, weights=(self.skin_w[0][near_i], self.skin_w[1][near_i]))
            if on_body and not self.lod:
                pts4, rr, c4, own = loose_barbs(fs, 'vane', rng.integers(1 << 30), 84)
                if len(pts4):
                    self._bind_to_skin(self._strands(self.name + '_fringe', pts4, rr, c4), near[sel][own])
        if not self.downy or self.shape['crest'] > 1.5:        # the rider keeps the tall crest it is drawn with
            self._crest()

    def _crest(self):
        """The short pale-yellow plumes a white pelican carries on its nape, swept back along the neck."""
        rng = np.random.default_rng(self.seed + 17)
        v, n, tris = self.skin_v, self.skin_n, self.skin_tris

        def radius(pts):
            hl = self.to_head(pts)
            on = (hl[:, 0] > -0.064) & (hl[:, 0] < -0.030) & (hl[:, 2] > 0.006) & (np.abs(hl[:, 1]) < 0.020) \
                & (np.linalg.norm(hl, axis=1) < 0.085)
            return np.where(on, 0.0036 * self.shape['crest'] / math.sqrt(self.detail), 0.0)

        pts, nor, near, _ = geo.surface_sample(v, n, tris, radius, rng)
        m = len(pts)
        if not m:
            return
        lift = rng.uniform(0.15, 0.55, m)[:, None]
        jitter = rng.normal(0, 0.13, (m, 3)) * self.scruff * self.shape['crest']
        L = rng.uniform(0.030, 0.062, m) * self.shape['crest']
        col = np.array(self.shape['crest_col']) * (1 + rng.normal(0, 0.06, m))[:, None]
        curl, bend = rng.normal(-0.05, 0.05, m), rng.normal(0, 0.08, m)
        back, up = self.rh @ V(1, 0, 0), self.rh @ V(0, 0, 1)

        def shape(raised):
            X = norm(-back + V(0, 0, -0.85) + nor * lift + jitter)
            if raised:
                high = norm(-back * self.shape['crest_back'] + up * 1.0 + nor * lift * 0.6 + jitter * 1.6)
                X = norm(X * (1 - raised) + high * raised)
            fs = FeatherSet()
            fs.add(pts - nor * 0.0004, X, nor, L * (1 + 0.15 * raised), L * 0.17, col, curl=curl, bend=bend, tip=0.95)
            B = Builder()
            realise(fs, 'pointed', 8, np.random.default_rng(self.seed + 18), B)
            return B

        ob = shape(0.0).object(self.name + '_crest', mats.feather(), self.root, smooth=True)
        self.bind_part(ob, 'head')
        self.morphs.append(('shape', ob, lambda fear, blink, crest: shape(crest).arrays()[0]))

    # ------------------------------------------------------------ wings and tail

    def _wing_layout(self):
        """Per-feather parameters for the folded and the spread wing, both sides."""
        rng = np.random.default_rng(self.seed + 7)
        rows = [
            # name, kind, nbarbs, count, x0, x1, th0, th1, length, width, offset, colour, arm0, arm1, aft
            ('marginal', 'vane', 9, 150, 0.222, 0.150, -0.22, 1.12, 0.034, 0.52, 0.013, (0.86, 0.845, 0.80), 0.0, 0.72, 0.0),
            ('lesser', 'vane', 12, 130, 0.185, 0.080, -0.10, 0.96, 0.050, 0.48, 0.028, (0.85, 0.83, 0.78), 0.0, 0.75, 0.02),
            ('median', 'vane', 13, 66, 0.115, 0.010, -0.18, 0.80, 0.092, 0.40, 0.026, (0.85, 0.835, 0.79), 0.0, 0.70, 0.05),
            ('greater', 'blade', 18, 38, 0.040, -0.050, -0.28, 0.58, 0.150, 0.32, 0.021, (0.82, 0.805, 0.76), 0.05, 0.68, 0.09),
            ('secondary', 'flight', 26, 20, -0.010, -0.090, -0.36, 0.20, 0.215, 0.22, 0.013, (0.070, 0.062, 0.058), 0.1, 0.66, 0.12),
            ('scapular', 'blade', 16, 70, 0.165, -0.040, 0.72, 1.52, 0.125, 0.34, 0.026, (0.84, 0.82, 0.775), 0.0, 0.1, 0.05),
            ('tertial', 'blade', 22, 22, -0.025, -0.125, 0.42, 1.12, 0.200, 0.29, 0.020, (0.79, 0.77, 0.725), 0.02, 0.2, 0.10),
            ('primary', 'flight', 34, 11, -0.050, -0.135, -0.34, 0.18, 0.345, 0.155, 0.011, (0.013, 0.011, 0.010), 0.66, 1.0, 0.08),
        ]
        out = []
        for side in (1, -1):
            arm = np.array([(0.12, 0.13 * side, 0.07), (0.06, 0.37 * side, 0.11), (0.13, 0.63 * side, 0.10),
                            (0.04, 0.88 * side, 0.08)])
            for name, kind, nb, count, x0, x1, t0, t1, length, wr, offset, colr, a0, a1, aft in rows:
                if self.has_grips and name in ('marginal', 'lesser', 'median', 'greater', 'secondary'):
                    continue                    # the side of the wing has gone forward to the grips
                k = np.arange(count)
                fx = (k * 0.618034) % 1.0
                ft = (k + 0.5) / count
                x = x0 + (x1 - x0) * np.clip(fx + rng.normal(0, 0.05, count), 0, 1)
                th = t0 + (t1 - t0) * np.clip(ft + rng.normal(0, 0.03, count), 0, 1)
                if side < 0:
                    th = math.pi - th
                # the wing's front edge is tucked down into the breast feathers
                p, nrm = self.body_point(x, th, offset * (0.30 + 0.70 * smoothstep(0.215, 0.110, x)) + rng.uniform(-0.002, 0.002, count))
                aim = self.c + self.rb @ V(-0.60, 0.050 * side, 0.01 if name != 'primary' else 0.035)
                straight = norm(aim - p)
                tang = np.tile(self.rb @ V(-1, 0, -0.16), (count, 1))
                long = {'marginal': 0.05, 'lesser': 0.1, 'median': 0.25, 'greater': 0.5, 'secondary': 0.75,
                        'scapular': 0.25, 'tertial': 0.8, 'primary': 1.0}[name]
                d = norm(tang * (1 - long) + straight * long)
                dn = np.sum(d * nrm, axis=1)[:, None]
                d = norm(d - nrm * np.minimum(dn, 0.0) * 0.9 + nrm * 0.07 + rng.normal(0, 0.035, (count, 3)))
                L = length * rng.uniform(0.86, 1.14, count) * self.shape['plume']
                col = np.array(colr) * (1 + rng.normal(0, 0.045, count))[:, None]
                # spread layout
                a = a0 + (a1 - a0) * ft
                s = geo.arclen(arm)
                pa = np.stack([np.interp(a * s[-1], s, arm[:, i]) for i in range(3)], axis=1)
                pa = pa + np.array((-aft, 0, 0)) + np.array((0, 0, offset * 0.8))
                if name == 'primary':
                    ang = ft * 1.35
                    ds = np.stack([-np.cos(ang), np.sin(ang) * side, 0 * ang - 0.03], axis=1)
                    Ls = L * 1.05
                else:
                    ds = np.tile(V(-1, 0.10 * side, -0.05), (count, 1))
                    Ls = L
                ps = self.from_body(pa)
                ds = norm(ds) @ self.rb.T
                out.append(dict(name=name, kind=kind, nb=nb, p0=p - nrm * 0.002, p1=ps, d0=d, d1=ds, n0=nrm,
                                n1=np.tile(self.rb @ V(0, 0, 1), (count, 1)), L0=L, L1=Ls, W=L * wr, col=col,
                                side=side, rows=(x0, x1)))
        return out

    def _rider_coverts(self, B, side):
        """Short overlapping rows left on the flank when the rest of the wing reaches forward."""
        rng = np.random.default_rng(self.seed + 137 + (side > 0))
        # From the black primaries towards the shoulder. Stagger roots around the body and
        # vary the trailing edge so the three rows don't read as stripes in profile.
        for count, x0, x1, low, high, length, width, kind, barbs in (
                (29, -0.036, 0.045, -0.27, 0.70, 0.087, 0.033, 'blade', 14),
                (38,  0.020, 0.119, -0.21, 0.80, 0.064, 0.027, 'vane', 12),
                (47,  0.090, 0.171, -0.12, 0.87, 0.046, 0.022, 'vane', 10)):
            k = np.arange(count)
            a = (k + rng.uniform(0.1, 0.9, count)) / count
            th = low + (high - low) * a
            x = x0 + (x1 - x0) * ((k * 0.618034 + rng.uniform(-0.04, 0.04, count)) % 1.0)
            run = length * rng.uniform(0.82, 1.16, count)
            fall = run * rng.uniform(0.65, 2.50, count)
            # Sink the shafts into the tapered underwing, including along the lower edge.
            bed = 0.002 + 0.009 * smoothstep(-0.34, -0.042, th) * smoothstep(1.15, 0.852, th)
            if side < 0:
                th, fall = math.pi - th, -fall
            root, n = self.body_point(x, th, bed - rng.uniform(0.001, 0.003, count))
            tip, nt = self.body_point(x - run, th - fall, rng.uniform(0.020, 0.027, count))
            # A shallow bow clears the convex backing, then turns the tips back onto the next row.
            normal = norm(n + nt)
            bow = rng.uniform(0.007, 0.013, count)
            axis = tip - root + normal * bow[:, None]
            size = np.linalg.norm(axis, axis=1)
            tone = (0.90 + 0.10 * smoothstep(0.0, 0.56, a)) * rng.normal(1.0, 0.046, count)
            fs = FeatherSet()
            fs.add(root, axis, normal, size, width * rng.uniform(0.88, 1.14, count),
                   V(0.84, 0.82, 0.78) * tone[:, None], curl=-bow / size,
                   bend=rng.normal(0, 0.029, count), tip=rng.uniform(0.80, 0.94, count))
            realise(fs, kind, barbs, rng, B, count=4, nseg=2)

    def _wing_meshes(self, spread, splay=0.0, loose=None):
        rng = np.random.default_rng(self.seed + 8)
        spread = spread * (1 - splay)        # a flung wing is its own mesh; what is left lies on the body
        res = {}
        for side in (1, -1):
            B = Builder()
            for r in self.wing_rows:
                if r['side'] != side:
                    continue
                fs = FeatherSet()
                k = spread
                d = norm(r['d0'] * (1 - k) + r['d1'] * k)
                nrm = norm(r['n0'] * (1 - k) + r['n1'] * k)
                size = 1.0
                if splay:
                    if r['name'] in ('secondary', 'primary'):   # gone out with the arm
                        size = 1 - 0.995 * splay
                    else:                                       # knocked loose and standing up wet
                        jr = np.random.default_rng(self.seed + 31 + len(r['L0']) + (r['side'] > 0))
                        d = norm(d + splay * (nrm * jr.uniform(0.0, 0.27, len(r['L0']))[:, None]
                                              + jr.normal(0, 0.12, (len(r['L0']), 3))))
                fs.add(r['p0'] * (1 - k) + r['p1'] * k, d, nrm, (r['L0'] * (1 - k) + r['L1'] * k) * size,
                       r['W'] * size, r['col'],
                       curl=rng.normal(-0.02, 0.018, len(r['L0'])), bend=rng.normal(0, 0.02, len(r['L0'])),
                       tip=0.80 if r['name'] != 'primary' else 0.6)
                if loose is not None and r['name'] not in ('primary', 'secondary'):
                    loose[side].append(loose_barbs(fs, r['kind'], self.seed + 300 + len(loose[side]),
                                                   {'marginal': 90, 'lesser': 100, 'median': 130}.get(r['name'], 170), (0.95, 1.16)))
                realise(fs, r['kind'], max(6, r['nb'] // 2) if self.lod else r['nb'], rng, B, count=4,
                        nseg=2 if self.lod else 3)
            # a soft underwing so no gap ever shows between the rows
            xs = np.linspace(0.150, -0.13, 44)
            ths = np.linspace(-0.34, 1.15, 30)
            X, T = np.meshgrid(xs, ths, indexing='ij')
            edge = smoothstep(0, 0.2, (T - ths[0]) / 1.49) * smoothstep(0, 0.2, 1 - (T - ths[0]) / 1.49)
            off = 0.002 + 0.009 * edge * smoothstep(-0.13, -0.05, X)
            th = T if side > 0 else math.pi - T
            p, nrm = self.body_point(X.ravel(), th.ravel(), off.ravel())
            if spread < 0.5:
                p = p + nrm * ((geo.noise(p, 40.0, 25) - 0.5) * 0.006)[:, None]
                B.add(p, geo.grid_faces(len(xs), len(ths), flip=side < 0), color=(0.66, 0.64, 0.59))
            else:
                B.add(np.tile(self.c, (len(p), 1)), geo.grid_faces(len(xs), len(ths)), color=(0.66, 0.64, 0.59))
            if self.is_rider:
                self._rider_coverts(B, side)
            res[side] = B
        return res

    def _wings(self):
        self.wing_rows = self._wing_layout()
        loose = None if self.lod or self.p['wing'] else {1: [], -1: []}
        res = self._wing_meshes(self.p['wing'], loose=loose)
        self.wing_obs, self.wing_fringe = {}, []
        for side in (1, -1) if loose else ():
            pts4, rr, c4 = (np.concatenate([q[j] for q in loose[side]]) for j in range(3))
            ob = self._strands(self.name + '_fringe_wing', pts4, rr, c4)
            self.wing_fringe.append(ob)
            self.bind_part(ob, 'wingL' if side > 0 else 'wingR')
        for side, B in res.items():
            ob = B.object(self.name + '_wing', mats.plume(), self.root)
            self.wing_obs[side] = ob
            self.bind_part(ob, 'wingL' if side > 0 else 'wingR')

    def _wing_shape(self, spread, splay=0.0):
        res = self._wing_meshes(spread, splay)
        for side, ob in self.wing_obs.items():
            part = self.part(ob)
            part.rest = res[side].arrays()[0]
            part._groups = None
            part.dirty = True
            if part.rigid is not None:
                part.write(part.rest)
        for ob in self.wing_fringe:             # single barbs belong to the folded wing only
            _hide(ob, spread > 0.01 or splay > 0.04)
        self.built_wing = (spread, splay)

    def _tail(self):
        rng = np.random.default_rng(self.seed + 9)
        fs = FeatherSet()
        for layer, (count, length, off) in enumerate(((16, 0.150, 0.004), (13, 0.115, 0.012))):
            k = np.linspace(-1, 1, count)
            th = math.pi / 2 - k * 1.35
            p, nrm = self.body_point(np.full(count, -0.275 + 0.02 * layer), th, off)
            d = np.stack([-np.ones(count), k * 0.30, -0.10 - 0.12 * np.abs(k)], axis=1)
            fs.add(p, norm(d) @ self.rb.T, norm(nrm + self.rb @ V(0, 0, 1.5)),
                   length * rng.uniform(0.9, 1.1, count) * self.shape['plume'], length * 0.38,
                   V(0.83, 0.81, 0.765) * np.array(self.shape['tint']) * (1 + rng.normal(0, 0.03, count))[:, None],
                   curl=rng.normal(0, 0.012, count), tip=0.8)
        B = Builder()
        realise(fs, 'blade', 9 if self.lod else 20, rng, B)
        self.bind_part(B.object(self.name + '_tail', mats.slick() if self.slick else mats.plume(), self.root), 'tail')

    # ------------------------------------------------------------ wing tips as hands

    def _hands(self, grips):
        """Each wing carried forward and down to a handlebar grip as the drawing has it, finger feathers
        curled round the bar. hold() keeps them on the grips from then on."""
        self.grips = [V(*g) for g in grips]
        for side, G in zip((1, -1), self.grips):
            ob = self._hand(side, G, self._hand_roots(side)).object(
                '%s_hand%s' % (self.name, 'L' if side > 0 else 'R'), mats.plume(), self.root)
            self.hand_obs.append((side, ob))
        self._held = self._hand_state()

    def _hand_roots(self, side):
        """Where the wing leaves the body in the current pose: shoulder, rear flank, lower flank."""
        mirror = (lambda th: th) if side > 0 else (lambda th: math.pi - th)
        pts = np.vstack([self.body_point(np.array([0.145]), mirror(0.62), -0.004)[0],
                         self.body_point(np.array([-0.135]), mirror(-0.15), 0.030)[0],
                         self.body_point(np.array([-0.005]), mirror(-0.70), 0.040)[0]])
        return self.moved(pts, 'body')

    def _hand_state(self):
        return np.concatenate([self._hand_roots(1), self._hand_roots(-1), np.array(self.grips),
                               np.outer(self.p['wing_lift'], (1.0, 0.0, 0.0))])

    def hold(self, grips=None):
        """Keep the wing tips on their grips: pass new (left, right) points in bird space when what is
        held moves (handlebars that steer or buckle). pose() calls this, so the tips stay put however
        the body bobs; only the wing between shoulder and grip changes shape."""
        if not self.hand_obs:
            return
        if grips is not None:
            self.grips = [V(*g) for g in grips]
        state = self._hand_state()
        if np.allclose(state, self._held, atol=1e-5):
            return
        self._held = state
        for (side, ob), G in zip(self.hand_obs, self.grips):
            geo.set_verts(ob, self._hand(side, G, self._hand_roots(side)).arrays()[0])

    def _hand(self, side, G, roots):
        """One wing from the shoulder to grip G, with its fingers. Seeded by side, so every call has the
        same vertices in the same order."""
        rng = np.random.default_rng(self.seed + 41 + (side > 0))
        white = V(0.85, 0.835, 0.79)
        black = V(0.017, 0.014, 0.012)
        S, rear, flank = roots
        lift = self.p['wing_lift'][0 if side > 0 else 1]
        W = G + V(-0.052, 0.004 * side, 0.030)
        E = (S + W) / 2 + V(0.004, 0.030 * side + 0.050 * lift * side, 0.040 + 0.070 * lift)
        B = Builder()
        wing_blade(B, [S, E, W, G + V(-0.018, 0.002 * side, 0.026)],
                   [rear, flank, W + V(-0.090, 0.004 * side, -0.060), W + V(-0.010, 0.002 * side, -0.030)],
                   V(0.0, 1.0 * side, 0.0), rng, self.lod)
        # primaries: the black tips trailing back under the hand
        m = 9
        k = np.linspace(0, 1, m)
        fs = FeatherSet()
        fs.add(W + V(0.016, 0.006 * side, -0.004) - np.outer(k, V(0.040, 0.0, 0.022)),
               norm(V(-1.0, 0.0, -0.30) + np.outer(k, V(0.15, 0.0, -0.30)) + rng.normal(0, 0.025, (m, 3))),
               V(0.0, 1.0 * side, 0.12), 0.105 + 0.045 * np.sin(math.pi * (0.2 + 0.7 * k)), 0.030,
               black * (1 + rng.normal(0, 0.08, m))[:, None], curl=rng.normal(0, 0.012, m), tip=0.7)
        realise(fs, 'flight', 22, np.random.default_rng(self.seed + 29), B)
        # three fingers over the top of the grip, down its front and under it, clear of one another
        along = norm(V(0.90, 0.0, 0.38))                 # the grip tube runs forward and up
        up = norm(np.cross(along, V(0.0, 1.0, 0.0)))
        up = up if up[2] > 0 else -up
        for j in range(3):
            c = G + along * ((j - 1.0) * 0.027) + V(0, 0.006 * side * (j - 1.0), 0)
            ang = np.linspace(math.radians(160), math.radians(-72 - 14 * (j % 2)), 26)
            r = np.interp(np.linspace(0, 1, 26), [0, 0.2, 1], [0.030, 0.0215, 0.0185])
            # round the tube in the plane across it: up, then out to the side away from the bird
            away = V(0.0, 1.0 * side, 0.0)
            wrap = c + (up * np.sin(ang)[:, None] - away * np.cos(ang)[:, None]) * r[:, None] \
                + along * (0.010 * np.linspace(0, 1, 26))[:, None]
            line = catmull([W + V(0, 0.012 * side * (j - 1.0), 0)] + wrap[::3].tolist() + [wrap[-1].tolist()], 40)
            thick = np.interp(np.linspace(0, 1, 40), [0, 0.45, 0.85, 1], [0.0115, 0.0086, 0.0062, 0.0014])
            v, q, t = geo.tube(line, thick, 12)
            B.add(v, q, t, color=white * 0.92)
            T = norm(np.gradient(line, axis=0))
            fs = FeatherSet()
            i = np.arange(3, 34, 5)
            outward = norm(line[i] - c - along * ((line[i] - c) @ along)[:, None])
            fs.add(line[i] + outward * thick[i][:, None] * 0.8, norm(T[i] + outward * 0.20), outward,
                   0.026, 0.012, white * (1 + rng.normal(0, 0.05, len(i)))[:, None], curl=0.25, tip=0.9)
            realise(fs, 'pointed', 8, np.random.default_rng(self.seed + 25 + j), B)
        return B

    # ------------------------------------------------------------ crashed: sprawled and soaked

    # right and left wing flung out, bird space on level ground: elbow, wrist, hand along the front edge, then
    # the trailing edge from the flank to the tip. The right lies flat; the left is folded under the fall.
    SPLAY = {-1: (((-0.01, -0.33, 0.052), (0.15, -0.57, 0.036), (0.05, -0.79, 0.026)),
                  ((-0.18, -0.13, 0.150), (-0.24, -0.36, 0.135), (-0.10, -0.62, 0.095), (-0.14, -0.84, 0.040))),
             1: (((0.03, 0.33, 0.235), (0.19, 0.50, 0.110), (0.14, 0.70, 0.045)),
                 ((-0.13, 0.15, 0.300), (-0.21, 0.34, 0.390), (-0.12, 0.57, 0.270), (-0.10, 0.78, 0.090)))}

    def _sprawl(self):
        """The wings of a crashed bird as their own meshes, wet clumps over breast, back and neck, and a
        soaked, muddied colouring for the plumage. All of it comes and goes with the pose's splay, gradually:
        the bird gathers itself up over a second and nothing may pop."""
        for side in (1, -1):
            B = self._splay_wing(side, 1.0)
            v, col, f4, f3 = B.arrays()
            black = col.max(axis=1) < 0.20                  # flight feathers: no pale road mud on them
            wet = np.where(black[:, None], col, self._wet_colour(v, col))
            ob = geo.mesh_obj('%s_splay%s' % (self.name, 'L' if side > 0 else 'R'), v, f4, f3,
                              color=wet, mat=mats.plume(), parent=self.root)
            ob.data.materials.append(mats.flight_wet())     # and a water film of their own
            first = np.concatenate([f4[:, 0], f3[:, 0]])
            ob.data.polygons.foreach_set('material_index', black[first].astype(np.int32))
            self.splay_obs.append((side, ob))
            self._splay_away.append(v)
        self.soak()

    def soak(self):
        """Wet clumps and a soaked colour, as far as the pose's `wet` (or splay) says. Returns the clumps' object."""
        self._splay_clumps()
        for part in self.parts:
            if any(s in part.ob.name for s in ('_plumage', '_wing', '_down', '_tail', '_fringe')):
                dry = get_colour(part.ob)
                # every fourth point is looked at, and its neighbours (a strand, a row of barbs) take after it
                step = 1 if part.ob.type == 'CURVES' else 4
                was = dry[::step].astype(float)
                turn = (self._wet_colour(np.asarray(part.rest[::4], float), was) + 0.002) / (was + 0.002)
                wet = dry * np.repeat(turn, step, axis=0)[:len(dry)].astype(np.float32)
                self.splay_dry.append((part.ob, dry.astype(np.float16), wet.astype(np.float16)))
        self._splay_built, self._splay_wet = None, None
        self._sprawl_update()
        return self.splay_tufts

    def _wet_colour(self, pts, col):
        """Rain-soaked and rolled in the road: darker where water lies in the feathers, brown where it hit."""
        soak = smoothstep(0.46, 0.70, geo.fbm(pts, 15.0, 3, 71))[:, None]
        col = col * V(0.84, 0.83, 0.80) * (1 - 0.34 * soak)
        bl = self.to_body(pts)
        low = smoothstep(0.02, -0.14, bl[:, 2]) * 0.16 + smoothstep(0.02, 0.12, bl[:, 1]) * 0.05      # it slid on its left side
        mud = smoothstep(0.55, 0.74, geo.fbm(pts, 8.0, 4, 72) + low + 0.02)[:, None] * 0.72
        col = col * (1 - mud) + V(0.17, 0.125, 0.080) * mud
        # where the road took the skin off: the front of the left wing, the left knee of the neck
        graze = np.minimum(np.linalg.norm((bl - V(0.150, 0.150, 0.015)) * V(1, 1, 1.5), axis=1) / 0.062,
                           np.linalg.norm((bl - V(0.250, 0.060, 0.150)) * V(1, 1, 1.0), axis=1) / 0.040)
        graze = smoothstep(1.0, 0.45, graze + (geo.fbm(pts, 55.0, 4, 78) - 0.5) * 1.5)[:, None] * 0.80
        return col * (1 - graze) + V(0.155, 0.030, 0.018) * graze

    def _splay_wing(self, side, k):
        """One wing from the shoulder: k = 1 flung out on the stones, k = 0 still along the flank. Seeded by
        side, so every call has the same vertices in the same order."""
        rng = np.random.default_rng(self.seed + 61 + (side > 0))
        S = self._hand_roots(side)[0]
        front, back = (np.array(q) for q in self.SPLAY[side])
        front0 = S + np.array([(-0.08, 0.015 * side, 0.0), (-0.17, 0.0, -0.02), (-0.27, -0.02 * side, -0.045)])
        back0 = S + np.array([(-0.05, 0.0, -0.09), (-0.14, 0.005 * side, -0.11), (-0.22, -0.01 * side, -0.10),
                              (-0.31, -0.03 * side, -0.07)])
        front = front0 + (front - front0) * k
        back = back0 + (back - back0) * k
        lead = [S] + list(front)
        white = V(0.85, 0.835, 0.79)
        ink = V(0.125, 0.116, 0.110)              # wet black: charcoal, or it is lost on black stones

        def pied(col, along, across):
            """A white pelican's wing seen from above: black from just past the wrist to the tip, and black
            along the back of the arm behind the white coverts."""
            along, across = np.broadcast_to(along, len(col)), np.broadcast_to(across, len(col))
            ragged = 0.030 * np.sin(along * 173.0 + across * 61.0)        # no ruled line between them
            black = (across + ragged > 0.58) | (along + 0.14 * across + ragged > 0.78)
            tone = np.clip(col[:, :1] / 0.85, 0.7, 1.15)                  # each feather keeps its own
            return np.where(black[:, None], ink * tone, col)

        B = Builder()
        wing_blade(B, lead, list(back), V(0.0, 0.0, 1.0), rng, self.lod, paint=pied,
                   bone=(0.014, 0.008, 0.001))                 # thinned out: a bare rod there caught the moon
        A, Z = catmull(lead, 48), catmull(list(back), 48)
        T = norm(np.gradient(A, axis=0))
        # small feathers wrapped round the front of the arm, from under it to the top: no bare muscle shows
        m = 460
        u = (np.arange(m) + rng.uniform(0.2, 0.8, m)) / m * 0.96
        i = (u * 47).astype(int)
        C = norm(Z[i] - A[i])
        ang = rng.uniform(-1.7, 1.9, m)
        out = norm(-C * np.cos(ang)[:, None] + V(0, 0, 1) * np.sin(ang)[:, None])
        girth = np.interp(u, [0, 0.4, 1], [0.0165, 0.0135, 0.009])
        fs = FeatherSet()
        fs.add(A[i] + out * girth[:, None], norm(C - T[i] * 0.55 + rng.normal(0, 0.16, (m, 3))), out,
               rng.uniform(0.030, 0.058, m) * (1 - 0.4 * u), rng.uniform(0.012, 0.019, m),
               pied(white * rng.uniform(0.70, 1.02, m)[:, None], u, 0.0), curl=rng.normal(-0.05, 0.04, m),
               tip=0.88)
        realise(fs, 'contour', 7 if self.lod else 10, np.random.default_rng(self.seed + 34), B, nseg=2)
        # the long dark secondaries, standing well out past the coverts along the trailing edge
        m = 30
        u = np.linspace(0.03, 0.80, m) + rng.normal(0, 0.008, m)
        i = np.clip((u * 47).astype(int), 0, 47)
        chord = Z[i] - A[i]
        deep = np.linalg.norm(chord, axis=1)
        fs = FeatherSet()
        fs.add(A[i] + chord * 0.58 + V(0, 0, 0.004), norm(norm(chord) - T[i] * 0.30 + rng.normal(0, 0.07, (m, 3))),
               V(0.0, 0.0, 1.0), (deep * 0.62 + 0.055) * rng.uniform(0.85, 1.12, m), rng.uniform(0.030, 0.040, m),
               ink * np.clip(1 + rng.normal(0, 0.22, m), 0.6, 1.25)[:, None], curl=rng.normal(-0.03, 0.03, m),
               bend=rng.normal(0, 0.04, m), tip=0.7)
        realise(fs, 'blade', 16 if self.lod else 26, np.random.default_rng(self.seed + 35), B)   # closed vanes
        for root, x, length in zip(fs.root[0], fs.x[0], fs.length[0]):      # pale shafts: they count the feathers
            line = root + np.outer(np.linspace(0, 0.82, 8), x * length) + V(0, 0, 0.0045)
            v, q, t = geo.tube(line, np.linspace(0.0019, 0.0006, 8), 6)
            B.add(v, q, t, color=(0.30, 0.29, 0.26))
        # coverts knocked up out of their rows
        m = 70
        u, f = rng.uniform(0.04, 0.86, m), rng.uniform(0.02, 0.28, m)
        i = (u * 47).astype(int)
        chord = Z[i] - A[i]
        fs = FeatherSet()
        fs.add(A[i] + chord * f[:, None] + V(0, 0, 0.024),
               norm(norm(chord) + rng.normal(0, 0.20, (m, 3)) + V(0, 0, 0.10)), V(0.0, 0.0, 1.0),
               rng.uniform(0.045, 0.080, m), rng.uniform(0.018, 0.026, m),
               pied(white * rng.uniform(0.74, 1.04, m)[:, None], u, f + 0.16), curl=rng.normal(-0.06, 0.04, m),
               bend=rng.normal(0, 0.05, m), tip=0.85)
        realise(fs, 'vane', 10 if self.lod else 14, np.random.default_rng(self.seed + 33), B)     # round ended
        # the black primaries fanned off the hand as separate fingers past the end of the wing, pale shafted,
        # a few of them crossed and broken
        m = 11
        u = np.linspace(0, 1, m)[:, None]
        wrist, hand = front[1], front[2]
        root = wrist + (hand - wrist) * u * 0.95 + V(-0.015, 0, 0.022)
        flat = norm(V(-1.0, 0.16 * side, -0.02) * (1 - u) + V(0.06, 1.0 * side, -0.02) * u)
        d = norm(V(-1.0, 0.0, -0.12) * (1 - k) + flat * k + rng.normal(0, 0.05, (m, 3)) * V(1, 1, 0.4))
        L = 0.200 + 0.125 * np.sin(math.pi * (0.22 + 0.68 * u[:, 0])) * rng.uniform(0.85, 1.1, m)
        fs = FeatherSet()
        fs.add(root, d, V(0.0, 0.0, 1.0), L, 0.062, ink * np.clip(0.9 + rng.normal(0, 0.18, m), 0.6, 1.25)[:, None],
               curl=rng.normal(0.06, 0.04, m), bend=rng.normal(0, 0.05, m), tip=0.85)    # tips forced up off the road
        realise(fs, 'blade', 18 if self.lod else 30, np.random.default_rng(self.seed + 29), B)
        for j in range(m):
            line = root[j] + np.outer(np.linspace(0, 0.80, 8), d[j] * L[j]) + V(0, 0, 0.0050)
            line = line + np.outer(np.linspace(0, 0.80, 8) ** 2, V(0, 0, fs.curl[0][j] * L[j]))   # on the vane
            v, q, t = geo.tube(line, np.linspace(0.0022, 0.0006, 8), 6)
            B.add(v, q, t, color=(0.34, 0.32, 0.29))
        return B

    def _splay_clumps(self):
        """Soaked feathers stick together in points that stand off the body: what makes wet plumage read."""
        rng = np.random.default_rng(self.seed + 66)
        v, n, tris = self.skin_v, self.skin_n, self.skin_tris

        def on(pts, spacing):
            region, t, idx, bl, hl = self.classify(pts)
            r = np.where(region == 2, spacing, np.where((region == 1) & (t < 0.80), spacing * 0.72, 0.0))
            if self.jacket is not None:
                r = np.where(self.jacket.covered(pts, margin=-0.02), 0.0, r)
            return np.where(self.grows(hl), r, 0.0)

        heads, hn, _, _ = geo.surface_sample(v, n, tris, lambda q: on(q, 0.046), rng)
        pts, nor, near, _ = geo.surface_sample(v, n, tris, lambda q: on(q, 0.0105 / math.sqrt(self.detail)), rng)
        region, t, idx, bl, hl = self.classify(pts)
        m = len(pts)
        flow = np.where((region == 1)[:, None], -self.curve_T[idx], -(self.rb @ V(1, 0, 0.25))[None, :])
        flow = norm(flow - nor * np.sum(flow * nor, axis=1)[:, None] + V(0, 0, -0.05))
        mine = geo.nearest_index(geo.kd(heads), pts)
        tip = heads[mine] + flow * 0.052 + hn[mine] * 0.012
        d = tip - pts
        reach = np.linalg.norm(d, axis=1)
        d = norm(norm(d) * 0.75 + flow * 0.55 + nor * 0.14 + rng.normal(0, 0.07, (m, 3)))
        short = np.where(region == 1, 0.62, 1.0)
        L = np.clip(reach, 0.034, 0.078) * rng.uniform(0.85, 1.15, m) * short
        tone = rng.uniform(0.62, 1.04, len(heads))[mine] * rng.uniform(0.92, 1.06, m)
        col = V(0.84, 0.82, 0.77) * tone[:, None]
        col = self._wet_colour(pts, col)
        fs = FeatherSet()
        fs.add(pts + nor * 0.002, d, nor, L, L * rng.uniform(0.17, 0.26, m), col, curl=rng.normal(-0.04, 0.04, m),
               bend=rng.normal(0, 0.05, m), tip=0.9)
        B = Builder()
        owner = realise(fs, 'pointed', 6, rng, B, nseg=2)
        self._clump_roots = (pts + nor * 0.002)[owner].astype(np.float32)     # where each vertex goes as its clump draws in
        ob = B.object(self.name + '_clumps', mats.plume(), self.root, smooth=True)
        near_i = near[owner]
        self.bind_part(ob, weights=(self.skin_w[0][near_i], self.skin_w[1][near_i]))
        self.splay_tufts = ob
        self._clump_rest = self.part(ob).rest.copy()

    def _sprawl_update(self):
        if self.splay_tufts is None:
            return
        k = min(max(float(self.p['splay']), 0.0), 1.0)
        for side, ob in self.splay_obs:
            _hide(ob, k < 0.04)
        # what is left in the meshes must not depend on which frame was posed before this one
        state = (k, *self._hand_roots(1)[0], *self._hand_roots(-1)[0]) if k >= 0.04 else ()
        if state != self._splay_built:
            self._splay_built = state
            for (side, ob), away in zip(self.splay_obs, self._splay_away):
                geo.set_verts(ob, self._splay_wing(side, k).arrays()[0] if state else away)
        k = max(k, min(max(float(self.p['wet']), 0.0), 1.0))
        _hide(self.splay_tufts, k < 0.04)
        if k != self._splay_wet:
            self._splay_wet = k
            for ob, dry, soaked in self.splay_dry:
                dry, soaked = dry.astype(np.float32), soaked.astype(np.float32)
                set_colour(ob, dry + (soaked - dry) * np.float32(k))
            part = self.part(self.splay_tufts)
            part.rest = self._clump_roots + (self._clump_rest - self._clump_roots) * float(smoothstep(0.0, 0.9, k))
            part._groups = None
            part.skin(self._last_M if self._last_M is not None else self.bone_matrices())

    # ------------------------------------------------------------ down
    def _down(self):
        rng = np.random.default_rng(self.seed + 11)
        v, n, tris = self.skin_v, self.skin_n, self.skin_tris
        a, b, c = v[tris[:, 0]], v[tris[:, 1]], v[tris[:, 2]]
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        cen = (a + b + c) / 3
        region, t, idx, bl, hl = self.classify(cen)
        weight = np.where(region == 0, 2.4, np.where((region == 1) & (t > 0.40), 1.0,
                          np.where(region == 1, 0.45, 0.09)))
        if self.jacket is not None:
            weight = np.where(self.jacket.covered(cen, margin=-0.004), 0, weight)
        prob = area * weight
        count = int((30000 if self.lod else 95000) * self.detail)
        pick = rng.choice(len(tris), count, p=prob / prob.sum())
        r1, r2 = np.sqrt(rng.random(count)), rng.random(count)
        w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], axis=1)
        p = a[pick] * w[:, :1] + b[pick] * w[:, 1:2] + c[pick] * w[:, 2:]
        nor = norm(n[tris[pick, 0]] * w[:, :1] + n[tris[pick, 1]] * w[:, 1:2] + n[tris[pick, 2]] * w[:, 2:])
        region, t, idx, bl, hl = self.classify(p)
        keep = self.grows(hl) & (rng.random(count) < np.where(region == 2, 0.45, 0.30))
        keep &= self.bald_mask(p) < 0.5
        p, nor, region, t, idx, hl = (q[keep] for q in (p, nor, region, t, idx, hl))
        near = tris[pick[keep], np.argmax(w[keep], axis=1)]
        m = len(p)
        flow = np.where((region == 0)[:, None], -(self.rh @ V(1, 0, 0))[None, :], -self.curve_T[idx])
        flow = np.where((region == 2)[:, None], -(self.rb @ V(1, 0, 0.3))[None, :], flow)
        f = flow - nor * np.sum(flow * nor, axis=1)[:, None]
        f = norm(f + 1e-6)
        body = region == 2
        length = np.where(region == 0, 0.0045, np.where(region == 1, 0.0085 - 0.0030 * smoothstep(0.4, 1.0, t), 0.014))
        length = length * rng.uniform(0.6, 1.5, m)
        lift = np.abs(rng.normal(np.where(body, 0.10, 0.09), np.where(body, 0.06, 0.05)))
        X = norm(f * np.cos(lift)[:, None] + nor * np.sin(lift)[:, None]
                 + rng.normal(0, 0.18, (m, 3)) * np.where(body, 0.40, 0.35)[:, None])
        crest = np.zeros(m, bool)
        clump = np.stack([geo.noise(p, 70.0, 51) - 0.5, geo.noise(p, 70.0, 52) - 0.5,
                          geo.noise(p, 70.0, 53) - 0.5], axis=1) * np.where(body, 0.35, 0.15)[:, None]

        root = p - nor * 0.0004
        curl = np.where(body, 0.07, 0.05)[:, None]
        p1 = root + X * (length * 0.34)[:, None] + nor * (length * 0.04)[:, None]
        d2 = norm(X + clump * curl * 1.2 + rng.normal(0, 0.14, (m, 3)))
        p2 = p1 + d2 * (length * 0.34)[:, None]
        d3 = norm(d2 + V(0, 0, -0.12) * body[:, None] - nor * 0.08 + clump * curl * 2.0
                  + rng.normal(0, 0.18, (m, 3)) * np.where(body, 0.4, 0.3)[:, None])
        p3 = p2 + d3 * (length * 0.32)[:, None]
        pts = np.stack([root, p1, p2, p3], axis=1)
        clear = ~self.pierces(pts)
        pts, p, region, hl, near, crest = (q[clear] for q in (pts, p, region, hl, near, crest))
        m = len(p)

        col = np.tile(V(0.82, 0.79, 0.72), (m, 1))
        col[region == 2] = (0.86, 0.845, 0.805)
        col *= (1 + rng.normal(0, 0.04, m))[:, None]
        dirty = smoothstep(0.55, 0.82, geo.fbm(p, 21.0, 4, 54))[:, None]
        dirt = np.where(region == 2, 0.25, 0.45)[:, None]
        col = col * (1 - dirty * dirt) + V(0.48, 0.38, 0.24) * dirty * dirt
        col *= np.array(self.shape['tint'])
        thick = rng.uniform(0.8, 1.35, m) * np.where(crest, 1.15, 1.0)
        rr = np.array([0.00021, 0.00017, 0.00011, 0.000025])[None, :] * thick[:, None]

        # A downy bird keeps only the body's underlay from here (chosen last, so those strands come out as
        # they always did): its head and neck are _head_down's.
        stay = region == 2 if self.downy else np.ones(m, bool)
        if stay.any():
            self._bind_to_skin(self._strands(self.name + '_down', pts[stay], rr[stay], col[stay]), near[stay])

    def _strands(self, name, pts, radius, color):
        """Hair curves from strands (m, 4, 3), radius per point (m, 4) and one colour per strand."""
        m = len(pts)
        cu = bpy.data.hair_curves.new(name)
        cu.add_curves([4] * m)
        cu.attributes['position'].data.foreach_set('vector', pts.astype(np.float32).ravel())
        rad = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')
        rad.data.foreach_set('value', radius.astype(np.float32).ravel())
        ca = cu.attributes.new('col', 'FLOAT_COLOR', 'CURVE')       # one to a strand
        rgba = np.ones((m, 4), np.float32)
        rgba[:, :3] = color
        ca.data.foreach_set('color', rgba.ravel())
        cu.materials.append(mats.slick_down() if self.slick else mats.down())
        ob = bpy.data.objects.new(name, cu)
        geo.link(ob, parent=self.root)
        return ob

    def _bind_to_skin(self, ob, near):
        """Each strand moves as the skin vertex it grows from does."""
        self.bind_part(ob, weights=(np.repeat(self.skin_w[0][near], 4, axis=0),
                                    np.repeat(self.skin_w[1][near], 4, axis=0)))

    def _eye_distance(self, hl):
        """Distance of head-space points from the nearer eye's centre."""
        return np.minimum(*(np.linalg.norm(hl - EYE_L * V(1, s, 1), axis=1) for s in (1, -1)))

    def _head_down(self):
        """Long soft white down on head and neck, with a wispy crest: the look of the approved stills
        (local/lookdev/look-2a.png). Where a strand would run into the bill, a strap, the cloth, an eye or
        the bare face it is pressed shorter, and left out if that is not enough."""
        rng = np.random.default_rng(self.seed + 11)
        v, n, tris = self.skin_v, self.skin_n, self.skin_tris
        a, b, c = v[tris[:, 0]], v[tris[:, 1]], v[tris[:, 2]]
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        cen = (a + b + c) / 3
        region, t, idx, bl, hl = self.classify(cen)
        # as many strands to the square metre as in the stills, which shared one count over head, neck and body
        weight = np.where(region == 0, 2.4, np.where((region == 1) & (t > 0.40), 1.0,
                          np.where(region == 1, 0.70, 0.16)))
        if self.jacket is not None:
            weight = np.where(self.jacket.covered(cen, margin=-0.004), 0, weight)
        prob = area * weight
        total = prob.sum()
        prob = np.where(region == 2, area * (weight > 0) * 0.75 * self._collar(cen), prob)
        if self.closeup:                                    # finer strands round the eyes, so more of them
            prob = prob * (1 + 0.8 * smoothstep(0.050, 0.030, self._eye_distance(hl)))
        count = int(250000 * self.detail * (0.40 if self.lod else 1.0) * prob.sum() / total)
        pick = rng.choice(len(tris), count, p=prob / prob.sum())
        r1, r2 = np.sqrt(rng.random(count)), rng.random(count)
        w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], axis=1)
        p = a[pick] * w[:, :1] + b[pick] * w[:, 1:2] + c[pick] * w[:, 2:]
        nor = norm(n[tris[pick, 0]] * w[:, :1] + n[tris[pick, 1]] * w[:, 1:2] + n[tris[pick, 2]] * w[:, 2:])
        region, t, idx, bl, hl = self.classify(p)
        x, z = hl[:, 0], hl[:, 2]
        eye_reach = EYE_R * (1.50 if self.closeup else max(1.9, 1.45 * self.shape['eye']))     # clear of the lids, the drawn eyes' too
        keep = self.grows(hl) & (self.bald_mask(p) < 0.5) & (self._eye_distance(hl) > eye_reach)
        keep &= ~((region == 0) & (x > 0.064) & (z < 0.022))
        # Keep the pouch free of feathers. Its footprint also projects onto the lower
        # bend of the S-shaped neck, where the skin is well below the pouch.
        under_bill = (x > -0.030) & (x < 0.10) & (z < -0.014) & (np.abs(hl[:, 1]) < 0.036)
        keep &= ~((region == 0) & (x > 0.004) & (z < -0.008))      # lower face and gape: bare on a pelican
        if self.closeup:            # the macro shots draw their own skin and short feathers out to about here
            ragged = self._eye_distance(hl) + (geo.noise(p, 260.0, 59) - 0.5) * 0.007
            keep &= rng.random(count) < smoothstep(0.0165, 0.0290, ragged) ** 1.5
        # The existing down and moving crest keep their exact seeds and placement.
        # Only the newly uncovered patch uses the second stream. It is checked for
        # garment and pouch intersections by _press just like the rest of the neck.
        fill = keep & under_bill & (region == 1) & (t > 0.06) & (z < -0.036)
        for mask, stream, suffix in ((keep & ~under_bill, rng, '_down_head'),
                                     (fill, np.random.default_rng(self.seed + 117), '_down_neck')):
            if mask.any():
                near = tris[pick[mask], np.argmax(w[mask], axis=1)]
                self._grow_down(p[mask], nor[mask], region[mask], t[mask], idx[mask], hl[mask],
                                near, eye_reach, stream, suffix)

    def _grow_down(self, p, nor, region, t, idx, hl, near, eye_reach, rng, suffix):
        m = len(p)

        head = region == 0
        flow = np.where(head[:, None], -(self.rh @ V(1, 0, 0))[None, :], -self.curve_T[idx])
        f = norm(flow - nor * np.sum(flow * nor, axis=1)[:, None] + 1e-6)
        face = smoothstep(0.0, 0.05, hl[:, 0]) * head
        length = np.where(head, 0.0080 - 0.0045 * face + 0.0050 * smoothstep(-0.01, -0.045, hl[:, 0]),
                          0.0185 - 0.0095 * smoothstep(0.25, 1.0, t))
        length = length * rng.uniform(0.6, 1.5, m) * (1 - 0.5 * self.bare_mask(hl))
        if self.closeup:
            length = length * (0.45 + 0.55 * smoothstep(0.018, 0.036, self._eye_distance(hl)))
        if self.jacket is not None:
            length *= np.where(head, 1., 0.68 + 0.32 * smoothstep(0.08, 0.39, t))
        lift = np.abs(rng.normal(0.15, 0.09, m)) + 0.22 * smoothstep(0.62, 0.82, geo.noise(p, 34.0, 57))
        X = norm(f * np.cos(lift)[:, None] + nor * np.sin(lift)[:, None] + rng.normal(0, 0.12, (m, 3)))
        # the crest: a ragged wisp standing off the back of the head (the rider has a tall one of its own)
        crest = head & (hl[:, 0] < -0.018) & (hl[:, 2] > 0.004) & (rng.random(m) < 0.075 * self.scruff)
        crest &= self.shape['crest'] <= 1.5
        length = np.where(crest, rng.uniform(0.026, 0.066, m) * rng.uniform(0.6, 1.0, m) * self.shape['crest'], length)
        clump = np.stack([geo.noise(p, 70.0, 51) - 0.5, geo.noise(p, 70.0, 52) - 0.5,
                          geo.noise(p, 70.0, 53) - 0.5], axis=1)
        back, up = self.rh @ V(1, 0, 0), self.rh @ V(0, 0, 1)
        X = np.where(crest[:, None], norm(f * 1.0 - (self.rh @ V(0.5, 0, 0.0)) + V(0, 0, -0.35) + clump * 1.1 + nor * 0.30), X)
        curl = np.where(crest, 0.5, 0.16)[:, None]
        bend2, bend3 = rng.normal(0, 0.14, (m, 3)), rng.normal(0, 0.18, (m, 3))
        root = p - nor * 0.0004

        def strands(sel, X, length):
            p1 = root[sel] + X * (length * 0.34)[:, None] + nor[sel] * (length * 0.04)[:, None]
            d2 = norm(X + clump[sel] * curl[sel] * 1.2 + bend2[sel])
            p2 = p1 + d2 * (length * 0.34)[:, None]
            d3 = norm(d2 + V(0, 0, -0.30) - nor[sel] * 0.08 + clump[sel] * curl[sel] * 2.0 + bend3[sel])
            p3 = p2 + d3 * (length * 0.32)[:, None]
            return np.stack([root[sel], p1, p2, p3], axis=1)

        pts = strands(slice(None), X, length)
        # rain draws the strands together into locks: each leans to the nearest lock's own strand
        lock = np.random.default_rng(self.seed + 41)
        for group, share in ((~crest, 20), (crest, 13)):
            i = np.flatnonzero(group)
            if len(i) < 40:
                continue
            lead = lock.choice(i, max(len(i) // share, 2), replace=False)
            to = lead[geo.nearest_index(geo.kd(p[lead]), p[i])]
            wet = (0.40 + 0.50 * geo.noise(p[i], 26.0, 58))[:, None] * (1.15 if share == 13 else 1.0)
            for q, k in ((1, 0.22), (2, 0.62), (3, 0.92)):
                aim = root[i] + (pts[to, q] - root[to]) * (length[i] / length[to])[:, None] * 0.35 + (pts[to, q] - root[i]) * 0.65
                pts[i, q] += (aim - pts[i, q]) * np.clip(wet * k, 0, 0.95)
        scale = self._press(pts, eye_reach)
        pts = root[:, None, :] + (pts - root[:, None, :]) * scale[:, None, None]

        col = np.tile(V(0.82, 0.79, 0.72), (m, 1)) * (1 + rng.normal(0, 0.07, m))[:, None]
        dirty = smoothstep(0.50, 0.78, geo.fbm(p, 21.0, 4, 54))[:, None]
        col = col * (1 - dirty * 0.6) + V(0.44, 0.34, 0.21) * dirty * 0.6
        pink = (smoothstep(0.02, 0.06, hl[:, 0]) * head)[:, None]
        col = col * (1 - pink * 0.5) + V(0.62, 0.36, 0.25) * pink * 0.5
        col *= np.array(self.shape['tint'])
        if self.shape['crest_col'] != SHAPE['crest_col']:           # a grizzled bird's crest
            col[crest] = np.array(self.shape['crest_col']) * (1 + rng.normal(0, 0.06, int(crest.sum())))[:, None]
        thick = rng.uniform(0.8, 1.35, m) * np.where(crest, 1.15, 1.0) * (1.5 if self.lod else 1.0)
        if self.closeup:
            thick = thick * (0.55 + 0.45 * smoothstep(0.025, 0.050, self._eye_distance(hl)))
        rr = np.array([0.000135, 0.000120, 0.000085, 0.000025])[None, :] * thick[:, None]

        sel = (scale > 0) & ~crest
        if sel.any():
            self._bind_to_skin(self._strands(self.name + suffix, pts[sel], rr[sel], col[sel]), near[sel])
        sel = np.where((scale > 0) & crest)[0]
        if not len(sel):
            return
        ob = self._strands(self.name + '_down_crest', pts[sel], rr[sel], col[sel])
        self.bind_part(ob, 'head')

        def raised(k):
            high = norm(-back * self.shape['crest_back'] + up + clump[sel] * 0.9 + nor[sel] * 0.2)
            q = strands(sel, norm(X[sel] * (1 - k) + high * k), length[sel] * (1 + 0.15 * k))
            return (root[sel, None, :] + (q - root[sel, None, :]) * scale[sel, None, None]).reshape(-1, 3)

        self.morphs.append(('shape', ob, lambda fear, blink, crest: raised(crest)))

    def _press(self, pts, eye_reach):
        """How long each strand (m, 4, 3) may be, from 1 whole down to 0 none, before it runs into the bill
        or pouch, something buckled on, an eye or the bare face."""
        worn, polys, base = [], [], 0
        for ob in self.worn:                            # built in bind space, as the strands are
            co, _, tri = geo.mesh_arrays(ob.data)
            worn.append(co)
            polys.append(tri + base)
            base += len(co)
        tree = None
        if polys:
            worn, polys = np.vstack(worn), np.vstack(polys)
            long = float(np.linalg.norm(pts[:, 1:] - pts[:, :1], axis=2).max())
            edge = np.linalg.norm(worn[polys[:, 0]] - worn[polys[:, 1]], axis=1)
            tight = edge < np.quantile(edge, 0.995) * 1.5
            close = geo.near_any(pts[:, 0], np.vstack([worn, worn[polys[~tight]].mean(axis=1)]), long + float(edge[tight].max()))
            if close.any():
                tree = geo.bvh(worn, polys)

        def fouls(lines, who):
            hl = self.to_head(lines[:, 1:].reshape(-1, 3))
            over = np.zeros(len(hl), bool)
            i = np.where(np.linalg.norm(hl - V(0.030, 0, 0), axis=1) < 0.10)[0]         # nothing further out is face
            over[i] = (self._eye_distance(hl[i]) < eye_reach) | (self.bare_mask(hl[i]) > 0.5)
            bad = over.reshape(len(lines), -1).any(axis=1)
            i = np.where(~bad)[0]
            bad[i] = self.pierces(lines[i])
            if tree is not None:
                i = np.where(close[who] & ~bad)[0]
                for k in range(lines.shape[1] - 1):
                    got = geo.crossing(tree, lines[i, k], lines[i, k + 1])
                    bad[i[got]] = True
                    i = i[~got]
            return bad

        scale, todo = np.zeros(len(pts)), np.arange(len(pts))
        for s in (1.0, 0.55, 0.30):
            if not len(todo):
                break
            bad = fouls(pts[todo, :1] + (pts[todo] - pts[todo, :1]) * s, todo)
            scale[todo[~bad]] = s
            todo = todo[bad]
        return scale

    # ------------------------------------------------------------ legs

    def _leg(self, i):
        rng = np.random.default_rng(self.seed + 13 + i)
        side = 'L' if i == 0 else 'R'
        s = 1 if i == 0 else -1
        hip, knee, ankle, foot, rf = leg_points(self.p, i)

        def skin_col(v, seed=61):
            c = V(0.385, 0.185, 0.115) * (0.72 + 0.56 * geo.fbm(v, 60.0, 3, seed))[:, None]
            dusk = smoothstep(0.52, 0.8, geo.noise(v, 28.0, seed + 1))[:, None]
            grime = smoothstep(0.05, 0.0, v[:, 2])[:, None]
            c = c * (1 - dusk * 0.6) + V(0.20, 0.090, 0.080) * dusk * 0.6
            c = c * (1 - 0.35 * smoothstep(0.5, 0.75, geo.fbm(v, 44.0, 3, seed + 2))[:, None])
            return c * (1 - grime * 0.65) + V(0.070, 0.052, 0.036) * grime * 0.65

        # The feathered drumstick: from high under the belly to just above the joint, whatever the leg is
        # doing. A raised foot swings the knee up into the body, so the feathers then run straight down
        # from the belly instead. The top goes with the body and the end with the shank.
        top = self.from_body(V(-0.075, 0.072 * s, -0.095)[None])[0]
        end = knee + (ankle - knee) * 0.80
        mid = knee if knee[2] < top[2] - 0.02 else (top + end) / 2 + V(0.012, 0, -0.026)
        n = 28
        path = catmull([top, mid, end], n)
        radius = np.interp(np.linspace(0, 1, n), [0, 0.40, 0.75, 1], [0.052, 0.043, 0.031, 0.0245])

        def follow(ob, k):
            w = smoothstep(0.12, 0.80, k)
            idx = np.stack([np.full(len(k), BI['body']), np.full(len(k), BI['shank' + side])], axis=1)
            self.bind_part(ob, weights=(idx, np.stack([1 - w, w], axis=1)))

        v, q, t = geo.tube(path, radius, 20)
        B = Builder().add(v, q, t, color=V(0.78, 0.755, 0.70) * np.array(self.shape['tint']))
        along = geo.arclen(path) / geo.arclen(path)[-1]
        follow(B.object(self.name + '_tibia', mats.plume(), self.root),
               along[np.argmin(((v[:, None, :] - path[None, :, :]) ** 2).sum(axis=2), axis=1)])
        T = norm(np.gradient(path, axis=0))
        count = int((300 if self.lod else 900) * self.detail)
        k = np.sort(rng.random(count))
        at = np.stack([np.interp(k, along, path[:, c]) for c in range(3)], axis=1)
        Tk = norm(np.stack([np.interp(k, along, T[:, c]) for c in range(3)], axis=1))
        u = norm(np.cross(Tk, V(0, 1, 0.01)))
        w = np.cross(Tk, u)
        ang = rng.uniform(0, geo.TAU, count)
        out = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * w
        root = at + out * (np.interp(k, along, radius) * 0.92)[:, None]
        X = norm(Tk + out * 0.10 + V(0, 0, -0.25) + rng.normal(0, 0.09, (count, 3)))
        L = (0.054 - 0.030 * k) * rng.uniform(0.70, 1.25, count)
        if self.jacket is not None:      # only what is rooted inside the cloth would show through it
            clear = ~self.jacket.covered(root, margin=-0.004, reach=-0.002)
            root, X, out, L, k = root[clear], X[clear], out[clear], L[clear], k[clear]
        fs = FeatherSet()
        soiled = smoothstep(0.35, 1.0, k)[:, None] * 0.55 + 0.25 * smoothstep(0.45, 0.7, geo.fbm(root, 30.0, 3, 73))[:, None]
        tone = V(0.82, 0.795, 0.74) * (1 + rng.normal(0, 0.035, len(L)))[:, None]
        fs.add(root, X, out, L, L * rng.uniform(0.24, 0.36, len(L)),
               (tone * (1 - soiled) + V(0.33, 0.265, 0.18) * soiled) * np.array(self.shape['tint']),
               curl=rng.normal(-0.02, 0.015, len(L)), tip=0.92)
        B = Builder()
        owner = realise(fs, 'pointed', 5 if self.lod else 8, rng, B)
        follow(B.object(self.name + '_legfeathers', mats.slick() if self.slick else mats.plume(), self.root), k[owner])
        if not self.lod and len(k):
            pts4, rr, c4, own = loose_barbs(fs, 'pointed', self.seed + 91 + i, 70)
            follow(self._strands(self.name + '_fringe_leg', pts4, rr, c4), np.repeat(k[own], 4))
        # bare shank and tarsus
        mid = knee + (ankle - knee) * 0.66
        path = catmull([mid, ankle], 24)
        v, q, t = geo.tube(path, np.interp(np.linspace(0, 1, 24), [0, 0.35, 0.8, 1], [0.0080, 0.0200, 0.0215, 0.0240]), 28)
        B = Builder().add(v, q, t, color=skin_col(v))
        self.bind_part(B.object(self.name + '_shank', mats.skin('leg'), self.root), 'shank' + side)
        path = catmull([ankle, ankle + (foot - ankle) * 0.45 + rf @ V(-0.004, 0, 0), foot + rf @ V(-0.002, 0, 0.004)], 40)
        rad = np.interp(np.linspace(0, 1, 40), [0, 0.1, 0.35, 0.8, 1], [0.0258, 0.0228, 0.0182, 0.0188, 0.0225])
        v, q, t = geo.tube(path, rad, 28)
        v2, q2 = geo.ellipsoid(ankle, (0.027, 0.025, 0.028))
        v3, q3 = geo.ellipsoid(foot + rf @ V(0.004, 0, 0.002), (0.030, 0.027, 0.019), rot=rf)
        B = Builder().add(v, q, t, color=skin_col(v)).add(v2, q2, color=skin_col(v2, 63))
        self.bind_part(B.object(self.name + '_tarsus', mats.skin('leg'), self.root), 'tarsus' + side)

        # four toes, all webbed
        toes = Builder().add(v3, q3, color=skin_col(v3, 64))
        claws = Builder()
        paths = []
        for k, (ang, ln) in enumerate(((0.62, 0.120), (0.05, 0.143), (-0.50, 0.114), (-1.38, 0.074))):
            ang *= s
            d = V(math.cos(ang), math.sin(ang), 0)
            ss = np.linspace(0, 1, 34)
            z = 0.020 * (1 - ss) ** 2 - 0.0135 * ss + 0.0045 * np.sin(np.pi * ss) + 0.0016 * np.sin(3 * np.pi * ss)
            local = d[None, :] * (ss * ln)[:, None] + np.stack([0 * ss, 0 * ss, z], axis=1)
            world = foot + local @ rf.T
            paths.append((world, d))
            rad = np.interp(ss, [0, 0.2, 0.75, 1], [0.0150, 0.0112, 0.0078, 0.0058])
            rad = rad * (1 + 0.13 * np.maximum(0, np.sin(ss * 3 * np.pi)) ** 2)
            v, q, t = geo.tube(world, rad, 18)
            toes.add(v, q, t, color=skin_col(v, 65 + k))
            tip = local[-1]
            cl = catmull([tip - d * 0.004, tip + d * 0.011 + V(0, 0, 0.0015), tip + d * 0.023 + V(0, 0, -0.0075)], 14)
            v, q, t = geo.tube(foot + cl @ rf.T, np.linspace(0.0058, 0.0004, 14), 10)
            claws.add(v, q, t, color=(0.055, 0.035, 0.022))
        for k in range(3):
            (pa, _), (pb, _) = paths[k], paths[k + 1]
            ns, nw = 30, 18
            w = np.linspace(0, 1, nw)
            s_end = 0.95 - 0.24 * np.sin(np.pi * w)
            S = np.linspace(0, 1, ns)[:, None] * s_end[None, :]
            base = np.linspace(0, 1, len(pa))
            A = np.stack([np.interp(S, base, pa[:, c]) for c in range(3)], axis=-1)
            Bp = np.stack([np.interp(S, base, pb[:, c]) for c in range(3)], axis=-1)
            P = A * (1 - w)[None, :, None] + Bp * w[None, :, None]
            P = P - (rf @ V(0, 0, 1)) * (0.0050 * np.sin(np.pi * w)[None, :, None] * np.clip(S, 0, 1)[..., None])
            fold = (geo.noise(P, 130.0, 71) - 0.5) * 0.0024 * np.sin(np.pi * w)[None, :]
            P = P + (rf @ V(0, 0, 1)) * fold[..., None]
            for dz, flip in ((0.0009, False), (-0.0009, True)):
                v = (P + (rf @ V(0, 0, 1)) * dz).reshape(-1, 3)
                toes.add(v, geo.grid_faces(ns, nw, flip=flip), color=skin_col(v, 68) * V(1.1, 0.95, 0.9))
        self.bind_part(toes.object(self.name + '_foot', mats.skin('web'), self.root), 'foot' + side)
        self.bind_part(claws.object(self.name + '_claws', mats.skin('nail'), self.root), 'foot' + side)
