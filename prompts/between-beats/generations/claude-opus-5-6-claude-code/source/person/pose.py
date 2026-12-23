"""Her head in view space (centimetres; origin = the target on her cheek). numpy only.
she(ex, b)  -> vertices of the ICT head in the reference pose for expression weights ex. Everything else (hair, water, shirt) builds on the constants here."""
import numpy as np, ictface

SEED, SIZE, BIAS = 206, .75, [1.3, -.2, 0, -.2, -.3, .3]
TILT = 20.0                       # the camera looks down on her world by this many degrees
UP = np.array([0, np.cos(np.radians(TILT)), np.sin(np.radians(TILT))])     # the world's up in view space
YAW, NOD, ROLL = 28.0, 13.0, -4.0  # her head in view space: turned to the picture's right, chin down, a little tipped
LEAN = 50.0                       # the trunk leans towards us (view space)
AIM = np.array([-4.45, .42])    # the target on the neutral face, front view (x, y)
DEPTH = .035                      # the target lies this far under the skin (cm)
REST = dict(eyeLookDown=.55, eyeBlink=.27, browInnerUp=.10, mouthPress=.05, jawOpen=.028, cheekSquint=.02, mouthFrown=.16)


def ids():
    w = np.random.default_rng(SEED).normal(size=100) * SIZE; w[:len(BIAS)] += BIAS; return w


def rot(yaw=0, pitch=0, roll=0):
    y, p, r = np.radians([yaw, pitch, roll]); X = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]]); Y = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    Z = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]]); return Z @ X @ Y


def tri(lo=0, hi=9230):
    return np.array([[f[0], f[i], f[i + 1]] for f in ictface.faces(lo, hi) for i in range(1, len(f) - 1)], np.int32)


def hit(v, T, xy):
    """front-most point of the mesh at x, y: returns triangle, barycentric weights"""
    a, b, c = v[T[:, 0]], v[T[:, 1]], v[T[:, 2]]; d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); d = np.where(abs(d) < 1e-12, 1e-12, d); x, y = xy
    u = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / d; w = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / d; ok = (u >= 0) & (w >= 0) & (u + w <= 1)
    z = np.where(ok, a[:, 2] + u * (b[:, 2] - a[:, 2]) + w * (c[:, 2] - a[:, 2]), -1e9); i = int(np.argmax(z)); return i, np.array([1 - u[i] - w[i], u[i], w[i]])


def normals(v, T):
    n = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]); N = np.zeros_like(v)
    for i in range(3):
        np.add.at(N, T[:, i], n)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


_c = {}


def frame():
    """What maps the ICT head into view space: rotation of head and trunk, pivot, shift."""
    if not _c:
        v = ictface.mix(ids(), REST).astype(float); T = tri(); i, w = hit(v, T, AIM); p = w @ v[T[i]]; R = rot(YAW, NOD, ROLL); B = rot(8, LEAN, 0); n = w @ normals(v, T)[T[i]]; n = R @ (n / np.linalg.norm(n))
        _c.update(R=R, B=B, p=p, tri=T[i], w=w, n=n, pivot=np.array([0, -9.5, -4.5]), shift=-(R @ p) + np.array([0, 0, DEPTH]))
    return _c


def place(v):
    """ICT coordinates -> view space. The neck bends between head and trunk."""
    c = frame(); s = np.clip((v[:, 1] - 1.2 * np.clip(-(v[:, 2] - 0) / 10, -1, 1) + 11.8) / 6.8, 0, 1); s = (s * s * (3 - 2 * s))[:, None]; q = v - c["pivot"]; h = q @ c["R"].T; b = q @ c["B"].T; o = h * s + b * (1 - s)
    return o + c["R"] @ c["pivot"] + c["shift"] + (1 - s) * BACK


def weight(v):
    """1 = moves with the head, 0 = with the trunk (neutral coordinates)"""
    s = np.clip((v[:, 1] - 1.2 * np.clip(-(v[:, 2] - 0) / 10, -1, 1) + 11.8) / 6.8, 0, 1); return s * s * (3 - 2 * s)


def trunk(v):
    """a point fixed to the trunk"""
    c = frame(); return (v - c["pivot"]) @ c["B"].T + c["R"] @ c["pivot"] + c["shift"] + BACK


def pivot():
    """the joint of the neck in view space"""
    c = frame(); return c["R"] @ c["pivot"] + c["shift"]


def down():
    """gravity in neutral head coordinates"""
    return -(UP @ frame()["R"])


def chin():
    """where the drop hangs"""
    v = she()[:9409]; n = ictface.mix(ids(), REST)[:9409]; k = np.where((n[:, 1] < -5) & (n[:, 1] > -8.5) & (n[:, 2] > 6.5))[0]; return v[k[np.argmin(v[k] @ UP)]]


BACK = np.array([0, 1.0, -9.0])   # the trunk stands further back than the rigid neck would put it (along our line of sight, so it does not show)
def hold():
    """where the drop holds on to the skin: a little in front of the lowest point, so that the camera sees it hang"""
    v = she()[:9409]; c = chin(); k = np.where((np.abs(v[:, 0] - c[0]) < .7) & (v[:, 2] - c[2] > 2.7) & (v[:, 2] - c[2] < 3.3) & (v[:, 1] < c[1] + 1.5))[0]; return v[k[np.argmin(v[k] @ UP)]]


DROP = 16.3                       # centimetres from the hanging drop to the water


def she(ex=None):
    return place(ictface.mix(ids(), REST if ex is None else ex).astype(float))


if __name__ == "__main__":
    import sys, cv2, quick
    c = frame(); v = she(); print("normal at the target", c["n"], "degrees off", np.degrees(np.arccos(c["n"][2]))); print("bounds", v.min(0), v.max(0)); T = tri(0, 11144); u = v[:9409]
    i = int(np.argmin((v[:9409] @ UP) + 100 * (v[:9409, 1] < -14))); print("lowest of chin", i, v[i], ictface.mix(ids(), REST)[i])
    I = np.eye(3); rows = [[quick.label(quick.head2(v, W), t) for W, t in ((60, "film"), (28, "near"))]]; quick.sheet(rows, "/root/work/beats/look/person/q_pose.jpg")
    n = ictface.mix(ids(), {}); quick.sheet([[quick.head(ictface.mix(ids(), REST), y, 0, 440, 27) for y in (0, 40, 90)]], "/root/work/beats/look/person/q_her.jpg")
