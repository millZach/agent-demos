"""the moth, desk and laptop without Blender: stands in for bpy, collects every mesh and hair with its function of the second"""
import os, sys, ctypes, functools
from unittest.mock import MagicMock
HERE = os.path.dirname(os.path.abspath(__file__)); MOTH = os.path.dirname(HERE); W_ = "/root/worlds"
if MOTH.startswith(W_): COMMON, MAPS, SO = W_ + "/src", W_ + "/cache/moth", W_ + "/cache/moth"           # on the render machine
else: COMMON, MAPS, SO = os.path.dirname(MOTH) + "/stubs", os.path.dirname(MOTH) + "/cachecopy", os.path.dirname(MOTH) + "/work"      # on the home server: copies of film.py, post.py, move.py and of the wing maps
os.environ["MOTH_CACHE"] = SO; os.environ.setdefault("OMP_NUM_THREADS", "1")
for m in ("bpy", "mathutils", "bmesh"): sys.modules[m] = MagicMock()
sys.path[:0] = [COMMON, MOTH]
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from common import film
class Ob:
    def __init__(s, kind, name, V, F=None, c=None): s.kind, s.name, s.V, s.F, s.c, s.f, s.up = kind, name, np.asarray(V, float), F, c, None, None
OBS = []
from common import move
def pts(o, f): o.f = f; return o
def obj(o, f): o.f = f; o.kind = "frame" if o.kind == "frame" else o.kind + "+m"; return o
move.pts, move.obj, move.num, move.call = pts, obj, lambda *a: None, lambda *a: None
import kit
def mesh(name, V, F, mat=None, uv=None, attrs=None, smooth_=True, parent=None):
    F = np.asarray(F); F = np.hstack([F, F[:, -1:]]) if F.shape[1] == 3 else F
    o = Ob("mesh", name, V, F.astype("i4")); o.uv = uv; o.up = parent; OBS.append(o); return o
def hair(name, P, r, mat, attrs=None, parent=None):
    o = Ob("hair", name, np.asarray(P).reshape(-1, 3)); o.k = P.shape[1]; o.c = attrs; o.up = parent; OBS.append(o); return o
class Img:
    def __init__(s, path):
        a = Image.open(MAPS + "/" + os.path.basename(path)); s.size = a.size; s.a = a; s.colorspace_settings = MagicMock(); s.pixels = s
    def foreach_get(s, out):
        a = np.asarray(s.a.convert("RGBA") if s.a.mode != "I;16" else s.a.convert("RGBA"), np.float32) / 255; out[:] = a[::-1].ravel()
import bpy
bpy.data.images.load = lambda p, check_existing=True: Img(p)
bpy.data.objects.new = lambda n, d: Ob("frame", n, np.zeros((1, 3)))
class E:                      # empties
    pass
class Mx:
    def __init__(s, m): s.m = m
    @staticmethod
    def Translation(v): m = np.eye(4); m[:3, 3] = v; return Mx(m)
    def inverted(s): return Mx(np.linalg.inv(s.m))
sys.modules["mathutils"].Matrix = Mx
CALLS = []
move.call = lambda f: CALLS.append(f)
import animal, room
Ob.parent = property(lambda s: s.up, lambda s, v: setattr(s, "up", v))
def link(o, parent=None):
    o.up = parent; return o
for m in (kit, animal, room):
    m.mesh, m.hair, m.link = mesh, hair, link
for M_ in (animal, room):
    for f in [x for x in dir(M_) if x.startswith("m_")]: setattr(M_, f, lambda *a, **k: None)
class Tri(list):
    def __iter__(s): return iter([MagicMock()] * 3)
    def __getitem__(s, i): return MagicMock()
def GG(*a):
    g = MagicMock(); g.n = lambda *a, **k: MagicMock(outputs=Tri([0] * 3)); return g
room.G = GG
def screen(sc, LID, inv, q):
    from common import post
    P = lambda u, v, n: np.array([post.point("moth", *x, n) for x in zip(u, v)])
    a = .15; b = .0844
    for nm, (x0, x1, y0, y1), n in (("silkclip", (-a, a, -b, b), .006), ("button", (.105, .15, -.113, -.097), .006)):
        o = mesh(nm, P([x0, x1, x1, x0], [y0, y0, y1, y1], n), np.array([[0, 1, 2, 3]])); o.parent = LID; o.matrix_parent_inverse = inv
room.screen = screen
if not os.path.exists(SO + "/ras.so"): import subprocess; subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", HERE + "/ras.c", "-o", SO + "/ras.so", "-lm"], check=True)
L = ctypes.CDLL(SO + "/ras.so"); p_ = lambda a: a.ctypes.data_as(ctypes.c_void_p)

def up_matrix(o, t):
    M = np.eye(4)
    while o is not None:
        m = np.eye(4)
        if o.f is not None and o.kind == "frame": m = np.asarray(o.f(t))
        elif getattr(o, "scale", None) is not None: m = np.diag([*o.scale, 1.])
        if getattr(o, "matrix_parent_inverse", None) is not None and o.up is not None: m = o.matrix_parent_inverse.m @ m
        M = m @ M; o = o.up
    return M

def world(o, t):
    if o.kind == "mesh+m": M = np.asarray(o.f(t)); return o.V @ M[:3, :3].T + M[:3, 3]
    V = np.asarray(o.f(t), float) if o.f is not None else o.V
    if o.up is not None:
        M = up_matrix(o.up, t)
        if getattr(o, "matrix_parent_inverse", None) is not None: M = M @ o.matrix_parent_inverse.m
        V = V @ M[:3, :3].T + M[:3, 3]
    return V

COL = {"silkclip": (.16, .15, .17), "button": (.1, .3, .9), "stitches": (.3, .2, .12), "doll": (.8, .5, .3), "dust": (.9, .85, .6), "fallen": (.6, .45, .3), "grey": (.42, .42, .44), "leg fl": (1., .45, .2), "leg fr": (.3, .75, 1.), "leg ml": (.5, .95, .3), "leg mr": (1., .35, .85), "leg hind": (.8, .8, .3), "eye": (.05, .04, .04), "wing F": (.75, .42, .25), "wing H": (.62, .36, .30),
       "desk": (.35, .22, .13), "stool": (.4, .27, .17), "laptop": (.45, .1, .07), "lid": (.5, .12, .08), "silk": (.95, .8, .55), "keys": (.75, .65, .5), "cup": (.8, .8, .75), "floor": (.3, .3, .3), "touch": (.4, .28, .18)}
_uvc = {}
def facecol(o, V):
    P = V[o.F]; n = np.cross(P[:, 2] - P[:, 0], P[:, 1] - P[:, 3] + 1e-12); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    c = np.array(next((v for k, v in COL.items() if o.name.startswith(k)), (.5, .4, .33)))[None]
    if o.name[:6] in ("wing F", "wing H") and "vein" not in o.name:
        w = o.name[5]
        if o.name not in _uvc:
            a = np.asarray(Image.open(f"{MAPS}/wing_{w}_small.png").convert("RGB"), float)[::-1] / 255; e = np.asarray(Image.open(f"{MAPS}/wear_{w}_{o.name[6]}.png").convert("RGB"), float)[::-1, :, 0] / 255
            q = o.uv[o.F].mean(1); at = lambda A: A[np.clip((q[:, 1] * (A.shape[0] - 1)).astype(int), 0, A.shape[0] - 1), np.clip((q[:, 0] * (A.shape[1] - 1)).astype(int), 0, A.shape[1] - 1)]
            _uvc[o.name] = at(a), at(e) > .5
        c, ok = _uvc[o.name]
    s = .40 + .60 * np.abs(n @ np.array([-.55, -.35, .76]))
    return (c * s[:, None]).astype("f4")

def draw(t, cam, size=(960, 540), hairs=True, skip=(), only=None):
    W, H = size; pos, look, lens = cam; pos, look = np.array(pos, float), np.array(look, float)
    f = look - pos; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); h = 18. / lens
    def proj(P):
        q = P - pos; z = q @ f; zz = np.where(np.abs(z) < 1e-6, 1e-6, z)
        return np.stack([((q @ r) / zz / h / 2 + .5) * W, .5 * H - (q @ u) / zz / h / 2 * W, z], 1).astype("f4").copy(order="C")
    Z = np.full((H, W), 1e9, "f4"); I = np.zeros((H, W, 3), "f4"); I[:] = np.linspace(.23, .16, H)[:, None, None]
    for o in OBS:
        if o.name.startswith(tuple(skip)) if skip else False: continue
        if only and not o.name.startswith(tuple(only)): continue
        if o.kind.startswith("mesh"):
            V = world(o, t); c = facecol(o, V); F = o.F
            if o.name in _uvc: k = _uvc[o.name][1]; F, c = F[k].copy(order="C"), c[k].copy(order="C")
            P = proj(V); L.quads(p_(P), p_(F), ctypes.c_int64(len(F)), p_(c), p_(Z), p_(I), W, H)
        elif o.kind == "hair" and hairs:
            V = world(o, t); P = proj(V); n = len(V) // o.k
            if o.c: a, b = (np.sqrt(np.clip(np.asarray(o.c[x]), 0, 1)).astype("f4").copy(order="C") for x in ("base", "tip"))
            else: a = b = np.broadcast_to(np.array((.62, .47, .3), "f4"), (n, 3)).copy(order="C")
            q = next((np.array(v) for k, v in COL.items() if o.name.startswith(k) and k[:3] == "leg"), None)
            if q is not None and TINT[0]: a = (a * .5 + .35 * q).astype("f4"); b = (b * .5 + .5 * q).astype("f4")
            L.strands(p_(P), ctypes.c_int64(n), o.k, p_(a), p_(b), p_(Z), p_(I), W, H)
    return (np.clip(I, 0, 1) * 255).astype("u1"), Z
TINT = [True]
def filmcam(t): p, l, f = film.cam("moth", t); return p, l, f
SIDE = ((-1.62, .36, 1.34), (-.04, -.38, 1.08), 24.)

def setup(q="move", t=11.0, rooms=True):
    move.NOW[0] = t
    if rooms:
        rng = np.random.default_rng(3); mats = dict(desk=None, stool=None)
        room.desk(rng, q, mats); room.laptop(MagicMock(), rng, q, mats); room.small_things(np.random.default_rng(31), q, mats); room.dust(np.random.default_rng(41), q)
    animal.build(None, t, q)
