"""motion.py - drawn-animation keys on the shared skeleton, solved outside Blender (numpy only).

An Actor has channels; key(t, channel=value, e='ease') sets any of them. Everything between keys is a curve.
  hip   (x,y,z) metres, world: the pelvis
  face  degrees: where the body faces. 0 = +X, 90 = +Y (to the sun), 180 = -X, -90 = to the main camera
  hr    hips   (twist, pitch, roll) degrees in the facing frame. twist + = to own left, pitch + = leaning forward, roll + = to own left
  ch    chest  same, absolute (not added to the hips)
  hd    head   same, absolute;  look=(x,y,z) world point with weight lookw 0..1 takes over
  al ar hands  ('c',(fwd,out,up)) in arm lengths from the own shoulder in the chest frame | ('w',(x,y,z)) world metres, wrist joint
               | ('f',(fwd,out,up)) arm lengths from the shoulder, facing frame (does not lean)
  el er elbow direction (fwd,out,up) chest frame
  pl pr palm direction ('c'|'w',(..)),  dl dr finger direction ('c'|'w',(..)) or None = along the forearm
  gl gr finger pose: name
  fl fr feet   ('g',(x,y,yaw,heel)) on the water: point under the ankle, yaw in degrees (world, like face), heel lift in degrees
               | ('a',(fwd,out,up,toe)) in the air: leg lengths from the hip joint in the facing frame, toe = pointed degrees
               | ('b',(fwd,out,up,toe)) the same in the hip (leaning) frame
  kl kr knee direction (fwd,out,up) facing frame ('b' feet: hip frame)
  sh    shrug (left, right) degrees
Eases, always for the way INTO the key: lin io in out hit snap over hold
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SK = json.load(open(os.path.join(HERE, 'skel.json')))
FPS = 24
D2R = np.pi / 180
EZ = np.array([0, 0, 1.0])


def nz(v, alt=None):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else (np.array(alt, float) if alt is not None else np.array([0, 0, 1.0]))


def rx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def axis_angle(ax, a):
    x, y, z = nz(ax)
    c, s = np.cos(a), np.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def q_from(m):
    t = np.trace(m)
    if t > 0:
        s = np.sqrt(t + 1) * 2
        q = [s / 4, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s]
    else:
        i = int(np.argmax(np.diag(m)))
        j, k = (i + 1) % 3, (i + 2) % 3
        s = np.sqrt(max(1e-12, 1 + m[i, i] - m[j, j] - m[k, k])) * 2
        q = [0] * 4
        q[0] = (m[k, j] - m[j, k]) / s
        q[1 + i] = s / 4
        q[1 + j] = (m[j, i] + m[i, j]) / s
        q[1 + k] = (m[k, i] + m[i, k]) / s
    q = np.array(q)
    return q / np.linalg.norm(q)


def m_from(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, t):
    qa, qb = q_from(a), q_from(b)
    d = qa @ qb
    if d < 0:
        qb, d = -qb, -d
    if d > .9995:
        q = qa + t * (qb - qa)
    else:
        th = np.arccos(d)
        q = (np.sin((1 - t) * th) * qa + np.sin(t * th) * qb) / np.sin(th)
    return m_from(q / np.linalg.norm(q))


def frame2(d, a):
    """orthonormal frame: first axis d, second axis a made square to it"""
    d = nz(d)
    a = np.asarray(a, float)
    a = a - d * (a @ d)
    if np.linalg.norm(a) < 1e-5:
        a = np.cross(d, [0.31, 0.9, .22])
    a = nz(a)
    return np.stack([d, a, np.cross(d, a)], 1)


# ---------- easing ----------
def warp(e, u):
    if e == 'lin':
        return u
    if e == 'io':
        return u * u * (3 - 2 * u)
    if e == 'in':
        return u ** 2.4
    if e == 'out':
        return 1 - (1 - u) ** 2.6
    if e == 'hit':        # gathers, then arrives at full speed
        return .12 * u + .88 * u ** 3.4
    if e == 'snap':       # there almost at once, then settles
        return 1 - np.exp(-7.5 * u) * (1 - u)
    if e == 'over':       # goes past the pose and comes back
        return 1 - np.exp(-5.2 * u) * np.cos(7.2 * u) * (1 - u) ** .6
    if e == 'hold':
        return 0.0 if u < 1 else 1.0
    raise KeyError(e)


# ---------- what a real arm can do ----------
# degrees: hand towards its back / its palm; towards the little finger / the thumb; forearm turned from "thumb up" to palm down / palm up
WRIST = dict(flex=(-66., 56.), side=(-26., 16.), roll=(-80., 80.))
EASY = dict(flex=(-40., 35.), side=(-16., 9.), roll=(-60., 60.))         # so far it looks at ease
FIST = dict(flex=(-14., 12.), side=(-10., 7.), roll=(-80., 80.))          # a closed fist sits straight on its forearm


def soft(x, lo, hi, k=.70):
    """x itself in the middle, then slower and slower, never beyond lo and hi"""
    L = np.where(x > 0, hi, -lo)
    a = np.abs(x) / L
    return np.sign(x) * L * np.where(a > k, k + (1 - k) * np.tanh((a - k) / (1 - k)), a)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def dot(a, b):
    return (a * b).sum(-1)


def arm_frame(sh, el, wr, sg):
    """forearm direction; where the thumb points when the forearm is not turned; away from the middle of the body"""
    f, ax = unit(wr - el), unit(wr - sh)
    b = el - (sh + wr) / 2
    b = b - ax * dot(b, ax)[..., None]
    U = unit(-b + f * dot(b, f)[..., None])
    return f, U, np.cross(U, f) * sg


def away(P, A, B):
    """distance of points P [n,j,3] from the lines A to B [n,3]"""
    v = B - A
    u = np.clip(dot(P - A[:, None], v[:, None]) / np.maximum(dot(v, v), 1e-9)[:, None], 0, 1)
    return np.linalg.norm(P - A[:, None] - v[:, None] * u[..., None], axis=-1)


def turn(v, k, a):
    c, s_ = np.cos(a)[..., None], np.sin(a)[..., None]
    return v * c + np.cross(k, v) * s_ + k * dot(k, v)[..., None] * (1 - c)


def wrist_read(f, U, out, d, r):
    """hand (its direction d, its thumb side r) against the forearm -> flex, side, roll in degrees"""
    x = np.cross(d, f)
    n = np.linalg.norm(x, axis=-1)
    sig = np.arctan2(n, dot(d, f))
    k = np.where(n[..., None] > 1e-6, x / np.maximum(n, 1e-9)[..., None], r)
    r1 = np.where(n[..., None] > 1e-6, turn(r, k, sig), r)                # the hand laid back into the line of the forearm
    e = unit(d - f * dot(d, f)[..., None])
    phi = np.arctan2(dot(r1, out), dot(r1, U))
    p1 = np.sin(phi)[..., None] * U - np.cos(phi)[..., None] * out
    return np.degrees(sig * dot(e, p1)), np.degrees(sig * dot(e, r1)), np.degrees(phi)


def wrist_make(f, U, out, flex, side, roll):
    """the other way round -> hand direction, palm direction"""
    flex, side, phi = (np.radians(np.asarray(v, float)) for v in (flex, side, roll))
    r1 = np.cos(phi)[..., None] * U + np.sin(phi)[..., None] * out
    p1 = np.sin(phi)[..., None] * U - np.cos(phi)[..., None] * out
    sig = np.hypot(flex, side)
    e = flex[..., None] * p1 + side[..., None] * r1
    k = np.where(sig[..., None] > 1e-6, unit(np.cross(f, e)), r1)
    return turn(f, k, sig), turn(p1, k, sig)


def glide(x, w, most, lam=2.0, mu=1.0, cuts=()):
    """x [n] as it should be, w [n] how much each picture insists -> the calm way through it: never faster than `most` per picture,
    and where a picture hardly insists (a pose no arm can reach) the way runs straight from the good one before to the good one after"""
    y = np.array(x, float)
    n = len(y)
    for a, b in zip([0] + list(cuts), list(cuts) + [n]):
        m = b - a
        if m < 3:
            continue
        L = np.full(m - 1, float(lam))
        D1 = np.diff(np.eye(m), axis=0)
        D2 = np.diff(D1, axis=0)
        base = np.diag(w[a:b]) + mu * D2.T @ D2
        for _ in range(24):
            z = np.linalg.solve(base + (D1.T * L) @ D1, w[a:b] * x[a:b])
            v = np.abs(np.diff(z)) / most
            if v.max() < 1.03:
                break
            L = np.where(v > 1, L * np.minimum(v, 3) ** 1.6, L)
        y[a:b] = z
    return y


class Track:
    def __init__(s):
        s.k = []

    def add(s, t, v, e, c):
        s.k = [x for x in s.k if abs(x[0] - t) > 1e-6]
        s.k.append((t, v, e, c))
        s.k.sort(key=lambda x: x[0])

    def at(s, t, conv=None):
        K = s.k
        f = (lambda v: np.asarray(v, float)) if conv is None else conv
        if t <= K[0][0]:
            return f(K[0][1])
        if t >= K[-1][0]:
            return f(K[-1][1])
        i = max(j for j in range(len(K)) if K[j][0] <= t)
        a, b = K[i], K[i + 1]
        p1, p2 = f(a[1]), f(b[1])
        h = b[0] - a[0]
        u = warp(b[2], (t - a[0]) / h)
        if np.allclose(p1, p2):
            return p1
        m1 = m2 = 0
        if i > 0 and a[3] > 0:
            z = K[i - 1]
            p0 = f(z[1])
            if a[0] - z[0] < .03:                              # two keys inside one picture: a hidden cut, the other side does not count
                m1 = (p2 - p1) * a[3]
            elif not np.allclose(p0, p1):
                m1 = (p2 - p0) / (b[0] - z[0]) * h * a[3]
        if i + 2 < len(K) and b[3] > 0:
            z = K[i + 2]
            p3 = f(z[1])
            if z[0] - b[0] < .03:
                m2 = (p2 - p1) * b[3]
            elif not np.allclose(p3, p2):
                m2 = (p3 - p1) / (z[0] - a[0]) * h * b[3]
        uu, u3 = u * u, u * u * u
        return (2 * u3 - 3 * uu + 1) * p1 + (u3 - 2 * uu + u) * m1 + (-2 * u3 + 3 * uu) * p2 + (u3 - uu) * m2

    def name(s, t):
        """for named values (finger poses): (from, to, how far)"""
        K = s.k
        if t <= K[0][0]:
            return K[0][1], K[0][1], 0
        if t >= K[-1][0]:
            return K[-1][1], K[-1][1], 0
        i = max(j for j in range(len(K)) if K[j][0] <= t)
        return K[i][1], K[i + 1][1], warp(K[i + 1][2], (t - K[i][0]) / (K[i + 1][0] - K[i][0]))


# finger curls in degrees: (base, middle, tip) for index, middle, ring, pinky; spread; thumb (base, middle, tip, across)
HANDS = dict(
    open=([(5, 13, 8), (7, 16, 10), (11, 20, 12), (16, 24, 15)], 5, (0, 7, 8, 1)),
    catch=([(12, 24, 16), (10, 24, 16), (10, 26, 16), (14, 28, 18)], 8, (-10, 8, 14, -8)),
    hold=([(40, 46, 26), (42, 48, 28), (44, 50, 28), (46, 50, 28)], 5, (-2, 20, 22, 4)),
    cup=([(60, 30, 16), (63, 32, 16), (66, 32, 16), (68, 32, 16)], 6, (-6, 14, 16, 0)),          # round a fist that lies in the palm
    spread=([(-5, 13, 9), (-1, 14, 10), (1, 16, 11), (0, 19, 13)], 11, (-10, 0, 5, -8)),
    relax=([(14, 24, 14), (20, 30, 18), (26, 34, 20), (30, 38, 22)], 3, (6, 14, 12, 8)),
    fist=([(78, 90, 8), (80, 92, 8), (82, 92, 8), (82, 90, 8)], 0, (24, 42, 46, 34)),
    claw=([(6, 52, 46), (4, 54, 48), (6, 54, 48), (10, 52, 46)], 9, (-4, 26, 34, 4)),
    blade=([(2, 4, 2), (0, 4, 2), (2, 5, 3), (5, 7, 4)], -2, (18, 20, 14, 18)),
    flat=([(-2, 3, 2), (-2, 3, 2), (-1, 3, 2), (1, 4, 3)], -17, (18, 20, 14, 18)),
    two=([(2, 5, 3), (4, 6, 4), (80, 96, 60), (84, 96, 60)], 1, (24, 40, 40, 34)),
    beckon=([(48, 56, 30), (56, 60, 34), (62, 62, 36), (66, 62, 38)], 3, (0, 10, 10, 0)),
    palm=([(-15, 3, 2), (-14, 3, 2), (-12, 4, 3), (-9, 6, 4)], 6, (-6, 0, 2, -4)),       # pressed against something: the fingers bend back a little
    grip=([(48, 58, 34), (50, 60, 36), (52, 60, 36), (54, 60, 36)], 4, (10, 24, 24, 10)),
)
FING = ['index', 'middle', 'ring', 'pinky']
# thumbs: where the three bones point (x to the fingers, y to the thumb side, z out of the palm) and how far the first one rolls; poses that are not here use the four angles above
THUMB = dict(
    fist=((.69, .42, .58), (.62, -.37, .69), (-.01, -1.0, -.02), 0),          # across the fingers, not out of the palm
    blade=((.80, .50, .33), (.95, .04, .28), (.86, -.42, .20), 0),            # tucked in beside the first finger
    flat=((.80, .50, .33), (.95, .04, .28), (.86, -.42, .20), 0),
    open=((.52, .68, .50), (.78, .54, .32), (.90, .36, .24), 0),
    relax=((.56, .56, .60), (.84, .32, .44), (.93, .06, .36), 0),
    claw=((.48, .62, .62), (.74, .36, .57), (.84, -.08, .54), 0),
    cup=((.30, .62, .72), (.45, .20, .87), (.70, -.20, .68), 0),
    grip=((.60, .42, .68), (.72, -.10, .69), (.66, -.62, .42), 0),
)
THUMB['master:fist'] = ((.88, .33, .35), (.70, -.32, .64), (-.20, -.97, .13), 0)          # (both from `python thumb.py hero solve`)
LEAN = dict(master=dict(fist=(17, 5, -5, -13), hold=(8, 2, -3, -7), cup=(5, 1, -2, -5), grip=(8, 2, -3, -7)))   # thin fingers close up in a fist (degrees, to the little finger)


def least_turn(a, b):
    """the smallest rotation that takes direction a to direction b"""
    a, b = nz(a), nz(b)
    c = np.cross(a, b)
    n = np.linalg.norm(c)
    return np.eye(3) if n < 1e-9 else axis_angle(c / n, np.arctan2(n, a @ b))


class Actor:
    def __init__(s, kind):
        s.kind = kind
        s.S = SK[kind]
        s.names = list(s.S)
        s.R = {b: np.array(s.S[b]['mat'])[:3, :3] for b in s.names}
        s.H = {b: np.array(s.S[b]['head']) for b in s.names}
        s.T = {b: np.array(s.S[b]['tail']) for b in s.names}
        s.par = {b: s.S[b]['parent'] for b in s.names}
        s.order = []

        def walk(p):
            for b in s.names:
                if s.par[b] == p:
                    s.order.append(b)
                    walk(b)
        walk(None)
        H = s.H
        s.arm = np.linalg.norm(H['lowerarm_l'] - H['upperarm_l']) + np.linalg.norm(H['hand_l'] - H['lowerarm_l'])
        s.leg = np.linalg.norm(H['calf_l'] - H['thigh_l']) + np.linalg.norm(H['foot_l'] - H['calf_l'])
        s.stand = H['pelvis'][2]
        s.tr = {}
        s.spring = {}
        s.thumbs = {}
        s.warn = []
        s.cuts = []
        s.arms = None        # where the elbows point, picture by picture (anatomy)
        s.wrists = None      # bend, side and roll of the wrists, picture by picture (anatomy)
        s.o = 0.0            # world offset in x that every following key gets
        s.turn = [0.0, 0.0]  # whole turns so far: facing, pitch
        z = s.stand
        s.key(0, hip=(0, 0, z), face=0, hr=(0, 0, 0), ch=(0, 0, 0), hd=(0, 0, 0), look=(0, 0, 0), lookw=0,
              al=('c', (.1, .25, -.9)), ar=('c', (.1, .25, -.9)), el=(-.7, .45, -.3), er=(-.7, .45, -.3),
              pl=('c', (0, -1, 0)), pr=('c', (0, -1, 0)), dl=('c', (0, 0, 0)), dr=('c', (0, 0, 0)), gl='relax', gr='relax',
              fl=('g', (0, .12, 0, 0)), fr=('g', (0, -.12, 0, 0)), kl=(1, .2, 0), kr=(1, .2, 0), sh=(0, 0))

    # ----- keys -----
    def key(s, t, e='io', c=.7, **ch):
        """c: how round the path runs through this key (0 = corner)"""
        for n, v in ch.items():
            s.tr.setdefault(n, Track()).add(t, s.place(n, v), e, c)
        return s

    def place(s, n, v):
        if n in ('hip', 'look'):
            return (v[0] + s.o,) + tuple(v[1:])
        if (n in ('al', 'ar') and v[0] == 'w') or (n in ('fl', 'fr') and v[0] == 'g'):
            return (v[0], (v[1][0] + s.o,) + tuple(v[1][1:]))
        if n == 'face':
            return v + s.turn[0]
        if n in ('hr', 'ch', 'hd'):
            return (v[0], v[1] + s.turn[1], v[2])
        return v

    def cut(s, t, **k):
        """new place at a cut: nothing in between is drawn, springs start fresh"""
        for n in k:
            K = s.tr[n].k
            late = [x for x in K if x[0] > t - 1 / 48 - 1e-6]        # a move that runs right into the cut keeps running
            s.tr[n].k = [x for x in K if x[0] <= t - 1 / 48 - 1e-6]
            if late:
                s.tr[n].add(t - 1 / 48, *late[-1][1:])
            else:
                s.tr[n].add(t - 1 / 48, K[-1][1], 'hold', 0)
        s.cuts.append(t)
        return s.key(t, e='hold', c=0, **k)

    def where(s, t, bone, local=(0, 0, 0)):
        """world place of a bone (without springs), in the current offset frame: to put a contact exactly there"""
        M, pos = s.pose(t)
        q = pos[bone] + M[bone] @ np.asarray(local, float)
        return np.array([q[0] - s.o, q[1], q[2]])

    def soft(s, **kw):
        """follow-through: channel=(speed Hz, damping). Chest, head and free hands get life from this"""
        s.spring.update(kw)

    # ----- solving -----
    def body(s, face, a):
        return rz((face + 90) * D2R) @ rx(a[1] * D2R) @ ry(a[2] * D2R) @ rz(a[0] * D2R)

    def pose(s, t, raw=None):
        """all bones at time t. When a hand that is fixed in the world is out of reach, the body leans after it"""
        off, much = np.zeros(3), 0.
        if raw:                                                # where a hand holds on to something the body does what the keys say, without lagging behind
            k = max(s.world_share('al', t), s.world_share('ar', t))
            if k > 0:
                k = k * k * (3 - 2 * k)
                raw = {c: v * (1 - k) + np.asarray(s.tr[c].at(t), float).reshape(np.shape(v)) * k for c, v in raw.items()}
        for _ in range(3):
            s.miss, s.held = np.zeros(3), 0.
            r = s._pose(t, raw, off)
            much = max(much, s.held)
            if np.linalg.norm(s.miss) < .004:
                break
            off = off + s.miss
        if much < 1 and np.linalg.norm(off) > .001:            # the hand is only on its way there or back: the body goes along just as far, never in one jump
            r = s._pose(t, raw, off * much * much * (3 - 2 * much))
        return r

    def world_share(s, n, t):
        K = s.tr[n].k
        f = lambda k: 1.0 if k[1][0] == 'w' else 0.0
        if t <= K[0][0]:
            return f(K[0])
        if t >= K[-1][0]:
            return f(K[-1])
        i = max(j for j in range(len(K)) if K[j][0] <= t)
        u = warp(K[i + 1][2], (t - K[i][0]) / (K[i + 1][0] - K[i][0]))
        return f(K[i]) * (1 - u) + f(K[i + 1]) * u

    def late(s, n, side, t, conv, longest=.45):
        """a hand turns and its fingers move while the arm travels to the next pose, not slowly for seconds before.
        -> (from, to, how far)"""
        K = s.tr[n].k
        if t <= K[0][0]:
            return conv(K[0][1]), None, 0.
        if t >= K[-1][0]:
            return conv(K[-1][1]), None, 0.
        i = max(j for j in range(len(K)) if K[j][0] <= t)
        a, b = K[i], K[i + 1]
        go = max([k[0] for k in s.tr['a' + side].k if k[0] < b[0] - .5 / FPS] or [a[0]])
        w = min(b[0] - a[0], float(np.clip(b[0] - go, .20, longest)))
        u = (t - b[0] + w) / w
        return conv(a[1]), conv(b[1]), warp(b[2], u) if u > 0 else 0.

    def closed(s, side, n):
        """how much of a fist the hand is, picture by picture: the wrist is straight before the fingers have closed, and free again as they open"""
        w = np.zeros(n + 3)
        for i in range(n + 3):
            a, b, u = s.late('g' + side, side, i / FPS, lambda v: v, .35)
            w[i] = (a == 'fist') * (1 - u) + ((b or a) == 'fist') * u
        p = np.pad(np.max([w[j:j + n] for j in range(4)], axis=0), 1, 'edge')
        return (p[:-2] + 2 * p[1:-1] + p[2:]) / 4

    def led(s, side, n):
        """0 where the keys leave the hand in line with its forearm (then it stays so wherever the elbow has gone), 1 where they point it somewhere"""
        w = np.empty(n)
        for i in range(n):
            a, b, u = s.late('d' + side, side, i / FPS, lambda v: float(np.linalg.norm(v[1])))
            w[i] = min(1., a if b is None else a + (b - a) * u)
        return w

    def anatomy(s, n=None):
        """elbows follow the hands as in a real arm: for every picture and arm the place of the elbow on its circle that lets the hand
        be where the keys want it with the least strain, near the keyed direction, without jumps. Fills s.arms"""
        n = n or int(max(k[-1][0] for k in (tr.k for tr in s.tr.values()) if k) * FPS) + 2
        s.arms, s.wrists, s.asked = {}, {}, {}
        J = 72
        ang = np.arange(J) * 2 * np.pi / J
        G = [s.film(f) for f in range(n)]
        cuts = sorted({int(np.ceil(c * FPS - 1e-6)) for c in s.cuts if 0 < c * FPS < n})
        C = np.array([m['spine_03'] for m, _ in G])
        ahead, left, up = -C[:, :, 1], C[:, :, 0], C[:, :, 2]
        at = lambda b_: np.array([p[b_] for _, p in G])
        body = [(at('pelvis'), at('spine_03'), .165)] + [(at(a + x), at(b_ + x), r_) for x in 'lr' for a, b_, r_ in (('thigh_', 'calf_', .108), ('calf_', 'foot_', .087))]
        out_, wr_ = {}, {}
        for side, sg in (('l', 1), ('r', -1)):
            S, E, W = (np.array([p[b + side] for _, p in G]) for b in ('upperarm_', 'lowerarm_', 'hand_'))
            mid, ind, pk, h0 = (s.H[b + side] for b in ('middle_01_', 'index_01_', 'pinky_01_', 'hand_'))
            d0 = nz(mid - h0)
            r0 = nz((ind - pk) - d0 * ((ind - pk) @ d0))
            Mh = np.array([m['hand_' + side] for m, _ in G])
            d, r = Mh @ d0, Mh @ r0
            ax = unit(W - S)
            c = S + ax * dot(E - S, ax)[:, None]                       # middle of the elbow's circle
            b = E - c
            rad = np.linalg.norm(b, axis=1)
            b = unit(b)
            q = np.cross(ax, b)
            dirs = b[:, None] * np.cos(ang)[None, :, None] + q[:, None] * np.sin(ang)[None, :, None]        # angle 0 = as keyed
            El = c[:, None] + dirs * np.maximum(rad, .004)[:, None, None]
            f, U, o = arm_frame(S[:, None], El, W[:, None], sg)
            fl, sd, ro = wrist_read(f, U, o, np.broadcast_to(d[:, None], f.shape), np.broadcast_to(r[:, None], f.shape))
            over = lambda x, k: (np.maximum(0, x - EASY[k][1]) + np.maximum(0, EASY[k][0] - x)) / 10
            near = np.minimum(ang, 2 * np.pi - ang)[None] / np.radians(45)
            oc, uc, ac = dot(dirs, left[:, None]) * sg, dot(dirs, up[:, None]), dot(dirs, ahead[:, None])
            big = s.stand / .941
            press = np.zeros((n, J))                                   # upper arm, elbow and forearm stay out of trunk and legs
            for P, m in (((S[:, None] + El) / 2, .5), (El, 1.), ((El + W[:, None]) / 2, 1.)):
                for A_, B_, r_ in body:
                    press += m * (np.maximum(0, r_ * big + .02 - away(P, A_, B_)) / .025) ** 2
            cost = over(fl, 'flex') ** 2 + 1.3 * over(sd, 'side') ** 2 + 1.2 * over(ro, 'roll') ** 2 + .25 * (ro / 60) ** 2 + .9 * near ** 2 \
                + 14 * np.maximum(0, -oc - .20) ** 2 + 9 * np.maximum(0, uc - .45) ** 2 + 5 * np.maximum(0, ac - .55) ** 2 + press
            # the same angle in neighbouring pictures means: the elbow has not moved round (carried along with the chest)
            carry = np.zeros(n)
            for i in range(1, n):
                R = C[i] @ C[i - 1].T
                v, a0 = R @ b[i - 1], R @ ax[i - 1]
                k = np.cross(a0, ax[i])
                sn = np.linalg.norm(k)
                if sn > 1e-7:
                    v = turn(v, k / sn, np.arctan2(sn, a0 @ ax[i]))
                carry[i] = np.arctan2(v @ q[i], v @ b[i])               # where the old keyed direction lies now
            stiff = .22 * (.25 + np.clip(rad / (.13 * s.stand / .941), 0, 1.5) ** 2)
            best, T, B = cost[0].copy(), np.empty((n, J)), np.zeros((n, J), int)
            T[0] = cost[0]
            dj = np.arange(-7, 8)
            for i in range(1, n):
                if i in cuts:
                    B[i] = int(np.argmin(T[i - 1]))
                    T[i] = T[i - 1].min() + cost[i]
                    continue
                sh_ = carry[i] / (2 * np.pi / J)
                j0 = np.arange(J)[:, None] - dj[None] - int(round(sh_))   # state before
                step = (dj[None] + int(round(sh_)) - sh_) * 360 / J / 10
                tot = T[i - 1][j0 % J] + stiff[i] * step ** 2
                k = tot.argmin(1)
                B[i] = (j0 % J)[np.arange(J), k]
                T[i] = tot[np.arange(J), k] + cost[i]
            j = int(np.argmin(T[-1]))
            path = np.empty(n)
            for i in range(n - 1, -1, -1):
                path[i] = ang[j]
                j = B[i][j]
            v = b * np.cos(path)[:, None] + q * np.sin(path)[:, None]
            v = np.einsum('nji,nj->ni', C, v)                          # in the frame of the chest
            for a_, e_ in zip([0] + cuts, cuts + [n]):                 # the grid of 5 degrees away, corners round
                if e_ - a_ > 2:
                    w_ = np.pad(v[a_:e_], ((2, 2), (0, 0)), 'edge')
                    v[a_:e_] = unit(w_[:-4] + 2.5 * w_[1:-3] + 3.5 * w_[2:-2] + 2.5 * w_[3:-1] + w_[4:])
            out_[side] = v
            # the hand itself: as keyed, inside its limits, and never whipping round between two pictures
            e = np.einsum('nij,nj->ni', C, v)
            e = unit(e - ax * dot(e, ax)[:, None])
            f, U, o = arm_frame(S, c + e * np.maximum(rad, .004)[:, None], W, sg)
            x = np.stack(wrist_read(f, U, o, d, r), 1)
            x[:, :2] *= s.led(side, n)[:, None]
            lo, hi = np.array([WRIST[k] for k in ('flex', 'side', 'roll')]).T
            s.asked[side] = x
            miss = np.maximum(0, np.maximum(lo - x, x - hi)) / (14, 9, 22)
            hold = np.array([s.world_share('a' + side, i / FPS) for i in range(n)])
            wt = (1 + 24 * hold ** 3) / (1 + (miss ** 2).sum(1))
            q = s.closed(side, n)[:, None]
            lo, hi = (v + (np.array([FIST[k][j] for k in ('flex', 'side', 'roll')]) - v) * q for j, v in enumerate((lo, hi)))
            x = np.stack([soft(x[:, k], lo[:, k], hi[:, k]) for k in range(3)], 1)
            y = np.stack([glide(x[:, k], wt, most, lam, 1.0, cuts) for k, most, lam in ((0, 24., 1.2), (1, 11., 1.2), (2, 38., 2.2))], 1)
            wr_[side] = np.clip(y, lo, hi)
        s.arms, s.wrists = out_, wr_
        return s

    def _pose(s, t, raw, off):
        g = lambda n: (raw[n] if raw and n in raw else s.tr[n].at(t))
        H = s.H
        face = float(g('face'))
        F = rz((face + 90) * D2R)
        hip = g('hip') + off
        Mp, Mc = s.body(face, g('hr')), s.body(face, g('ch'))
        M, pos = {}, {}
        M['Root'], pos['Root'] = np.eye(3), np.zeros(3)
        M['pelvis'], pos['pelvis'] = Mp, hip
        # spine
        for b, w in (('spine_01', .30), ('spine_02', .68), ('spine_03', 1.0)):
            M[b] = slerp(Mp, Mc, w) if w < 1 else Mc
            p = s.par[b]
            pos[b] = pos[p] + M[p] @ (H[b] - H[p])
        p = 'spine_03'
        pos['neck_01'] = pos[p] + Mc @ (H['neck_01'] - H[p])
        # head
        Mh = s.body(face, g('hd'))
        lw = float(g('lookw'))
        if lw > 0:
            eye = pos['neck_01'] + Mc @ (H['head'] - H['neck_01']) + np.array([0, 0, .1])
            d = F.T @ (g('look') - eye)          # facing frame: -Y ahead, +X left
            yaw = np.degrees(np.arctan2(d[0], -d[1]))
            pit = np.degrees(np.arctan2(-d[2], np.hypot(d[0], d[1])))
            cy = s.tr['ch'].at(t)
            yaw = np.clip(yaw, cy[0] - 78, cy[0] + 78)
            Ml = s.body(face, (yaw, np.clip(pit, -65, 65), g('hd')[2]))
            Mh = slerp(Mh, Ml, lw)
        M['neck_01'] = slerp(Mc, Mh, .42)
        M['head'] = Mh
        pos['head'] = pos['neck_01'] + M['neck_01'] @ (H['head'] - H['neck_01'])
        ax = lambda B: np.stack([-B[:, 1], B[:, 0], B[:, 2]], 1)     # columns: ahead, left, up
        Ac, Af, Ap = ax(Mc), ax(F), ax(Mp)
        sh = g('sh')
        for side, sg, k in (('l', 1, 0), ('r', -1, 1)):
            out = lambda A: A * np.array([1, sg, 1])        # ahead, outward, up for this side
            cl = 'clavicle_' + side
            pos[cl] = pos['spine_03'] + Mc @ (H[cl] - H['spine_03'])
            ua, la, ha = 'upperarm_' + side, 'lowerarm_' + side, 'hand_' + side
            sj0 = pos[cl] + Mc @ (H[ua] - H[cl])

            def tgt(v, sj):
                sp, q = v
                q = np.asarray(q, float)
                if sp == 'w':
                    return q
                return sj + out(Ac if sp == 'c' else Af) @ q * s.arm
            tp = s.tr['a' + side].at(t, lambda v: tgt(v, sj0))
            # collar bone goes along when the arm reaches up or ahead
            dv = tp - sj0
            r = np.linalg.norm(dv) / s.arm
            up = nz(dv) @ Ac[:, 2]
            fw = nz(dv) @ Ac[:, 0]
            lift = np.clip((up + .15) * 26, 0, 26) * min(1, r) + float(sh[k])
            reach = np.clip((r - .8) / .2, 0, 1) * 14 * max(0, fw)
            Q = axis_angle(Ac[:, 0], -sg * lift * D2R) @ axis_angle(Ac[:, 2], -sg * reach * D2R)
            # sign: outward end of the collar bone moves up
            if ((Q @ (Mc @ (H[ua] - H[cl]))) - Mc @ (H[ua] - H[cl])) @ Ac[:, 2] < 0 and lift > 0:
                Q = axis_angle(Ac[:, 0], sg * lift * D2R) @ axis_angle(Ac[:, 2], -sg * reach * D2R)
            M[cl] = Q @ Mc
            pos[ua] = pos[cl] + M[cl] @ (H[ua] - H[cl])
            tp = s.tr['a' + side].at(t, lambda v: tgt(v, pos[ua]))
            pole = out(Ac) @ g('e' + side)
            if s.arms:
                x = np.clip(t * FPS, 0, len(s.arms[side]) - 1)
                i = min(int(x), len(s.arms[side]) - 2)
                a_, b_ = s.arms[side][i], s.arms[side][i + 1]
                pole = Mc @ (a_ if a_ @ b_ < -.2 else a_ + (b_ - a_) * (x - i))
            ws = s.world_share('a' + side, t)
            if ws > .01:
                dd = tp - pos[ua]
                over = np.linalg.norm(dd) - .955 * s.arm
                if over > 0:
                    s.miss = s.miss + nz(dd) * min(over, .22) * np.array([1, 1, .6])
                    s.held = max(s.held, ws)
            M[ua], M[la], pos[la], pos[ha], rr = s.limb(pos[ua], tp, pole, ua, la, ha, np.array([0, 1.0, 0]), 'arm ' + side, t)
            # hand
            f3 = nz(pos[ha] - pos[la])
            wd = lambda v: (np.asarray(v[1], float) if v[0] == 'w' else out(Ac) @ np.asarray(v[1], float))
            q0, q1, w = s.late('d' + side, side, t, wd)
            dr = q0 if q1 is None else q0 + (q1 - q0) * w
            w = min(1, np.linalg.norm(dr))
            d = nz(f3 * (1 - w) + (nz(dr) * w if w > 1e-6 else 0))
            q0, q1, w = s.late('p' + side, side, t, wd)
            pm = q0 if q1 is None else q0 + (q1 - q0) * w
            mid, ind, pk = H['middle_01_' + side], H['index_01_' + side], H['pinky_01_' + side]
            d0 = nz(mid - H[ha])
            p0 = nz(np.cross(d0, ind - pk)) * sg
            if s.arms:                                                   # as far as a real wrist goes, no further
                f_, U_, o_ = arm_frame(pos[ua], pos[la], pos[ha], sg)
                x = np.clip(t * FPS, 0, len(s.wrists[side]) - 1)
                i = min(int(x), len(s.wrists[side]) - 2)
                a_, b_ = s.wrists[side][i], s.wrists[side][i + 1]
                d, pm = wrist_make(f_, U_, o_, *(a_ if abs(b_ - a_).max() > 60 else a_ + (b_ - a_) * (x - i)))
            M[ha] = frame2(d, pm) @ frame2(d0, p0).T
            # most of the turn of the hand goes into the forearm, as in a real arm
            M[la] = s.share_twist(M[la], M[ha], f3, .62)
            s.fingers(t, side, sg, M, pos, ha, p0)
            # legs
            th, cf, ft, bl = 'thigh_' + side, 'calf_' + side, 'foot_' + side, 'ball_' + side
            pos[th] = hip + Mp @ (H[th] - H['pelvis'])
            an0, ba0 = H[ft], H[bl]
            fk = s.tr['f' + side]

            def foot(v):
                """-> ankle xyz, forward dir xyz, sole up dir xyz (9 numbers, so mixed kinds of keys blend)"""
                sp, q = v
                q = np.asarray(q, float)
                if sp == 'g':
                    yaw = q[2] * D2R
                    fd = np.array([np.cos(yaw), np.sin(yaw), 0])
                    h = q[3] * D2R
                    up = q[4] if len(q) > 4 else 0
                    ball = np.array([q[0], q[1], up]) + fd * (an0[1] - ba0[1]) + EZ * ba0[2]
                    back, hi = an0[1] - ba0[1], an0[2] - ba0[2]
                    fd2 = fd * np.cos(h) - EZ * np.sin(h)
                    ud = EZ * np.cos(h) + fd * np.sin(h)
                    return np.concatenate([ball - fd2 * back + ud * hi, fd2, ud])
                A = out(Af if sp == 'a' else Ap)
                an = pos[th] + A @ q[:3] * s.leg
                sd = nz(an - pos[th])
                kp = nz(A @ s.tr['k' + side].at(t))
                fw = nz(kp - sd * (kp @ sd))
                a = q[3] * D2R
                fd = nz(fw * np.cos(a) + sd * np.sin(a))
                return np.concatenate([an, fd, nz(np.cross(np.cross(fd, -sd), fd))])
            v9 = fk.at(t, foot)
            i = max([j for j in range(len(fk.k)) if fk.k[j][0] <= t] or [0])
            kv = g('k' + side)
            pole = nz(out(Ap if fk.k[i][1][0] == 'b' else Af) @ kv)
            if i + 1 < len(fk.k) and (fk.k[i][1][0] == 'b') != (fk.k[i + 1][1][0] == 'b'):      # foot leaves or meets the water: the knee turns over with it, not in one picture
                u = warp(fk.k[i + 1][2], (t - fk.k[i][0]) / (fk.k[i + 1][0] - fk.k[i][0])) if t > fk.k[i][0] else 0.
                pole = pole * (1 - u) + nz(out(Ap if fk.k[i + 1][1][0] == 'b' else Af) @ kv) * u
            M[th], M[cf], pos[cf], pos[ft], rr = s.limb(pos[th], v9[:3], pole, th, cf, ft, np.array([0, -1.0, 0]), 'leg ' + side, t)
            fd, ud = nz(v9[3:6]), v9[6:9]
            d0, u0 = np.array([0, -1.0, 0]), EZ
            M[ft] = frame2(fd, ud) @ frame2(d0, u0).T
            pos[bl] = pos[ft] + M[ft] @ (H[bl] - H[ft])
            # toes stay flat while the heel lifts
            flat = frame2(nz(fd * [1, 1, 0], fd), EZ) @ frame2(d0, u0).T
            lift = np.clip((ud @ EZ - .5) * 2, 0, 1) * (1 if pos[bl][2] < .12 else 0) * (1 if fd[2] < 0 else 0)
            M[bl] = slerp(M[ft], flat, lift)
        return M, pos

    def limb(s, a, target, pole, b1, b2, b3, pole0, what, t):
        """two bones from a to target, middle joint towards pole"""
        H = s.H
        l1, l2 = np.linalg.norm(H[b2] - H[b1]), np.linalg.norm(H[b3] - H[b2])
        v = target - a
        L = np.linalg.norm(v)
        full = l1 + l2
        rr = L / full
        if rr > 1.02:
            s.warn.append((round(t, 3), what, round(rr, 3)))
        # soft end: never quite straight, no pop
        lim = .985
        if rr > lim * .94:
            x0 = lim * .94
            L = full * (x0 + (lim - x0) * (1 - np.exp(-(rr - x0) / (lim - x0))))
        L = max(L, abs(l1 - l2) + .02 * full)
        if what[0] == 'a':                               # an elbow with flesh and a gauntlet on it: the hand stays so far from the shoulder, and swings past it in a bow
            L = (L ** 6 + (.394 * full) ** 6) ** (1 / 6)
        d = nz(v)
        ca = np.clip((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1)
        pl = pole - d * (pole @ d)
        if np.linalg.norm(pl) < 1e-4:
            pl = np.cross(d, [.3, .2, .9])
        pl = nz(pl)
        e = a + d * (l1 * ca) + pl * (l1 * np.sqrt(max(0, 1 - ca * ca)))
        h = a + d * L
        d1, d2 = nz(e - a), nz(h - e)
        r1, r2 = nz(H[b2] - H[b1]), nz(H[b3] - H[b2])
        # hinge: at rest square to both bones, sign from pole0
        def second(dd, pp):
            return frame2(dd, pp)
        M1 = second(d1, pl) @ second(r1, pole0).T
        M2 = second(d2, pl) @ second(r2, pole0).T
        return M1, M2, e, h, rr

    @staticmethod
    def share_twist(Ml, Mh, ax, w):
        """turn Ml about ax by w of the difference in roll between Ml and Mh"""
        Q = Mh @ Ml.T
        q = q_from(Q)
        a = 2 * np.arctan2(q[1:] @ ax, q[0])
        a = (a + np.pi) % (2 * np.pi) - np.pi
        return axis_angle(ax, a * w) @ Ml

    def fingers(s, t, side, sg, M, pos, ha, p0):
        a, b, w = s.late('g' + side, side, t, lambda v: v, .35)
        b = b or a
        A, B = HANDS[a], HANDS[b]
        H = s.H
        Mh = M[ha]
        d_mid = nz(H['middle_02_' + side] - H['middle_01_' + side])
        acr = nz(np.cross(p0, d_mid))
        for f, name in enumerate(FING):
            cur = [A[0][f][j] * (1 - w) + B[0][f][j] * w for j in range(3)]
            spr = (A[1] * (1 - w) + B[1] * w) * (1.5 - f) / 1.5
            par, Mp = ha, Mh
            d = nz(H[f'{name}_02_{side}'] - H[f'{name}_01_{side}'])
            hinge = nz(np.cross(d, p0))
            base = nz(H[f'index_01_{side}'] - H[f'pinky_01_{side}'])
            sax = nz(np.cross(d, base))
            le = [LEAN.get(s.kind, {}).get(q, (0, 0, 0, 0))[f] for q in (a, b)]
            le = le[0] * (1 - w) + le[1] * w
            Q = Mh @ axis_angle(np.cross(base, p0), le * D2R) @ axis_angle(sax, spr * D2R) if le else Mh @ axis_angle(sax, spr * D2R)
            for j in range(3):
                bn = f'{name}_0{j + 1}_{side}'
                pos[bn] = pos[par] + Mp @ (H[bn] - H[par])
                Q = Q @ axis_angle(hinge, cur[j] * D2R)
                M[bn] = Q
                par, Mp = bn, Q
        Ra, Rb = s.thumb(a, side, p0), s.thumb(b, side, p0)
        par, Mp = ha, Mh
        for j in range(3):
            bn = f'thumb_0{j + 1}_{side}'
            pos[bn] = pos[par] + Mp @ (H[bn] - H[par])
            M[bn] = Mp @ (Ra[j] if a == b or w <= 0 else slerp(Ra[j], Rb[j], w))
            par, Mp = bn, M[bn]

    def thumb(s, pose, side, p0):
        """three rotations, each against the bone before it"""
        if (pose, side) in s.thumbs:
            return s.thumbs[pose, side]
        H, ha = s.H, 'hand_' + side
        T = [H[f'thumb_0{j}_{side}'] for j in (1, 2, 3)] + [s.T[f'thumb_03_{side}']]
        V = THUMB.get(s.kind + ':' + pose) or THUMB.get(pose)
        if V:
            x = nz(H['middle_01_' + side] - H[ha])
            y = nz(np.cross(p0, x))
            y = y * np.sign(y @ (H['index_01_' + side] - H['pinky_01_' + side]))
            Q, R = np.eye(3), []
            for j in range(3):
                want = nz(x * V[j][0] + y * V[j][1] + p0 * V[j][2])
                N = least_turn(Q @ nz(T[j + 1] - T[j]), want) @ Q
                if j == 0 and V[3]:
                    N = axis_angle(want, V[3] * D2R * np.sign(np.cross(x, y) @ p0)) @ N
                R.append(Q.T @ N)
                Q = N
        else:
            tb = HANDS[pose][2]
            d = nz(H[f'thumb_03_{side}'] - H[f'thumb_01_{side}'])
            hinge = nz(np.cross(d, nz(p0 * .8 + nz(H[f'pinky_01_{side}'] - H[f'index_01_{side}']))))
            R = [axis_angle(nz(np.cross(d, p0)), tb[3] * D2R) @ axis_angle(hinge, tb[0] * D2R), axis_angle(hinge, tb[1] * D2R), axis_angle(hinge, tb[2] * D2R)]
        s.thumbs[pose, side] = R
        return R

    # ----- sampling a stretch of time -----
    def springed(s, t0, t1, sub=4):
        """channels that follow with a spring, on a fine grid"""
        n = int(round((t1 - t0) * FPS * sub)) + 1
        ts = t0 + np.arange(n) / (FPS * sub)
        out = {}
        dt = 1 / (FPS * sub)
        for ch, (f, z) in s.spring.items():
            x = np.array([np.atleast_1d(s.tr[ch].at(t)) for t in ts])
            y = np.empty_like(x)
            p, v = x[0].copy(), np.zeros(x.shape[1])
            w = 2 * np.pi * f
            y[0] = p
            for i in range(1, n):
                if any(ts[i - 1] < q - 1e-6 <= ts[i] for q in s.cuts):
                    p, v = x[i].copy(), np.zeros(x.shape[1])
                for _ in range(2):
                    a = w * w * (x[i] - p) - 2 * z * w * v
                    v += a * dt / 2
                    p = p + v * dt / 2
                y[i] = p
            out[ch] = y
        return ts, out

    def film(s, f):
        """the pose of picture f exactly as it is baked, springs included (for the checks)"""
        if not hasattr(s, 'sp'):
            s.sp = s.springed(0, max(k[-1][0] for k in (tr.k for tr in s.tr.values()) if k) + .1)[1]
        if s.arms is None:
            s.anatomy()
        n = int(f) * 4
        return s.pose(f / FPS, {c: v[min(n, len(v) - 1)] for c, v in s.sp.items()})

    def bake(s, t0, t1, step=1, pre=.6):
        """-> frames, basis quaternions [F,B,4], pelvis offset [F,3], world heads [F,B,3], world rotations [F,B,3,3]"""
        s.warn = []
        s.film(int(t0 * FPS))                 # elbows first
        ts, sp = s.springed(t0 - pre, t1)
        F = np.arange(int(round(t0 * FPS)), int(round(t1 * FPS)) + 1)
        Q, L, P, W = [], [], [], []
        for f in F:
            ff = (f // step) * step
            t = ff / FPS
            raw = {c: (v[int(round((t - (t0 - pre)) * FPS * 4))] if v.shape[1] > 1 else v[int(round((t - (t0 - pre)) * FPS * 4))]) for c, v in sp.items()}
            M, pos = s.pose(t, raw)
            q = []
            for b in s.names:
                p = s.par[b]
                G = M[b] @ s.R[b]
                if p is None:
                    basis = s.R[b].T @ G
                else:
                    basis = (s.R[p].T @ s.R[b]).T @ (M[p] @ s.R[p]).T @ G
                q.append(q_from(basis))
            Q.append(q)
            L.append(s.R['pelvis'].T @ (pos['pelvis'] - s.H['pelvis']))
            P.append([pos[b] for b in s.names])
            W.append([M[b] for b in s.names])
        Q = np.array(Q)
        for i in range(1, len(Q)):       # same half of the sphere, so curves do not jump
            flip = (Q[i] * Q[i - 1]).sum(-1) < 0
            Q[i][flip] *= -1
        return F, Q, np.array(L), np.array(P), np.array(W)
