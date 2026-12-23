"""Assembles the whole film into film.blend from the builders' assets.
bl build.py -- <out.blend> [--shape opens|narrow|square] [--no-alice] [--only pantry,library,...]
Every frame of every moving thing is written as plain keyframes, so any frame can be rendered alone on any machine.
"""
import bpy, sys, os, math, random, json, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as tl, kit, cloth
from kit import place, local_copy, key, key_pose, key_hide, bbox, META, mesh_np, tex_mat

T0 = time.time()
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]
SHAPE = argv[argv.index('--shape') + 1] if '--shape' in argv else 'opens'
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
sc = bpy.context.scene
FPS, N = tl.FPS, tl.N
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = N - 1
FR = np.arange(N + 1)
EYE, VEL, BODY = tl.eye_path(); PIT, YAW, ROL = tl.look(); LEAN = tl.lean()
B = tl.B
kit.load()


def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c


C = {k: coll(k) for k in ('shell', 'pantry', 'library', 'clocks', 'top', 'bottom', 'lamps', 'float', 'alice', 'cam')}
f_ = tl.frame


def rz(d): return Matrix.Rotation(math.radians(d), 4, 'Z')


# ---------------------------------------------------------------- the shape of the well
Z_PAN0, Z_PAN1 = -5.3, -13.9
RINGH = 2.56
NR = 8
LIB_TOP = [-19.4 - RINGH * k for k in range(NR)]          # top edge of each library ring
LIB_R = [7.0 - 0.645 * k for k in range(NR)]
Z_CLK0 = LIB_TOP[-1] - RINGH + 0.02
R_CLK = 2.06
Z_CLK1 = Z_CLK0 - 2.6 * 5
ZF = EYE[f_(35.52)][2] - 1.015                             # floor of the well: her palms press two to three centimetres into the leaves (0.49 m deep there); measured with where.py and heapmap.py
PALM, FORE, UNDER = 0.463, 0.450, 0.442                    # leaves pressed flat to these heights: under the palms, the forearms, the watch
R_PAN = 1.66


def R_shell(z):
    ks = [(-90, 1.78), (Z_CLK1 - 0.6, 1.78), (Z_CLK1, R_CLK + 0.10), (Z_CLK0, R_CLK + 0.10)]
    return float(np.interp(z, [k[0] for k in ks], [k[1] for k in ks]))


# ---------------------------------------------------------------- director's own surfaces
def noise2(a, z, seed, octs=((3, 1.3, 1.0), (7, 3.1, 0.45), (15, 7.0, 0.2), (31, 15.0, 0.1))):
    r = np.random.default_rng(seed); out = 0
    for k, kz, amp in octs:
        for _ in range(3):
            kk = max(1, k + r.integers(-1, 2)); out = out + amp / 2 * np.sin(kk * a + kz * r.uniform(0.6, 1.4) * z * r.choice([-1, 1]) + r.uniform(0, 6.28)) * np.sin(r.uniform(.5, 1.2) * kz * z + r.uniform(0, 6.28) + r.integers(0, 3) * a)
    return out


def tube(name, zs, Rf, mat, amp=0.03, seed=1, n=160, tile=2.0, dark=None, cut=None, target='shell'):
    a = np.linspace(0, 2 * np.pi, n + 1); zz = np.asarray(zs); A_, Z_ = np.meshgrid(a, zz)
    R0 = np.array([Rf(z) for z in zz])[:, None]; ns = noise2(A_, Z_, seed); ns[:, -1] = ns[:, 0]
    R_ = R0 + amp * ns
    V = np.c_[(R_ * np.cos(A_)).ravel(), (R_ * np.sin(A_)).ravel(), Z_.ravel()]
    ref = float(np.mean(R0)); s = np.r_[0, np.cumsum(np.hypot(np.diff(zz), np.diff(R0[:, 0])))]
    turns = max(1, round(2 * np.pi * ref / tile))
    uv = np.c_[(A_ / (2 * np.pi) * turns).ravel(), np.repeat(s[:, None], n + 1, 1).ravel() / tile]
    i, j = np.meshgrid(np.arange(len(zz) - 1), np.arange(n), indexing='ij'); q = (i * (n + 1) + j).ravel()
    F = np.c_[q, q + (n + 1), q + n + 2, q + 1]
    if cut is not None:
        ca = (a[:-1] + a[1:]) / 2; cz = (zz[:-1] + zz[1:]) / 2; keep = ~cut(ca[j.ravel()], cz[i.ravel()]); F = F[keep]
    me = mesh_np(name, V, F, [mat], uv, None if dark is None else np.array([dark(z) for z in Z_.ravel()]))
    o = bpy.data.objects.new(name, me); C[target].objects.link(o); return o


def lathe(name, prof, mat, n=160, tile=1.0, target='shell', smooth=True):
    """a moulding turned round the axis. prof: (radius, z) from top to bottom on the visible side"""
    P_ = np.array(prof, float); a = np.linspace(0, 2 * np.pi, n + 1); k = len(P_)
    V = np.c_[np.outer(P_[:, 0], np.cos(a)).ravel(), np.outer(P_[:, 0], np.sin(a)).ravel(), np.repeat(P_[:, 1], n + 1)]
    s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(P_, axis=0).T))]; ref = P_[:, 0].mean(); turns = max(1, round(2 * np.pi * ref / tile))
    uv = np.c_[np.repeat(s_ / tile, n + 1), np.tile(a / (2 * np.pi) * turns, k)]           # grain runs round the ring
    i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij'); q = (i * (n + 1) + j).ravel(); F = np.c_[q, q + n + 1, q + n + 2, q + 1]
    o = bpy.data.objects.new(name, mesh_np(name, V, F, [mat], uv, smooth=smooth)); C[target].objects.link(o); return o


def box_mesh(name, w, d, h, mat, grain='z', bev=0.004, seed=0, wob=0.0015, tile=1.2, nseg=6):
    """a sawn timber: bevelled, slightly uneven, grain along its length. centred in x and y, z from 0 to h"""
    r = random.Random(seed)
    b = bev; prof = [(-w / 2 + b, -d / 2), (w / 2 - b, -d / 2), (w / 2, -d / 2 + b), (w / 2, d / 2 - b), (w / 2 - b, d / 2), (-w / 2 + b, d / 2), (-w / 2, d / 2 - b), (-w / 2, -d / 2 + b)]
    k = len(prof); V = []; F = []; UV = []; per = [0]
    for i in range(k): p, q = prof[i], prof[(i + 1) % k]; per.append(per[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    ou, ov = r.uniform(0, 9), r.uniform(0, 9)
    for j in range(nseg + 1):
        z = h * j / nseg; dx, dy = r.uniform(-wob, wob), r.uniform(-wob, wob); s = 1 if 0 < j < nseg else (1 - b / max(w, d))
        for x, y in prof: V.append((x * s + dx, y * s + dy, z))
    Fuv = []
    for j in range(nseg):
        for i in range(k):
            a, c = j * k + i, j * k + (i + 1) % k; F.append((a, c, c + k, a + k)); u0, u1 = per[i] / tile + ou, per[i + 1] / tile + ou; v0, v1 = h * j / nseg / tile + ov, h * (j + 1) / nseg / tile + ov
            Fuv += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)] if grain == 'z' else [(v0, u0), (v0, u1), (v1, u1), (v1, u0)]
    for z0, st in ((0, 0), (nseg * k, 1)):   # end caps as quads
        idx = [st * nseg * k + i for i in range(k)]
        for q in ((0, 1, 2, 7), (7, 2, 3, 6), (6, 3, 4, 5)):
            f = [idx[i] for i in q]; F.append(tuple(f if st else f[::-1])); Fuv += [(prof[i][0] / tile + ou, prof[i][1] / tile + ov) for i in (q if st else q[::-1])]
    return mesh_np(name, V, F, [mat], Fuv, smooth=False)


MAT = dict(
    earth=tex_mat('DIR_earth', 'excavated_soil_wall', tint=(.42, .38, .34), sat=0.75, bump=1.3),
    mud=tex_mat('DIR_mud', 'brown_mud_02', tint=(.5, .46, .42), sat=0.8, bump=1.2),
    plaster=tex_mat('DIR_plaster', 'damaged_plaster', tint=(.60, .54, .45), bump=1.2, dark='Col'),
    brick=tex_mat('DIR_brick', 'medieval_red_brick', tint=(.45, .42, .40), sat=0.7, bump=1.3),
    stone=tex_mat('DIR_stone', 'rock_wall_08', tint=(.55, .52, .48), sat=0.8, bump=1.4),
    rough=tex_mat('DIR_rough', 'rough_plaster_brick', tint=(.5, .46, .4), sat=0.8, bump=1.3),
    beam=tex_mat('DIR_beam', 'medieval_wood', tint=(.55, .47, .40), bump=1.2),
    board=tex_mat('DIR_board', 'dark_wood', tint=(.55, .42, .34), bump=0.8, rough=(0.25, 0.75)),
    deck=tex_mat('DIR_deck', 'european_walnut_veneer_05', tint=(.42, .30, .22), bump=0.7, rough=(0.3, 0.7)),
)


def build_shell():
    S = SHAPE
    tube('sh_earth', np.arange(-4.6, -9.2, -0.045), lambda z: 1.68 + 0.13, MAT['earth'], 0.055, 3, 260, 2.0)
    if S == 'narrow':
        tube('sh_brick', np.arange(-9.0, -40.4, -0.09), lambda z: 1.78 + 0.05, MAT['brick'], 0.018, 5, 120, 2.0)
    else:
        tube('sh_plaster', np.arange(-9.0, Z_PAN1 - 0.35, -0.06), lambda z: 1.80, MAT['plaster'], 0.02, 4, 160, 1.85, dark=lambda z: 0.9)
        # the collar she drops out of, then the vault of the library
        zc = Z_PAN1 - 0.35
        lathe('sh_collar', [(1.84, zc + 0.12), (1.455, zc + 0.115), (1.44, zc + 0.10), (1.436, zc + 0.02), (1.44, zc + 0.0), (1.452, zc - 0.008), (1.452, zc - 0.03), (1.47, zc - 0.045), (1.50, zc - 0.05), (1.52, zc - 0.07), (1.527, zc - 0.10), (1.545, zc - 0.13), (1.60, zc - 0.15), (1.64, zc - 0.155), (1.65, zc - 0.17), (1.66, zc - 0.21), (1.72, zc - 0.235), (1.90, zc - 0.245), (2.03, zc - 0.25)], MAT['deck'], 192, 1.0)
        th = np.linspace(0, 1, 60); z0, z1, r0, r1 = zc - 0.25, LIB_TOP[0] + 0.06, 2.02, LIB_R[0] + 0.12
        zs = z0 + (z1 - z0) * (1 - np.cos(th * np.pi / 2)); rs = r0 + (r1 - r0) * np.sin(th * np.pi / 2)
        order = np.argsort(zs)
        tube('sh_vault', zs, lambda z: float(np.interp(z, zs[order], rs[order])), MAT['rough'], 0.02, 6, 240, 1.5)
        for k in range(12):   # timber ribs
            a = k * math.pi / 6 + 0.13; pts = [(r + 0.0, z) for r, z in zip(rs[2:], zs[2:])]
            for p, q in zip(pts[:-1:4], pts[4::4]):
                L_ = math.hypot(q[0] - p[0], q[1] - p[1]); me = box_mesh('rib', 0.16, 0.13, L_ + 0.02, MAT['beam'], seed=k)
                o = bpy.data.objects.new('rib', me); an = math.atan2(q[0] - p[0], q[1] - p[1])
                o.matrix_world = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((p[0] - 0.05, 0, p[1])) @ Matrix.Rotation(an, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'Z'); C['shell'].objects.link(o)
        for k in range(NR):    # wall behind each ring of bookcases, seen only through gaps
            zt = LIB_TOP[k]; R = LIB_R[k]
            tube(f'sh_lib{k}', [zt - 0.012, zt - RINGH], lambda z: R + 0.06, MAT['board'], 0.0, 1, 96, 1.4)
    tube('sh_clk', np.arange(Z_CLK0 + 0.02, Z_CLK1 - 0.02, -0.12), lambda z: R_CLK + 0.10, MAT['board'], 0.004, 7, 120, 1.4)
    tube('sh_stone', np.arange(Z_CLK1 + 0.05, ZF + 2.42, -0.05), lambda z: 1.72 + 0.10, MAT['stone'], 0.07, 8, 220, 1.8)
    zl = np.array([Z_CLK1 + 0.12, Z_CLK1 + 0.04, Z_CLK1 - 0.04, Z_CLK1 - 0.10]); tube('sh_ledge', zl, lambda z: float(np.interp(z, zl[::-1], [1.80, 1.70, 1.70, 2.2])), MAT['deck'], 0, 1, 96, 1.0)


# ---------------------------------------------------------------- furniture on the wall
def wall_mw(a, R, z, tilt=0.0, roll=0.0, yaw=0.0):
    """back of the piece on radius R at azimuth a, front to the axis"""
    p = Vector((math.cos(a) * R, math.sin(a) * R, z))
    return Matrix.Translation(p) @ Matrix.Rotation(a - math.pi / 2 + yaw, 4, 'Z') @ Matrix.Rotation(roll, 4, 'Y') @ Matrix.Rotation(tilt, 4, 'X')


ROWS = {'S': [], 'M': [], 'L': []}
for k_, m_ in sorted(META.items()):
    if k_.startswith('BK_row'):
        h_ = m_.get('h', 0.25); ROWS['S' if h_ < 0.205 else ('M' if h_ < 0.265 else 'L')].append(k_)
PROWS = [k for k in sorted(META) if k.startswith('PRP_row')]
SMALL_P = ['PRP_crock_large', 'PRP_jar_tall', 'PRP_jug_cream', 'PRP_jug_brown', 'PRP_teapot', 'PRP_kettle_copper', 'PRP_bottle_green', 'PRP_bottle_squat', 'PRP_basket', 'PRP_tin_tea', 'PRP_mortar', 'PRP_plate_stand', 'PRP_eggs', 'PRP_balance', 'PRP_spoons', 'PRP_candle_box']
CURIO = ['PRP_globe_celestial', 'PRP_hourglass', 'PRP_telescope', 'PRP_quill_inkwell', 'PRP_snuffbox', 'PRP_medicine_bottle', 'PRP_magnifier', 'BK_stack_01', 'BK_stack_02', 'BK_stack_03', 'BK_stack_04', 'PRP_compass']
last = {}


def pick(r, pool, tagname, mem=5):
    """random choice that avoids recent repeats"""
    L = last.setdefault(tagname, []); c = [p for p in pool if p not in L] or pool; p = r.choice(c); L.append(p)
    if len(L) > mem: L.pop(0)
    return p


def width(n):
    m = META.get(n, {}); return m.get('w') or 0.3


def height(n):
    m = META.get(n, {}); return m.get('h') or 0.25


def fill(name, mw, r, what, target, sparse=0.0):
    """books or crockery on every usable surface of a piece"""
    for s in META.get(name, {}).get('shelves', []):
        x, x1 = s['x0'] + 0.008, s['x1'] - 0.008; ch = s['clear_h'] - 0.012; dep = s['y_back'] - s['y_front']
        if r.random() < sparse: continue
        guard = 0
        while x1 - x > 0.10 and guard < 12:
            guard += 1; room = x1 - x
            if what == 'books' and not (r.random() < 0.055 and room < 0.5):
                cl = [c for c in ('L', 'M', 'S') if ch > {'L': 0.352, 'M': 0.262, 'S': 0.202}[c]]
                if not cl: break
                c = cl[0] if (len(cl) == 1 or r.random() < 0.72) else r.choice(cl); pool = [p for p in ROWS[c] if width(p) <= room + 0.004 and height(p) < ch]
                if not pool:
                    pool = [p for q in cl for p in ROWS[q] if width(p) <= room + 0.004 and height(p) < ch]
                    if not pool: break
                big = [p for p in pool if width(p) > 0.5 * room] or pool; n = pick(r, big, 'row' + c, 6)
            elif what == 'books':
                pool = [p for p in CURIO if width(p) <= room and height(p) < ch]
                if not pool: break
                n = pick(r, pool, 'cur', 4)
            else:
                pool = [p for p in PROWS if width(p) <= room and height(p) < ch]
                if not pool or r.random() < 0.28:
                    pool = [p for p in SMALL_P if width(p) <= room and height(p) < ch]
                    if not pool: break
                    n = pick(r, pool, 'sm', 6)
                else: n = pick(r, pool, 'prow', 7)
            lo, hi = bbox(n); w = hi.x - lo.x; d = hi.y - lo.y
            if w > room + 0.01: break
            yf = s['y_front'] + (r.uniform(0.012, 0.045) if what == 'books' else r.uniform(0.01, 0.03)); y = min(yf - lo.y, s['y_back'] - hi.y)
            place(n, mw @ Matrix.Translation((x - lo.x, y, s['z'] - min(0, lo.z) + 0.0005)), target)
            x += w + (r.uniform(0.0, 0.02) if what == 'books' else r.uniform(0.01, 0.06))
            if r.random() < 0.10: x += r.uniform(0.03, 0.12)


# her arms decide where the marmalade shelf and the cupboard stand
JAR_TAKE = Vector((-0.10, -0.455, -0.205)); JAR_PUT = Vector((0.075, -0.445, -0.215))     # her body frame: faces -Y, right hand at -X
JAR_N = dict(closed=.8, lift_off=1.0, set_down=4.5, released=4.92, jar_still=[[0, .97], [4.5, 5.7]])
try:
    hj = json.load(open(kit.A + '/hands.json'))
    for it in hj:
        for ac in it.get('actions', []):
            if 'notes' in ac and 'shelf1_jar' in ac['notes']: JAR_N.update(ac['notes']); JAR_TAKE = Vector(ac['notes']['shelf1_jar']); JAR_PUT = Vector(ac['notes']['shelf2_jar'])
except Exception as e: print('hands.json', e)
T_JAR = B['jar_reach']                                                                    # the clip starts here
F_TAKE, F_PUT = f_(T_JAR + (JAR_N['closed'] + JAR_N['lift_off']) / 2), f_(T_JAR + (JAR_N['set_down'] + JAR_N['released']) / 2)
HOLD = [(F_TAKE, f_(T_JAR + JAR_N['closed'] - .18), f_(T_JAR + JAR_N['lift_off'] + .02), 34, 26), (F_PUT, f_(T_JAR + JAR_N['set_down'] - .03), f_(T_JAR + JAR_N['released'] + .03), 26, 17)]   # reference frame, hold from, hold to, ease in, ease out


def body_mw(i, with_lean=True):
    m = Matrix.Translation(Vector(EYE[i])) @ rz(180 - BODY[i])
    return m @ Matrix.Rotation(math.radians(LEAN[i]), 4, 'X') if with_lean else m


SPECIAL = []   # (azimuth, half angle, z0, z1) kept clear


def special(name, i, jar, shelf, front=None):
    s = META[name]['shelves'][shelf]; p = body_mw(i) @ jar; a = math.atan2(p.y, p.x); y = (s['y_front'] + s['y_back']) / 2 - 0.035 if front is None else s['y_front'] + front
    base = Matrix.Translation(p) @ Matrix.Rotation(a - math.pi / 2, 4, 'Z') @ Matrix.Translation((-(s['x0'] + s['x1']) / 2 * 0 - 0.05, -y, -s['z'])); o = base.translation
    print('SPECIAL', name, 'azimuth %.1f' % math.degrees(a), 'radius %.2f' % math.hypot(o.x, o.y), 'z %.2f' % o.z)
    h = META[name]['h']; SPECIAL.append((a, math.atan(META[name]['w'] / 2 / 1.5) * 0.98, o.z - 0.02, o.z + h + 0.02)); return base


def blocked(a, half, z0, z1):
    for b, hb, q0, q1 in SPECIAL:
        d = abs((a - b + math.pi) % (2 * math.pi) - math.pi)
        if d < half + hb - 0.03 and z0 < q1 and z1 > q0: return q0
    return None


def fit_mw(name, a, R, z, ncol, **k):
    """a flat piece in a round wall: squeezed a little where its front corners would run into the neighbour"""
    m = META[name]; room = 2 * (R - m['d'] * 0.92) * math.tan(math.pi / ncol) * 0.995; sx = min(1.0, room / m['w'])
    return wall_mw(a, R, z, **k) @ Matrix.Diagonal((max(sx, 0.86), 1, 1, 1))


def open_door(name, door, deg):
    """the same cupboard with its door swung further back, out of the way of her arm"""
    v = name + '_open'
    if v not in kit.COL:
        c = bpy.data.collections.new(v)
        for o in kit.col(name).all_objects:
            n = bpy.data.objects.new(o.name + '_open', o.data); c.objects.link(n); m = kit.local_matrix(o)
            if o.name == door:
                w = np.array([(m @ q.co)[:] for q in o.data.vertices]); near = w[w[:, 1] > w[:, 1].max() - 0.004].mean(0); piv = Matrix.Translation((float(near[0]), float(near[1]), 0)); m = piv @ rz(deg) @ piv.inverted() @ m; print('DOOR hinge', near.round(3))
            n.matrix_world = m
        kit.COL[v] = c; META[v] = dict(META[name], name=v)
    return v


def no_plate_bar(name='JNR_pan_dresser'):
    """the dresser without the thin bar in front of its upper shelves: the rows of crockery are deeper than the space behind it and stood right through it"""
    import bmesh
    c = bpy.data.collections.new(name + '_plain'); gone = 0
    for o in kit.col(name).all_objects:
        d = o.data; m = kit.local_matrix(o)
        if o.type == 'MESH':
            d = d.copy(); bm = bmesh.new(); bm.from_mesh(d); k = []
            for v in bm.verts:
                q = m @ v.co
                if abs(q.x) < .56295 and -.1415 < q.y < -.1265 and any(z + .0985 < q.z < z + .1175 for z in (.40, .755)): k.append(v)
            gone += len(k); bmesh.ops.delete(bm, geom=k, context='VERTS'); bm.to_mesh(d); bm.free()
        n = bpy.data.objects.new(o.name + '_plain', d); c.objects.link(n); n.matrix_world = m
    kit.COL[name] = c; print('PLATE BAR taken off', gone, 'points')


def tree_of(name):
    """all of an asset as one search tree, in its own space"""
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for o in kit.col(name).all_objects:
        if o.type != 'MESH': continue
        m = kit.local_matrix(o); b = len(V); V += [m @ v.co for v in o.data.vertices]; F += [[b + i for i in f.vertices] for f in o.data.polygons]
    return V, F, BVHTree


def touching(a, ma, b, mb):
    V, F, T = tree_of(a); W, G, _ = tree_of(b); return bool(T.FromPolygons([ma @ v for v in V], F).overlap(T.FromPolygons([mb @ v for v in W], G)))


def build_pantry():
    r = random.Random(41); T = C['pantry']; no_plate_bar()
    global MW_TAKE, MW_PUT; MW_TAKE = special('JNR_pan_shelf_b', F_TAKE, JAR_TAKE, 1, 0.058); place('JNR_pan_shelf_b', MW_TAKE, T)
    MW_PUT = special('JNR_pan_cupboard_b', F_PUT, JAR_PUT, 2); place(open_door('JNR_pan_cupboard_b', 'JNR_pan_cupboard_b__door_r', 36), MW_PUT, T)
    s = META['JNR_pan_shelf_b']['shelves']
    lo, hi = bbox('PRP_row_08'); ra = MW_TAKE @ Matrix.Translation((s[0]['x0'] - lo.x + 0.012, -0.12, s[0]['z'])); place('PRP_row_08', ra, T)
    for dx in np.arange(0, .08, .004):      # the second row as close to the first as it goes without touching
        rb = MW_TAKE @ Matrix.Translation((0.285 + float(dx), -0.108, s[0]['z']))
        if not touching('PRP_row_04', rb, 'PRP_row_08', ra): break
    place('PRP_row_04', rb, T); print('ROWS side by side, second at', round(0.285 + float(dx), 3))
    for n, x, y in (('PRP_jug_cream', -0.44, -0.12), ('PRP_jar_squat', -0.28, -0.10), ('PRP_preserve_a', 0.21, -0.09), ('PRP_preserve_b', 0.33, -0.12), ('PRP_bottle_small', 0.43, -0.10)):
        place(n, MW_TAKE @ Matrix.Translation((x, y, s[1]['z'])), T)
    c = META['JNR_pan_cupboard_b']['shelves']
    for n, x, y, k in (('PRP_plate_a', -0.15, -0.14, 1), ('PRP_bowl_blue', 0.12, -0.13, 1), ('PRP_tin_round', -0.2, -0.12, 2), ('PRP_crock_small', 0.24, -0.09, 2), ('PRP_jug_brown', -0.12, -0.14, 3), ('PRP_tin_green', 0.13, -0.13, 3), ('PRP_basket', 0.05, -0.15, 0)):
        if k < len(c): place(n, MW_PUT @ Matrix.Translation((x, y, c[k]['z'])), T)
    a_take, a_put = SPECIAL[0][0], SPECIAL[1][0]; z_take, z_put = SPECIAL[0][2] + 0.02, SPECIAL[1][2] + 0.02
    # what hangs behind the jar while she reads it: a map on two pegs
    place('BK_map_01', wall_mw(a_take - math.radians(6), 1.66, z_take - 0.10, tilt=-0.02, roll=0.018), T); SPECIAL.append((a_take - math.radians(6), 0.30, z_take - 1.06, z_take + 0.0))
    m_ = META['JNR_pan_dresser']; zr = z_take + META['JNR_pan_shelf_b']['h'] + 0.05; mw = wall_mw(a_take, 1.655, zr, roll=0.006); place('JNR_pan_dresser', mw, T); fill('JNR_pan_dresser', mw, r, 'pots', T); SPECIAL.append((a_take, 0.36, zr - 0.05, zr + m_['h'] + 0.27))
    ncol = 8; off = a_take; pool = ['JNR_pan_shelf_a', 'JNR_pan_shelf_b', 'JNR_pan_shelf_c', 'JNR_pan_dresser', 'JNR_pan_cupboard_a', 'JNR_pan_drawers', 'JNR_pan_safe', 'JNR_pan_dresser', 'JNR_pan_shelf_a', 'JNR_pan_shelf_c']
    pics = [k for k in sorted(META) if k.startswith(('BK_frame', 'BK_map'))]; half = math.pi / ncol; LAMPZ = []
    for c_ in range(ncol):
        a = off + c_ * 2 * half; front = min(abs((c_ - q + ncol / 2) % ncol - ncol / 2) for q in (0, 1)) < 1     # the two columns she looks at first
        # a post on every column edge, three lengths, scarfed one on the other, standing on the ring
        for j in range(3):
            me = box_mesh('post', 0.10, 0.085, 3.0, MAT['beam'], seed=c_ * 3 + j, nseg=14, wob=0.004); o = bpy.data.objects.new('post', me); aa = a + half
            o.matrix_world = wall_mw(aa, 1.645, Z_PAN1 - 0.24 + 2.95 * (2 - j), roll=r.uniform(-.008, .008)); T.objects.link(o)
        z = Z_PAN0 - (r.uniform(0.0, 0.35) if front else r.uniform(0.2, 1.1))
        while z > Z_PAN1 + 0.25:
            deep = min(1, max(0, (Z_PAN0 - z) / 2.4))
            if r.random() > (0.8 if front else 0.45) + 0.7 * deep: z -= r.uniform(0.25, 0.6); continue
            if r.random() < 0.13 and deep > 0.3:     # a picture on its peg
                p = pick(r, pics, 'pic', 6); lo, hi = bbox(p); hh = hi.z - lo.z
                if blocked(a, half * 0.75, z - hh - 0.12, z) is None:
                    place(p, wall_mw(a + r.uniform(-.05, .05), 1.655, z - 0.08 - hi.z, tilt=-0.03, roll=r.uniform(-.05, .05)), T); z -= hh + 0.16; continue
            n = pick(r, pool, 'pan', 3); h = META[n]['h']; surf = [s_ for s_ in META[n]['shelves'] if abs(s_['z'] - h) < 0.06]; clear = r.uniform(0.27, 0.38) if surf else r.uniform(0.03, 0.09)
            z0 = z - clear - h; q = blocked(a, half * 0.9, z0, z)
            if q is not None:      # something special stands below: take the tallest piece that still fits above it
                top_ = max(q1 for b_, hb, q0, q1 in SPECIAL if q0 == q); gap = z - top_; fit = sorted([p_ for p_ in sorted(set(pool)) if META[p_]['h'] + (0.27 if any(abs(s_['z'] - META[p_]['h']) < 0.06 for s_ in META[p_]['shelves']) else 0.03) < gap], key=lambda p_: -META[p_]['h'])
                if fit and top_ < z:
                    n = fit[0]; h = META[n]['h']; z0 = top_ + 0.02; mw = fit_mw(n, a, 1.65, z0, ncol, roll=r.gauss(0, 0.008)); place(n, mw, T); fill(n, mw, r, 'pots', T, 0.03)
                z = q - 0.02; continue
            if z0 < Z_PAN1 - 0.15: break
            crook = 1.0 if deep > 0.75 else 2.2
            mw = fit_mw(n, a, 1.66 - r.uniform(0.0, 0.04), z0, ncol, roll=r.gauss(0, 0.008) * crook, tilt=r.gauss(0, 0.004) * crook, yaw=r.gauss(0, 0.012))
            place(n, mw, T); fill(n, mw, r, 'pots', T, 0.03); z = z0 - r.uniform(0.02, 0.08)
    # oil lamps screwed to the posts keep the pantry alive; brighter near what she looks at
    for c_, z in ((0, -6.55), (2, -6.9), (7, -7.6), (1, -8.0), (4, -7.9), (0, -9.15), (6, -9.3), (3, -9.9), (7, -10.35), (1, -11.0), (5, -11.2), (6, -12.2), (2, -12.4), (0, -12.75), (4, -13.0)):
        aa = off + c_ * 2 * half + half
        if any(abs((aa - b_ + math.pi) % (2 * math.pi) - math.pi) < hb and q0 < z + 0.17 and z - 0.3 < q1 for b_, hb, q0, q1 in SPECIAL): z -= 1.38
        place('LAMPV_bracket', wall_mw(aa, 1.60, z), C['lamps'])


def pack_ring(r, R, pool, gap=0.004):
    """flat pieces round a circle: fronts touch, the slack is shared"""
    da = lambda n: 2 * math.atan((META[n]['w'] / 2 + gap) / (R - META[n]['d']))
    best = None
    for _ in range(60):
        L = []; tot = 0
        while True:
            n = r.choice(pool)
            if tot + da(n) > 2 * math.pi:
                c = [p for p in sorted(set(pool)) if tot + da(p) <= 2 * math.pi]
                if not c: break
                n = r.choice(c)
            L.append(n); tot += da(n)
        s = 2 * math.pi - tot
        if best is None or s < best[0]: best = (s, L)
    s, L = best; out = []; a = 0
    for n in L: out.append((n, a + da(n) / 2)); a += da(n) + s / len(L)
    return out


LIBL = kit.A + '/library_layout.json'      # the library exactly as it stands in the preview film (freeze_library.py); delete the file to have a new one dealt


def rail_ring(r_in, zt, T):
    """a low brass rail along the edge of a walkway: straight tubes that meet at their ends in a ball, on short posts that stand on the boards"""
    rt = r_in + 0.105; nr = int(2 * math.pi * (r_in + 0.05) / 1.215); h = math.pi / nr; sx = 2 * rt * math.tan(h) / 1.2; ball = bpy.data.meshes.get('railball')
    if not ball:
        import bmesh
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=0.0215); ball = bpy.data.meshes.new('railball'); bm.to_mesh(ball); bm.free()
        for f in ball.polygons: f.use_smooth = True
        ball.materials.append(next(o for o in kit.col('JNR_lib_rail').all_objects if o.type == 'MESH').data.materials[0])
    for q in range(nr):
        a = 2 * h * q; d = Vector((math.cos(a), math.sin(a), 0))
        place('JNR_lib_rail', Matrix.Translation(d * (rt + 0.06) + Vector((0, 0, zt))) @ Matrix.Rotation(a + math.pi / 2, 4, 'Z') @ Matrix.Rotation(-math.pi / 2, 4, 'X') @ Matrix.Diagonal((sx, 1, 1, 1)), T)
        o = bpy.data.objects.new('railball', ball); o.matrix_world = Matrix.Translation((rt / math.cos(h) * math.cos(a + h), rt / math.cos(h) * math.sin(a + h), zt + 0.075)) @ Matrix.Rotation(a + h, 4, 'Z'); T.objects.link(o)


def build_library():
    fz = json.load(open(LIBL)) if os.path.exists(LIBL) else None
    if fz:
        E = [(place(n, Matrix((m[0:4], m[4:8], m[8:12], m[12:16])), C[c]), nm) for n, c, m, nm in fz['pieces'] if n != 'JNR_lib_rail']
        for i, (e, nm) in enumerate(E): e.name = f'lib_{i}'      # the colours of a copy come from its name: every piece gets exactly the name it has in the list
        for e, nm in E:
            e.name = nm
            if e.name != nm: print('LIBRARY name', e.name, 'was', nm)
        print('LIBRARY', len(fz['pieces']), 'pieces as in', fz['from'])
    r = random.Random(77); T = C['library']; pool = ['JNR_lib_bay_a'] * 4 + ['JNR_lib_bay_b'] * 3 + ['JNR_lib_bay_c'] * 3 + ['JNR_lib_glazed', 'JNR_lib_arch']
    for k in range(NR):
        R = LIB_R[k]; zt = LIB_TOP[k]; off = r.uniform(0, 6.28); ring = [] if fz else pack_ring(r, R, pool)
        for n, a in ring:
            mw = wall_mw(a + off, R, zt - 0.085 - META[n]['h'] - 0.03); place(n, mw, T); fill(n, mw, r, 'books' if n != 'JNR_lib_arch' else 'pots' if False else 'books', T, 0.02)
        # the walkway on top of this ring's cases, in front of the ring above
        r_in = R - 0.385; r_out = (LIB_R[k - 1] - 0.30) if k else R + 0.10; nb = int(2 * math.pi * r_in / 0.62); ths = 0.045
        V = []; F = []; UV = []
        for q in range(nb):
            a0, a1 = 2 * math.pi * (q + 0.004) / nb, 2 * math.pi * (q + 0.996) / nb; z0 = zt + r.uniform(-0.002, 0.002); u, v = r.uniform(0, 9), r.uniform(0, 9); ns = 4
            if fz: z0, w_, v = fz['planks'][str(k)][q]; u = w_ - r_in * a0
            for j in range(ns):
                b0, b1 = a0 + (a1 - a0) * j / ns, a0 + (a1 - a0) * (j + 1) / ns
                P = [(r_in, b0), (r_in, b1), (r_out, b1), (r_out, b0)]
                t_ = [(p * math.cos(x), p * math.sin(x), z0) for p, x in P]; u_ = [(p * math.cos(x), p * math.sin(x), z0 - ths) for p, x in P]; o = len(V); V += t_ + u_
                F += [(o + 3, o + 2, o + 1, o + 0)[::-1], (o + 4, o + 5, o + 6, o + 7)[::-1], (o + 0, o + 1, o + 5, o + 4)[::-1]]; t = 1.0
                w0, w1 = r_in * b0 / t + u, r_in * b1 / t + u; L_ = (r_out - r_in) / t
                UV += [(v + 0, w0), (v + 0, w1), (v + L_, w1), (v + L_, w0)] + [(v, w0), (v, w1), (v + L_, w1), (v + L_, w0)][::-1] + [(w0, v), (w1, v), (w1, v + ths), (w0, v + ths)][::-1]
        me = mesh_np(f'deck{k}', V, F, [MAT['deck']], UV, smooth=False); o = bpy.data.objects.new(f'deck{k}', me); T.objects.link(o)
        # a rounded nosing on its edge
        n_ = 160; prof = [(0.004, 0.004), (-0.016, 0.006), (-0.026, -0.004), (-0.028, -0.020), (-0.020, -0.034), (-0.010, -0.040), (-0.012, -0.055), (0.004, -0.062)]
        V = [((r_in + p) * math.cos(2 * math.pi * i / n_), (r_in + p) * math.sin(2 * math.pi * i / n_), zt + z) for p, z in prof for i in range(n_)]
        F = [(j * n_ + i, j * n_ + (i + 1) % n_, (j + 1) * n_ + (i + 1) % n_, (j + 1) * n_ + i)[::-1] for j in range(len(prof) - 1) for i in range(n_)]
        uv = [(2 * math.pi * r_in * i / n_, j * 0.02) for j in range(len(prof)) for i in range(n_)]
        o = bpy.data.objects.new(f'nose{k}', mesh_np(f'nose{k}', V, F, [MAT['deck']], uv)); T.objects.link(o)
        if k: rail_ring(r_in, zt, T)
        if fz: continue                                                                   # the rest of this ring came out of the list
        # the carved front of the walkway, just below its nosing
        ne = round(2 * math.pi * r_in / 0.30)
        for q in range(ne): place('JNR_lib_ringedge', wall_mw(2 * math.pi * q / ne, r_in + 0.185, zt - 0.113) @ Matrix.Diagonal((2 * math.pi * r_in / ne / 0.30, 1, 1, 1)), T)
        if k:
            # things left on the walkway, and lamps that light the books
            for q in range(int(7 * R / 4)):
                a = r.uniform(0, 6.28); n = pick(r, ['BK_stack_01', 'BK_stack_02', 'BK_stack_03', 'BK_stack_04', 'PRP_globe', 'PRP_globe_celestial', 'PRP_birdcage', 'BK_stack_01', 'PRP_hourglass'], 'deck', 3)
                place(n, wall_mw(a, r_in + r.uniform(0.17, 0.26), zt, yaw=r.uniform(-1, 1)), T)
            for q in range(max(3, int(R * 0.85))):
                a = (q + r.uniform(-.25, .25)) * 2 * math.pi / max(3, int(R * 0.85)) + k; place('LAMPV_moderator' if q % 3 == 0 else 'LAMPV_table', wall_mw(a, r_in + 0.15, zt, yaw=r.uniform(-3, 3)), C['lamps'])
        if k in (1, 3, 4):
            a = r.uniform(0, 6.28); place('JNR_lib_ladder', wall_mw(a, R - 0.40, zt - RINGH + 0.03, tilt=-0.10), T)


CLOCK_MOVES = []   # (kind, object, params)


def add_clock(name, mw, r, T, big=False):
    root, P = local_copy(name, T, f'_{len(CLOCK_MOVES):03d}'); root.matrix_world = mw; hr = r.uniform(0, 12)
    CLOCK_MOVES.append((name, P, hr, r.uniform(0, 1), r.uniform(0.92, 1.08))); return root, P


def build_clocks():
    r = random.Random(5); T = C['clocks']; H = 2.6
    W = {'N': 0.75, 'P': 1.0}; Rb = R_CLK - 0.14
    S_ = lambda k: Matrix.Diagonal((k, k, k, 1))
    def shelf(f, x, z, names):
        """an oak shelf with small clocks on it"""
        place('JNR_oak_shelf', f(x, z - 0.371), T)
        for n, dx, k in names: add_clock(n, f(x + dx, z) @ Matrix.Translation((0, -0.135, 0)) @ Matrix.Rotation(r.gauss(0, .06), 4, 'Z') @ S_(k), r, T)
    def L0(f): add_clock('CLK_tavern', f(-0.04, -0.30), r, T); add_clock('CLK_english_dial', f(0.34, -1.52) @ S_(.62), r, T); shelf(f, 0, -2.10, [('CLK_bracket', -0.30, 1), ('CLK_carriage', -0.03, 1.1), ('CLK_skeleton', 0.27, 1)])
    def L1(f): add_clock('CLK_regulator', f(-0.26, -0.24), r, T); add_clock('CLK_regulator', f(0.212, -0.36), r, T); add_clock('CLK_english_dial', f(0.022, -1.86) @ S_(1.04), r, T); add_clock('CLK_lantern', f(-0.378, -1.66), r, T); add_clock('CLK_carriage', f(0.36, -2.2) @ Matrix.Translation((0, -0.1, 0)), r, T); place('JNR_oak_bracket', f(0.36, -2.2 - 0.36), T)
    def L2(f): add_clock('CLK_english_dial', f(-0.24, -0.30) @ S_(1.05), r, T); add_clock('CLK_painted_wall', f(0.27, -0.26), r, T); add_clock('CLK_lantern', f(-0.36, -0.92), r, T); add_clock('CLK_regulator', f(-0.02, -0.92), r, T); add_clock('CLK_english_dial', f(0.33, -1.44) @ S_(.72), r, T); add_clock('CLK_painted_wall', f(-0.32, -1.78) @ S_(.8), r, T); add_clock('CLK_english_dial', f(0.24, -2.08) @ S_(1.0), r, T)
    def L3(f): add_clock('CLK_painted_wall', f(-0.31, -0.22), r, T); add_clock('CLK_english_dial', f(0.16, -0.40) @ S_(1.3), r, T); add_clock('CLK_lantern', f(0.36, -0.98), r, T); add_clock('CLK_english_dial', f(-0.06, -1.10) @ S_(.66), r, T); shelf(f, -0.0, -1.98, [('CLK_skeleton', -0.33, 1), ('CLK_bracket', -0.02, 1.08), ('CLK_carriage', 0.30, 1.15)])
    def L4(f): shelf(f, 0, -0.62, [('CLK_bracket', -0.31, 1.05), ('CLK_skeleton', 0.02, .95), ('CLK_bracket', 0.33, .92)]); add_clock('CLK_regulator', f(-0.262, -1.12), r, T); add_clock('CLK_english_dial', f(0.158, -1.42) @ S_(1.15), r, T); add_clock('CLK_lantern', f(0.438, -1.82), r, T); add_clock('CLK_english_dial', f(0.115, -2.12) @ S_(.8), r, T)
    def L5(f): add_clock('CLK_hooded_wall', f(-0.27, -0.20), r, T); add_clock('CLK_english_dial', f(0.20, -0.34) @ S_(1.18), r, T); add_clock('CLK_painted_wall', f(0.30, -0.92) @ S_(1.05), r, T); add_clock('CLK_english_dial', f(-0.02, -1.36) @ S_(.6), r, T); add_clock('CLK_regulator', f(-0.02, -1.0 - 0.72) @ S_(.55), r, T); add_clock('CLK_tavern', f(0.24, -1.88) @ S_(.42), r, T); add_clock('CLK_english_dial', f(-0.30, -2.02) @ S_(1.1), r, T)
    lay = [L1, L3, L5, L4, L2, L0]; nl = 0
    for lev in range(5):
        zt = Z_CLK0 - H * lev; seq = []; tot = 0
        for ch in 'PNPPNPNPPNPNPPN':
            da = 2 * math.atan((W[ch] / 2 + 0.006) / (R_CLK - (0.35 if ch == 'N' else 0.30)))
            if tot + da > 2 * math.pi: continue
            seq.append((ch, da)); tot += da
        s = (2 * math.pi - tot) / len(seq); a = 0.4 + lev * 1.13
        for ch, da in seq:
            am = a + da / 2; a += da + s
            if ch == 'N':
                mw = wall_mw(am, R_CLK, zt - 2.47); place('JNR_oak_niche', mw, T); n = pick(r, ['CLK_longcase_walnut', 'CLK_longcase_oak', 'CLK_longcase_ebony'], 'lc', 2)
                lo, hi = bbox(n); add_clock(n, mw @ Matrix.Translation((r.uniform(-.02, .02), -0.05 - hi.y, 0.056)), r, T)
            else:
                for j in range(2): place('JNR_oak_panel_a' if (lev + j) % 2 else 'JNR_oak_panel_b', wall_mw(am, Rb, zt - 1.235 * (j + 1)), T)
                f = lambda x, z, am=am, zt=zt: wall_mw(am, Rb - 0.085, zt) @ Matrix.Translation((x, 0, z))
                lay[nl % 6](f); nl += 1
                if nl % 2: place('LAMPV_bracket', f(0.485, -1.10), C['lamps'])
    # the pocket of time: every pendulum widens and slows as gravity goes, then hangs where it is
    t = tl.T; g = np.interp(t, [0, 24.0, 28.5, 30.2, 33.0, 33.05, 40], [1, 1, .22, .0, .0, 1, 1]); g = np.maximum(g, 0)
    rate = np.sqrt(g); ph = np.cumsum(rate) / FPS
    hand = np.interp(t, [0, 23.0, 27, 30.2, 33.05, 40], [1, 1, .5, 0, 0, 0]); hc = np.cumsum(hand) / FPS
    step = 6; ffr = np.arange(f_(19.5), f_(34.6), 1)
    # period in seconds, swing in degrees, how much wider the case lets it go when weight leaves
    PEND = dict(CLK_lantern=(1.05, 8, 2.2), CLK_regulator=(1.75, 2.8, 1.7), CLK_bracket=(.9, 20, 1.1), CLK_skeleton=(1.0, 6, 1.3), CLK_painted_wall=(1.17, 7, 2.4), CLK_hooded_wall=(2.0, 2.4, 2.6))
    for name, P, hr, p0, sp in CLOCK_MOVES:
        if 'pendulum' in P:
            per, deg, wide = PEND.get(name, (2.0, 2.1, 1.05)); amp = np.radians(deg) * np.interp(t, [0, 24, 30.2, 40], [1, 1, wide, wide]); ang = amp * np.sin(2 * math.pi * (ph / per * sp + p0))
            for o in [P['pendulum']] + ([P['anchor']] if 'anchor' in P else []): key(o, 'rotation_euler', ffr, ang[ffr], 1)      # about plumb: the models stand posed a little to one side
            if 'escape_wheel' in P: o = P['escape_wheel']; key(o, 'rotation_euler', ffr, o.rotation_euler[1] + np.radians(6) * np.floor(ph / per * sp * 2)[ffr], 1)
        # hands run a little fast so the eye catches them moving; seconds tick
        mins = hr * 60 + (hc * 2.2) * (1 if p0 > 0.25 else -1)
        for part, turn in (('hour', mins / 720), ('minute', mins / 60)):
            if part in P: key(P[part], 'rotation_euler', ffr[::step], (turn * 2 * math.pi)[ffr[::step]], 1)
        if 'second' in P:
            sec = np.floor((ph * 1.0 + p0) * 1.0); key(P['second'], 'rotation_euler', ffr, (sec / 60 * 2 * math.pi)[ffr], 1)


# ---------------------------------------------------------------- lamps
def lamp_variant(vname, asset, energy_mul):
    """a local copy of a lamp for the crowd: same look, stronger light"""
    c = bpy.data.collections.new(vname); src = kit.col(asset); mp = {}
    for o in src.all_objects:
        d = o.data
        if o.type == 'LIGHT': d = o.data.copy(); d.energy *= energy_mul
        n = bpy.data.objects.new(o.name + vname, d); mp[o] = n; c.objects.link(n)
        for k in o.keys():
            if k not in ('_RNA_UI', 'cycles'): n[k] = o[k]
        for v in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission'): setattr(n, v, getattr(o, v))
        if o.name.endswith('__glass'): n.visible_shadow = False
        if o.type == 'LIGHT': d.shadow_soft_size = 0.016
    for o, n in mp.items():
        n.rotation_mode = o.rotation_mode
        if o.parent in mp: n.parent = mp[o.parent]; n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        n.matrix_basis = o.matrix_basis.copy()
    kit.COL[vname] = c; META[vname] = dict(META.get(asset, {}), name=vname)


def tumble(seed, amp, sig, base=(0, 0, 0), spin=0.0):
    """slow tilting, as quaternions for every frame"""
    e = np.c_[base[0] + tl.wander(seed, sig, amp), base[1] + tl.wander(seed + 1, sig * 1.1, amp), base[2] + tl.wander(seed + 2, sig * 1.6, amp * 2) + spin * tl.T]
    return np.array([Euler(x).to_quaternion() for x in e])


def body_path(keys, sig=0.55):
    """keys: (t, right, ahead, up) relative to her eyes and heading -> world positions per frame"""
    k = np.array(keys); P = np.c_[tuple(tl.smooth(list(zip(k[:, 0], k[:, i])), sig) for i in (1, 2, 3))]
    h = np.radians(BODY); s, c = np.sin(h), np.cos(h)
    return np.c_[EYE[:, 0] + P[:, 0] * c + P[:, 1] * s, EYE[:, 1] - P[:, 0] * s + P[:, 1] * c, EYE[:, 2] + P[:, 2]]


OBB = None


def boxes(colls, skip=()):
    bpy.context.view_layer.update(); L = []
    def add(o, M): c = np.array([q[:] for q in o.bound_box]); L.append((np.linalg.inv(np.array(M)), c.min(0), c.max(0)))
    for cn in colls:
        for e in list(C[cn].all_objects):
            if e.instance_collection:
                for o in e.instance_collection.all_objects:
                    if o.type == 'MESH' and not o.name.startswith(skip): add(o, e.matrix_world @ kit.local_matrix(o))
            elif e.type == 'MESH': add(e, e.matrix_world)
    return np.array([x[0] for x in L]), np.array([x[1] for x in L]), np.array([x[2] for x in L])


def off_wall(ps, rad, box):
    """how far a ball of this radius has to move towards the middle of the well to be clear of all boxes at every one of these places"""
    Mi, lo, hi = box; best = 0.0
    for p in ps:
        r_ = math.hypot(p[0], p[1]) + 1e-6; d = np.array([-p[0] / r_, -p[1] / r_, 0.0]); t_ = 0.0
        while t_ < r_:
            x = Mi[:, :3, :3] @ (p + d * t_) + Mi[:, :3, 3]; sc_ = np.linalg.norm(Mi[:, :3, :3], axis=2); g_ = np.maximum(0, np.maximum(lo - x, x - hi)) / sc_
            if (np.linalg.norm(g_, axis=1) < rad).any(): t_ += 0.02
            else: break
        best = max(best, t_)
    return best


def keep_clear(pos, asset, a, b, margin=0.045):
    """moves a falling lamp inwards, towards the middle of the well, wherever it would run through shelves, posts, jugs or cupboards"""
    global OBB
    if OBB is None:
        bpy.context.view_layer.update(); L = []
        def add(o, M): c = np.array([q[:] for q in o.bound_box]); L.append((np.linalg.inv(np.array(M)), c.min(0), c.max(0)))
        for e in list(C['pantry'].all_objects) + list(C['lamps'].all_objects):
            if e.instance_collection:
                for o in e.instance_collection.all_objects:
                    if o.type == 'MESH' and not o.name.startswith('BK_map'): add(o, e.matrix_world @ kit.local_matrix(o))
            elif e.type == 'MESH' and e.name.startswith('post'): add(e, e.matrix_world)
        OBB = (np.array([x[0] for x in L]), np.array([x[1] for x in L]), np.array([x[2] for x in L])); print('KEEP CLEAR of', len(L), 'boxes')
    Mi, lo, hi = OBB; bl, bh = bbox(asset); rad = max(-bl.x, bh.x, -bl.y, bh.y) + margin; H = bh.z - bl.z; pts = [(0.10, 1.0), (0.35, 1.0), (0.65, 0.75), (0.95, 0.6)]; pos = pos.copy(); start = pos.copy(); ok = (pos[:, 2] > Z_PAN1 - 0.6) & (pos[:, 2] < -3.0)
    for it in range(7):
        need = np.zeros(N + 1)
        for i in range(a, min(b, N) + 1, 2):
            if not ok[i]: continue
            c = pos[i]; r_ = math.hypot(c[0], c[1]) + 1e-6; d = np.array([-c[0] / r_, -c[1] / r_, 0.0]); t_ = 0.0; dl = Mi[:, :3, :3] @ d
            for _ in range(5):
                more = 0.0
                for h_, k_ in pts:
                    p_ = c + d * t_ + np.array([0, 0, bl.z + h_ * H]); x = (Mi[:, :3, :3] @ p_) + Mi[:, :3, 3]; R_ = rad * k_; ins = np.all((x > lo - R_) & (x < hi + R_), axis=1)
                    if ins.any():
                        with np.errstate(divide='ignore', invalid='ignore'): te = np.where(dl[ins] > 1e-6, (hi[ins] + R_ - x[ins]) / dl[ins], np.where(dl[ins] < -1e-6, (lo[ins] - R_ - x[ins]) / dl[ins], 9.0)).min(1)
                        more = max(more, float(te.max()))
                if more <= 1e-4: break
                t_ += more + 0.004
            need[i] = need[min(i + 1, N)] = min(t_, r_)
        if need.max() < 0.004: break
        w = 14; m = np.array([need[max(0, i - w):i + w + 1].max() for i in range(N + 1)]); m = smooth_arr(m, 6); r_ = np.hypot(pos[:, 0], pos[:, 1])[:, None] + 1e-6; pos[:, :2] -= pos[:, :2] / r_ * m[:, None]
    print('CLEAR', asset, 'rounds', it + 1, 'moved at most %.2f m' % np.linalg.norm(pos - start, axis=1).max(), 'left %.3f' % need.max(), 'nearest to her eye %.2f m' % np.linalg.norm(pos - EYE, axis=1)[a:b].min()); return pos


HERO = {}
GLOW = []          # every light of the film for the haze pass: (positions, watts, colours), one row per frame
WL = np.clip((tl.T - 29.3) / 1.5, 0, 1); WL = WL * WL * (3 - 2 * WL); DROPT = B['drop']
SMOOTH = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def lamp(tag, asset, pos, q, span, seed, energy=1.0, wl=None, power=None, step=1):
    """a lamp of its own: path, flicker, flame shape and light written for every frame of its span"""
    root, P = local_copy(asset, C['lamps'], '_' + tag); t = tl.T; a, b = max(0, span[0]), min(N, span[1]); wl = np.zeros(N + 1) if wl is None else wl; power = np.ones(N + 1) if power is None else power
    fr = np.arange(max(0, a - 1), min(N, b + 1) + 1); key_pose(root, fr, pos[fr], q[fr])
    for o in P.values(): key_hide(o, [(a, b)], N)
    if P.get('glass'): P['glass'].visible_shadow = False
    fl, li = P.get('flame'), P.get('light'); fk = fr[::step]
    if fk[-1] != fr[-1]: fk = np.r_[fk, fr[-1]]
    fli = np.clip(1 + (0.045 * tl.wander(seed + 7, 0.07, 1.0) + 0.05 * tl.wander(seed + 8, 0.35, 1.0)) * (1 - 0.8 * wl), 0.75, 1.25)
    if fl:
        fl.data = fl.data.copy(); sk = fl.data.shape_keys; kb = {k.name: k for k in sk.key_blocks} if sk else {}
        wind = np.interp(t, [0, 20, 22, 29, DROPT, DROPT + 0.3, DROPT + 1], [0.12, 0.25, 0.3, 0.06, 0.05, 0.9, 1.0])
        cur = dict(flicker_a=np.clip(0.5 + 0.45 * tl.wander(seed + 3, 0.09, 1), 0, 1) * (1 - wl), flicker_b=np.clip(0.4 + 0.45 * tl.wander(seed + 4, 0.12, 1), 0, 1) * (1 - wl), stretch=wind * (1 - wl), ball=wl, low=np.clip(1 - power, 0, 1))
        for k, v in cur.items():
            if k in kb: key(sk, f'key_blocks["{k}"].value', fk, v[fk])
        for k, v in (('weightless', wl), ('power', power)):
            if k in fl: key(fl, f'["{k}"]', fk, v[fk])
    if li:
        li.data = li.data.copy(); li.data.shadow_soft_size = 0.016; e = li.data.energy * energy * fli * power * (1 - 0.62 * wl) * tl.come_and_go(tag, a, b); c0 = np.array(li.data.color[:3]); c1 = np.array([0.22, 0.45, 1.0]); cc = c0[None] * (1 - wl[:, None]) + c1[None] * wl[:, None]
        key(li.data, 'energy', fk, e[fk])
        for i in range(3): key(li.data, 'color', fk, cc[fk, i], i)
        off = np.array(META[asset]['light']['at']) if 'light' in META.get(asset, {}) else np.zeros(3); u = q[:, 1:]; w = q[:, :1]; rot = off + 2 * np.cross(u, np.cross(u, off) + w * off)
        vis = np.zeros(N + 1); vis[a:b] = 1; GLOW.append((pos + rot, e * vis, cc))
    return root, P


def hero_lamp(tag, asset, keys, seed, energy=1.0, tilt=0.10, blue_at=0.0, out_at=None, base=(0, 0, 0), spin=0.0, float_spin=0.0, land=None):
    t = tl.T; a, b = f_(keys[0][0]), min(N, f_(keys[-1][0])); q = tumble(seed, tilt, 0.9, base, spin)
    if float_spin:
        w = np.cumsum(np.interp(t, [28.5, 31, 33, 34.5], [0, 1, 1, 2.5])) / FPS * float_spin; ax = Vector((0.5, 0.75, 0.4)).normalized(); q = np.array([(Quaternion(ax, w[i]) @ Quaternion(q[i])) for i in range(N + 1)])
    pos = body_path(keys)
    if tag == 'H1': m_ = 1 - SMOOTH((np.arange(N + 1) - 262) / 34.0); k_ = np.minimum(1, 0.16 / (np.hypot(pos[:, 0], pos[:, 1]) + 1e-6)); pos[:, :2] *= (1 - m_ + m_ * k_)[:, None]
    pos = keep_clear(pos, asset, a, b)
    if land:       # it drops into the leaves beside her, leans there, burns low and goes out as she looks up
        x, y = EYE[f_(35.5), 0] + land[0], EYE[f_(35.5), 1] + land[1]; rest = np.array([x, y, ZF + heap_z(x, y) - 0.030]); qr = np.array(Euler((0.30, 0.24, 0.9)).to_quaternion()); k0, k1 = f_(35.20), f_(35.50); b = N
        for i in range(k0, N + 1):
            u = min(1, (i - k0) / (k1 - k0)); tt = max(0, (i - k1) / FPS); hop = 0.035 * abs(math.sin(tt * 13)) * math.exp(-tt * 9); pos[i] = pos[k0] * (1 - u) + rest * u; pos[i, 2] += hop; w = u * u * (3 - 2 * u); qa = Quaternion(q[k0]); qb = Quaternion(qr); q[i] = qa.slerp(qb if qa.dot(qb) > 0 else -qb, w)[:]
    HERO[tag] = (pos, q)
    wl = SMOOTH((t - 29.3 - blue_at) / 1.2); wl = np.where(t > DROPT + 0.02, np.clip(1 - (t - DROPT) / 0.18, 0, 1) * wl, wl)
    power = None if out_at is None else np.clip(1 - (t - out_at) / 0.10, 0, 1)
    if land:
        power = tl.smooth([(33.2, 1), (33.9, 1.7), (35.2, 1.7), (35.44, 1.5), (35.56, 0.50), (35.68, 0.62), (35.88, 1.15), (36.05, 1.3), (36.55, 1.2), (36.80, 0.90), (36.94, 0.62), (37.06, 0.74), (37.24, 0.42), (37.36, 0.46), (37.60, 0.14), (37.82, 0.0), (40, 0.0)], 0.03)      # sinks slowly: her light hands over to his
        late = SMOOTH((t - 35.5) / 0.4); power = power * (1 + late * 0.16 * tl.wander(771, 0.045, 1.0) + late * 0.10 * tl.wander(772, 0.16, 1.0)); power = np.clip(power, 0, 2.2)
    return lamp(tag, asset, pos, q, (a, b if out_at is None or land else min(b, f_(out_at + 1.2))), seed, energy, wl, power)


# depth if the fall simply ended at the centre: everything that falls obeys this, she included
Z_FREE = EYE[:, 2].copy(); Z_FREE[f_(DROPT):] = EYE[f_(DROPT), 2]; ZC = float(EYE[f_(31.0), 2])


def rain():
    """the slow rain of lights. every lamp falls the way she falls, a few seconds earlier or later, so they all gather where the weight ends"""
    r = random.Random(12); t = tl.T; NL = 46; kinds = ['LMP_table_brass', 'LMP_finger', 'LMP_table_brass', 'LMP_lantern', 'LMP_moderator', 'LMP_finger']
    i16 = f_(16.0); ref = EYE[i16, 2]; box = boxes(['clocks']); nudged = []
    for i in range(NL):
        frac = 0.16 + 0.84 * math.sqrt((i + 0.5) / NL); a0 = i * 2.39996 + r.uniform(-.2, .2); lead = r.uniform(-24, 3.0) if i > 5 else r.uniform(-7, -2.5); stay = i % 2 == 0
        k = int(np.argmin(np.abs(Z_FREE - (ref + lead)))) - i16                          # how many frames ahead of her it falls
        idx = np.clip(np.arange(N + 1) + k, 0, N); z = Z_FREE[idx]; z = np.where(np.arange(N + 1) + k < 0, EYE[0, 2], z)
        near = SMOOTH((ZC + 5.0 - z) / 4.0); dz = r.uniform(-1.5, 1.5); rc = r.uniform(0.95, 1.45); racer = {4: 0, 10: 1, 16: 2, 22: 3, 28: 4}.get(i)
        if racer is not None: dz = -1.25 - 0.42 * racer; rc = (1.05, 0.85, 1.15, 0.95, 1.2)[racer]          # these run ahead of her down the stone shaft and light it
        z = z + dz * near
        Rm = np.interp(-z, [15, 19.4, -LIB_TOP[-1] + RINGH, -Z_CLK0 + 1.5], [2.2, 6.4, 2.4, 1.70]) - 0.55; ra = np.maximum(0.25, frac * Rm); ra = ra * (1 - near) + rc * near; an = a0 + tl.wander(400 + i, 2.5, 0.06)
        x, y = ra * np.cos(an), ra * np.sin(an)
        # nothing comes closer to her than arm's length: it is eased outwards
        for _ in range(3):
            d = np.sqrt((x - EYE[:, 0]) ** 2 + (y - EYE[:, 1]) ** 2 + (z - EYE[:, 2]) ** 2); lim = np.where(t < 23, 1.25, 0.80); push = np.maximum(0, lim - d); push = smooth_arr(push, 18) * 1.25; h = np.hypot(x - EYE[:, 0], y - EYE[:, 1]) + 1e-6
            x = x + (x - EYE[:, 0]) / h * push; y = y + (y - EYE[:, 1]) / h * push
        on = (z < Z_PAN1 - 1.0) & (t > 11.5); on &= (t < 35.25) if stay else (z > Z_CLK0 + 0.3)
        w = np.nonzero(on)[0]
        if len(w) < 30: continue
        a, b = int(w[0]), int(w[-1]) + 1; out = r.uniform(33.1, 35.1) if racer is None else 35.12 - 0.06 * racer; power = tl.wake(f'R{i:02d}', a)
        if stay: power = power * np.clip(1 - (t - out) / 0.10, 0, 1)
        else: power = power * SMOOTH((z - (Z_CLK0 + 0.4)) / 2.2)
        kd = f_(DROPT); fall = np.zeros(N + 1); fall[kd:] = (EYE[kd:, 2] - EYE[kd, 2]) * (r.uniform(0.8, 1.0) if racer is None else 1.0); z = z + fall
        wl = SMOOTH((ZC + 1.6 - Z_FREE[idx]) / 1.45) * SMOOTH((t - r.uniform(28.2, 30.2)) / 1.1) * np.clip(1 - (t - DROPT - 0.24 * (i * 0.61803 % 1)) / 0.09, 0, 1) if stay else None
        mult = np.interp(z, [ZC, Z_CLK0 - 1, LIB_TOP[-1]], [1.0, 1.5, 3.2]); as_ = kinds[i % 6]; sp = np.cumsum(np.interp(t, [28, 31], [0.0, r.uniform(-.35, .35)])) / FPS
        lo_, hi_ = bbox(as_); need = np.zeros(N + 1); zc_ = (lo_.z + hi_.z) / 2; rad_ = 0.5 * float((hi_ - lo_).length) * 0.95 + 0.015
        for j in range(a, b, 3):
            if Z_CLK1 - 0.3 < z[j] < Z_CLK0 + 0.7 and t[j] < DROPT + 0.1 and math.hypot(x[j], y[j]) > 0.8: need[max(0, j - 2):j + 3] = np.maximum(need[max(0, j - 2):j + 3], off_wall([np.array([x[j], y[j], z[j] + zc_])], rad_, box))
        if need.max() > 0: w_ = 16; m_ = smooth_arr(np.array([need[max(0, j - w_):j + w_ + 1].max() for j in range(N + 1)]), 6); h_ = np.maximum(np.hypot(x, y), 1e-6); x = x * np.maximum(0.3, 1 - m_ / h_); y = y * np.maximum(0.3, 1 - m_ / h_); nudged.append((i, round(float(need.max()), 2)))
        k_ = tl.inside(np.hypot(x, y), z); x, y = x * k_, y * k_
        q = tumble(500 + 5 * i, 0.16, 1.3, (0, 0, r.uniform(0, 6))); ax = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); q = np.array([Quaternion(ax, sp[j]) @ Quaternion(q[j]) for j in range(N + 1)])
        if f'R{i:02d}' == tl.REST['tag']:      # it hits the leaves ahead of her and stays there
            k_, b = tl.REST['at'], tl.REST['until']; n_ = N + 1 - k_; u_ = tl.settle(n_); x[k_:], y[k_:] = x[k_], y[k_]; z[k_:] = z[k_] - 0.012 * u_; qa = Quaternion(q[k_]); q[k_:] = [(Quaternion((0.4, -0.9, 0.0), 0.10 * v) @ qa)[:] for v in u_]
        root, _ = lamp(f'R{i:02d}', as_, np.c_[x, y, z], q, (a, b), 1000 + 20 * i, mult * {'LMP_finger': 1.5, 'LMP_lantern': 1.6}.get(as_, 1.0), wl, power, step=2)
        if not stay:
            for c_ in range(3): key(root, 'scale', FR, tl.shrink(b), c_)
    print('RAIN kept off the clocks', nudged)


def build_lamps():
    hero_lamp('H1', 'LMP_table_brass', [(3.62, -0.49, 0.88, 2.44), (4.6, -0.55, 0.78, 0.60), (6.3, -0.54, 0.62, 0.02), (8.5, -0.50, 0.56, -0.12), (11, -0.58, 0.52, -0.02), (12.5, -0.62, 0.44, -0.25), (15, -0.60, 0.36, -0.44), (17, -0.78, 0.52, -0.60), (19, -1.35, 0.7, -0.7), (20.6, -2.0, 0.5, 1.5), (22, -2, 0.2, 5)], 100, 1.4)
    hero_lamp('H2', 'LMP_finger', [(4.6, 1.15, 0.6, -2.8), (7, 0.82, 0.42, -1.10), (9, 0.72, 0.48, -0.72), (11, 0.78, 0.36, -0.62), (13, 0.74, 0.58, -0.88), (15.5, 0.70, 0.64, -1.02), (17.5, 0.9, 0.55, -1.7), (20, 1.4, 0.7, -1.0), (22, 1.7, 0.2, 3.5)], 120, 1.9)
    hero_lamp('H3', 'LMP_chamberstick', [(10.6, 0.3, 0.4, -4.2), (13, 0.34, 1.25, -2.7), (16, 0.28, 1.15, -2.25), (18, 0.45, 0.95, -2.7), (20.5, 0.55, 1.0, -0.8), (21.6, 0.7, 0.8, 2.6)], 140, 2.4)
    hero_lamp('H4', 'LMP_table_brass', [(10.8, -1.0, 1.4, -5.5), (14, -1.05, 1.5, -2.5), (17, -1.3, 0.9, -3.0), (20.5, -1.0, 1.2, -1.4), (22.5, -0.80, 1.0, 0.20), (25, -0.62, 1.25, 0.24), (28, -0.52, 1.02, 0.10), (30, -0.42, 0.78, -0.10), (33, -0.34, 0.70, -0.20), (33.8, -0.42, 0.74, 0.02), (34.6, -0.50, 0.72, 0.0), (35.3, -0.56, 0.66, -0.20), (36.6, -0.56, 0.66, -0.36)], 160, 1.6, out_at=35.47, float_spin=0.24, land=(-0.56, 0.60))
    hero_lamp('H5', 'LMP_finger', [(21.8, 1.2, 0.8, -3.2), (24, 0.84, 1.15, -0.95), (26.5, 0.64, 1.20, -0.45), (29, 0.62, 1.00, 0.02), (31, 0.56, 0.95, 0.10), (33, 0.52, 0.98, 0.05), (34.2, 0.6, 0.9, 0.5), (35.2, 0.7, 0.8, 2.5)], 180, 1.8, out_at=33.55, blue_at=0.45, float_spin=-0.4)
    hero_lamp('H6', 'LMP_lantern', [(21.8, 0.25, -0.7, 1.8), (25, 0.12, -0.52, 0.55), (29, 0.16, -0.46, 0.45), (33, 0.10, -0.42, 0.55), (34.2, 0.1, -0.5, 1.2)], 200, 2.6, out_at=33.30, blue_at=0.9)
    hero_lamp('H7', 'LMP_chamberstick', [(22.6, -0.2, 0.9, -4), (26, -0.10, 1.15, -1.7), (29, 0.05, 0.98, -1.0), (33, 0.14, 0.95, -0.70), (34.4, 0.3, 0.9, 0.2), (35.2, 0.4, 0.9, 1.6)], 220, 2.2, out_at=33.9, blue_at=0.2, float_spin=0.3)
    rain()


def static_glow():
    """fixed lamps, for the haze pass"""
    for o in C['lamps'].objects:
        if o.instance_type == 'COLLECTION' and o.instance_collection and 'light' in META.get(o.instance_collection.name, {}):
            m = META[o.instance_collection.name]['light']; li = next((x for x in o.instance_collection.all_objects if x.type == 'LIGHT'), None); p = o.matrix_world @ Vector(m['at'])
            if li and not (o.animation_data and o.animation_data.action): GLOW.append((np.repeat(np.array([p[:]]), N + 1, 0), np.full(N + 1, li.data.energy), np.repeat(np.array([li.data.color[:3]]), N + 1, 0)))


def build_fill():
    """light that the air and the walls give back around her: large, weak, without a highlight"""
    d = bpy.data.lights.new('fill', 'POINT'); d.shadow_soft_size = 0.5; o = bpy.data.objects.new('fill', d); C['lamps'].objects.link(o); o.visible_glossy = False; o.visible_camera = False; o.visible_transmission = False; t = tl.T
    h = np.radians(BODY); f = np.c_[np.sin(h), np.cos(h), 0 * h]; p = EYE - 0.42 * f + np.array([0, 0, 0.55]); 
    for i in range(3): key(o, 'location', FR, p[:, i], i)
    e = tl.smooth([(0, 0.55), (2.4, 0.45), (3.4, 0.5), (4.6, 1.2), (12, 1.6), (14, 2.6), (19, 2.6), (22, 1.6), (28, 1.6), (30.5, 1.1), (33, 1.0), (33.8, 0.8), (35.4, 1.1), (36.6, 1.8), (37.4, 4.5), (38.6, 4.0), (40, 2.2)], 0.3); key(d, 'energy', FR, e)
    b = SMOOTH((t - 29.4) / 1.4) * (1 - SMOOTH((t - 33.0) / 0.6)); c0, c1 = np.array([1.0, .60, .30]), np.array([.30, .52, 1.0]); cc = c0[None] * (1 - b[:, None]) + c1[None] * b[:, None]
    for i in range(3): key(d, 'color', FR, cc[:, i], i)
    # daylight that comes down the hole: the round of sky is small and far away for the path tracer, so its share on the walls is given by a soft disc under the rim
    d = bpy.data.lights.new('sky_shaft', 'AREA'); d.shape = 'DISK'; d.size = 1.3; d.spread = math.radians(150); d.color = (.62, .78, 1.0); o = bpy.data.objects.new('sky_shaft', d); C['lamps'].objects.link(o); o.location = (0.1, 0.15, -1.2)
    o.visible_glossy = False; o.visible_camera = False; o.visible_transmission = False; key(d, 'energy', *tl.shaft_light()); key_hide(o, [(f_(tl.SHAFT['on']), f_(tl.SHAFT['off']))], N)


# ---------------------------------------------------------------- things that hang in the air at the centre
def build_float():
    T = C['float']; r = random.Random(8); i0 = f_(31.4)
    L = [('PRP_teacup', (0.20, 0.52, -0.13), .5), ('PRP_saucer', (0.40, 0.66, -0.30), .5), ('BK_open_01', (-0.62, 1.05, 0.33), .16), ('BK_open_02', (0.75, 1.2, -0.42), .14), ('BK_open_03', (-0.15, 1.35, -0.62), .13), ('BK_open_04', (0.35, 1.55, 0.52), .15),
         ('CLK_movement', (-0.10, 0.98, 0.30), .22), ('PRP_key_gold', (0.115, 0.40, 0.085), .5), ('PRP_chess_knight', (-0.23, 0.60, 0.17), .4), ('PRP_spectacles', (0.42, 0.85, 0.24), .3), ('PRP_card_queen', (-0.42, 0.78, 0.05), .5), ('PRP_card_seven', (0.02, 1.1, -0.28), .5), ('PRP_card_knave', (0.62, 0.9, 0.38), .45), ('CLK_debris_greatwheel', (-0.30, 0.62, -0.16), .3), ('CLK_debris_centrewheel', (0.24, 0.72, 0.20), .35), ('CLK_debris_escapewheel', (-0.05, 0.62, 0.21), .4), ('CLK_debris_bell', (-0.52, 0.9, 0.22), .25), ('CLK_debris_minutehand', (0.33, 0.55, -0.06), .3), ('CLK_debris_hourhand', (-0.20, 0.8, -0.32), .3), ('CLK_debris_smallwheel', (0.16, 0.50, 0.17), .4),
         ('PRP_letter_a', (-0.36, 0.72, 0.30), .16), ('PRP_letter_b', (0.50, 0.86, -0.18), .2), ('PRP_letter_c', (-0.55, 0.88, -0.22), .18), ('PRP_tart_a', (0.36, 0.58, -0.20), .35), ('PRP_tart_b', (-0.16, 0.70, -0.27), .3), ('PRP_card_king', (0.27, 0.95, 0.40), .4),
         ('PRP_quill_inkwell', (-0.75, 0.95, -0.35), .2), ('PRP_thimble', (0.08, 0.55, -0.24), .6), ('PRP_hourglass', (0.95, 1.25, 0.12), .18), ('ERT_daisychain', (0.10, 0.75, 0.24), .15), ('ERT_daisy_01', (-0.12, 0.48, -0.17), .4), ('ERT_daisy_02', (0.30, 0.60, 0.12), .35), ('BK_single_03', (-0.86, 1.02, 0.12), .2), ('BK_single_07', (0.55, 1.45, -0.05), .2), ('BK_single_05', (-0.35, 1.5, -0.25), .2)]
    L += [(f'BK_page_0{1 + k % 8}', (r.uniform(-1.0, 1.0), r.uniform(0.7, 1.5), r.uniform(-0.6, 0.6)), r.uniform(.15, .4)) for k in range(18)]
    L += [(f'PRP_tea_{"abccbacc"[k]}', (0.20 + r.gauss(0, 0.13), 0.55 + r.gauss(0, 0.07), 0.02 + r.gauss(0, 0.11)), r.uniform(.1, .3)) for k in range(8)]
    h = math.radians(BODY[i0]); s, c = math.sin(h), math.cos(h); t = tl.T; box = boxes(['clocks']); moved = []
    for k, (n, (rt, ah, up), sp) in enumerate(L):
        p0 = np.array([EYE[i0, 0] + rt * c + ah * s, EYE[i0, 1] - rt * s + ah * c, EYE[i0, 2] + up]); d = np.array([r.gauss(0, 0.012), r.gauss(0, 0.012), r.gauss(0, 0.014)])
        drift = np.clip(t - 26, 0, 7.0) - 5.4; pos = p0[None] + d[None] * drift[:, None]
        pos = pos + np.c_[tl.wander(700 + 3 * k, 1.6, 0.006), tl.wander(701 + 3 * k, 1.6, 0.006), tl.wander(702 + 3 * k, 1.6, 0.006)]
        ax = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); q0 = Euler((r.uniform(0, 6), r.uniform(0, 6), r.uniform(0, 6))).to_quaternion(); w = np.cumsum(np.interp(t, [0, DROPT, DROPT + 0.8], [1, 1, 7])) / FPS * sp
        lo_, hi_ = bbox(n); mid_ = (lo_ + hi_) / 2; pts_ = [pos[f_(x)] + np.array((Quaternion(ax, w[f_(x)]) @ q0 @ mid_)[:]) for x in (25.0, 27.0, 29.0, 31.0, 33.0)]; need = off_wall(pts_, 0.5 * float((hi_ - lo_).length) * 0.92 + 0.02, box)
        if need > 0: r_ = np.hypot(pos[:, 0], pos[:, 1])[:, None]; pos[:, :2] *= np.maximum(0.05, 1 - need / r_); moved.append((n, round(need, 2)))
        # when weight comes back they fall with her, paper and cloth lagging
        lag = {'BK_page': 0.45, 'PRP_card': 0.6, 'PRP_lett': 0.42, 'ERT_dais': 0.5}.get(n[:8] if n[:8] in ('PRP_card', 'PRP_lett', 'ERT_dais') else n[:7], 0.94); fz = np.interp(t, [0, DROPT], [0, 0]); k0 = f_(DROPT); fz[k0:] = (EYE[k0:, 2] - EYE[k0, 2]) * lag; pos[:, 2] += fz
        a, b = f_(24.5), f_(34.9); fr = np.arange(a, b); q = np.array([Quaternion(ax, w[i]) @ q0 for i in fr]); e = place(n, Matrix.Identity(4), T); key_pose(e, fr, pos[fr], q); key_hide(e, [(a, b)], N)
    print('FLOAT moved off the wall', moved)


def build_watch():
    """the Rabbit's watch: drops past her out of the daylight, turns up beside her dress, hangs stopped at the centre, ticks in the leaves"""
    P = body_path([(0.0, 0.20, 0.13, 1.6), (1.0, 0.21, 0.12, 0.62), (2.0, 0.27, 0.30, -0.2), (3.0, 0.3, 0.6, -2.0), (10, 0.4, 1.0, -4.0), (12.6, 0.30, 0.95, -1.7), (14.5, 0.22, 0.74, -0.92), (16.5, 0.27, 0.72, -0.95), (18.5, 0.30, 0.42, -1.5), (20.5, 0.4, 0.9, -1.4), (23, 0.5, 1.0, -2.2), (27, 0.25, 0.7, -0.9), (29.3, 0.10, 0.50, -0.20), (30.6, 0.035, 0.40, -0.035), (33, 0.02, 0.36, -0.02), (33.7, 0.03, 0.42, -0.06), (34.6, 0.10, 0.6, -0.6), (35.3, 0.12, 0.8, -1.2)], 0.5)
    t = tl.T; root, Pp = local_copy('CLK_pocketwatch', C['float'], '_W'); q = []
    spin = np.cumsum(np.interp(t, [0, 3, 12, 17, 27, 29.5, 31.0, 33, 33.6, 35], [2.2, 2.2, 0.6, 0.6, 0.9, 0.7, 0.12, 0.08, 3, 5])) / FPS
    for i in range(N + 1):
        h = math.radians(-BODY[i]); face = Quaternion((0, 0, 1), h) @ Quaternion((1, 0, 0), math.pi / 2)    # dial towards her
        w = Quaternion(Vector((0.25, 1, 0.2)).normalized(), (spin[i] - spin[f_(31.6)]) * 1.0); q.append(face @ w)
    k_, n_, m_ = tl.WATCH_OUT; up = np.array([(rz(-YAW[i]) @ Matrix.Rotation(math.radians(90 + PIT[i]), 4, 'X') @ Matrix.Rotation(math.radians(ROL[i]), 4, 'Z') @ Vector((0, 1, 0)))[:] for i in range(N + 1)]); P = P + up * (m_ * tl.ease((np.arange(N + 1) - k_) / n_))[:, None]
    q = np.array(q); land = Vector((0.13, 0.30, 0)); a, b = 0, f_(35.3); fr = np.arange(a, b); key_pose(root, fr, P[fr], q[fr])
    for o in Pp.values(): key_hide(o, [(0, f_(3.2)), (f_(11.8), b)], N)
    return root


# ---------------------------------------------------------------- top and bottom
def build_top():
    T = C['top']; place('ERT_mouth', Matrix.Identity(4), T); r = random.Random(3)
    for i in range(22):
        z = r.uniform(-3.6, -6.0); a = r.uniform(0, 6.28); place(f'ERT_root_0{1 + i % 8}', wall_mw(a, 1.70 if z < -4.6 else 1.5, z, roll=r.uniform(-.6, .6)), T)
    t = tl.T
    for i in range(34):    # crumbs, daisies and petals that fall with her
        n = ['ERT_clod_01', 'ERT_clod_02', 'ERT_clod_03', 'ERT_petal', 'ERT_clod_04', 'ERT_daisy_01', 'ERT_petal', 'ERT_clod_02', 'ERT_daisy_03', 'ERT_clod_05'][i % 10]
        a = r.uniform(0, 6.28); rr = r.uniform(0.10, 0.46) if n[-1] in '12l' or 'daisy' in n else r.uniform(0.34, 0.5); z0 = r.uniform(-0.2, 0.9); v = r.uniform(0.85, 1.5) if 'clod' in n else r.uniform(0.55, 0.9); fz = z0 + (EYE[:, 2] - EYE[0, 2]) * v; x = rr * np.cos(a) + tl.wander(900 + i, .8, .02); y = rr * np.sin(a) + tl.wander(950 + i, .8, .02); fr = np.arange(0, f_(6.0))
        e = place(n, Matrix.Identity(4), T); ax = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); sp = r.uniform(1, 5) if 'clod' in n else r.uniform(.5, 1.6); key_pose(e, fr, np.c_[x, y, fz][fr], np.array([Quaternion(ax, sp * i_ / FPS) for i_ in fr])); key_hide(e, [(0, f_(6.0))], N)
    wd = bpy.data.worlds.new('sky'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; bg = nt.nodes['Background']
    h = f'{kit.ROOT}/tex/kloofendal_48d_partly_cloudy_puresky'; f = [x for x in os.listdir(h) if x.endswith(('.hdr', '.exr'))] if os.path.isdir(h) else []
    if f:
        e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(f'{h}/{f[0]}', check_existing=True); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 1.0; key(nt, 'nodes["Background"].inputs[1].default_value', [0, f_(5.5), f_(7.5)], [1.0, 1.0, 0.0])


def rabbit_real(T):
    """the Rabbit itself, small and far off, with a lantern. moving mesh and keyed lantern from the builder, in the passage's own coordinates"""
    p = f'{kit.A}/rabbit.blend'; j = f'{kit.A}/rabbit.json'
    if not (os.path.exists(p) and os.path.exists(j)): return False
    with bpy.data.libraries.load(p, link=False) as (src, dst): dst.collections = [c for c in src.collections if c == 'RBT_rabbit']
    c = dst.collections[0]; T.children.link(c); root = bpy.data.objects.new('RBT_ROOT', None); root.location = (0, 0, ZF); c.objects.link(root); info = json.load(open(j))[0]; a, b = info['first_film_frame'], info['last_cache_frame']
    for o in list(c.all_objects):
        if o is root: continue
        if o.parent is None: m = o.matrix_basis.copy(); o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = m
        for m in o.modifiers:
            if m.type == 'MESH_SEQUENCE_CACHE': m.cache_file.frame_offset = 0; m.cache_file.override_frame = True; key(m.cache_file, 'frame', [a, b], [1.0, 1.0 + b - a])
        if 'corner' not in o.name: key_hide(o, [(a, min(N, 2399))], N)
    li = info['light']; f0, f1 = li['frames']; P = np.repeat(np.array([li['position'][0]], float), N + 1, 0); P[f0:f1 + 1] = li['position']; P[f1 + 1:] = li['position'][-1]; E = np.zeros(N + 1); E[f0:f1 + 1] = li.get('power', li.get('energy')); E[f1 + 1:] = E[f1]; E[:a] = 0
    GLOW.append((P + np.array([0, 0, ZF]), E, np.repeat(np.array([li['color'][:3]], float), N + 1, 0))); print('RABBIT', info['tris'], 'triangles', a, b); return True


def rabbit(T):
    """nobody is seen: only the shadow of somebody in a hurry, with long ears, crossing the far wall. a cut-out that the camera cannot see"""
    out = [(-.10, 0), (.02, 0), (.05, .05), (.02, .12), (.10, .20), (.13, .30), (.12, .40), (.20, .36), (.27, .40), (.26, .44), (.17, .44), (.11, .50), (.12, .56), (.17, .59), (.19, .64), (.15, .69), (.09, .71), (.085, .74), (.10, .82), (.085, .93), (.055, 1.0), (.03, .95), (.03, .84), (.045, .73), (.02, .72), (.0, .78), (-.05, .88), (-.11, .97), (-.145, .96), (-.125, .87), (-.07, .77), (-.02, .69), (-.05, .62), (-.03, .55), (-.10, .47), (-.14, .36), (-.15, .25), (-.21, .24), (-.23, .20), (-.20, .17), (-.14, .18), (-.10, .10), (-.17, .04)]
    import mathutils.geometry as mg
    # rounded off by cutting corners three times
    P_ = np.array(out, float)
    for _ in range(3): Q_ = np.roll(P_, -1, 0); P_ = np.stack([.75 * P_ + .25 * Q_, .25 * P_ + .75 * Q_], 1).reshape(-1, 2)
    P_ = P_ * 0.62; tri = mg.tessellate_polygon([[Vector((x, z, 0)) for x, z in P_]]); me = bpy.data.meshes.new('passer'); me.from_pydata([(x, 0, z) for x, z in P_], [], [tuple(f) for f in tri]); m = bpy.data.materials.new('passer'); m.diffuse_color = (0, 0, 0, 1); me.materials.append(m)
    o = bpy.data.objects.new('passer', me); T.objects.link(o); o.visible_camera = False; o.visible_glossy = False; o.visible_diffuse = False; o.visible_transmission = False
    t = tl.T; a, b = f_(38.0), f_(39.75); fr = np.arange(a, b); u = (t[fr] - 38.0) / 1.7; x = -1.35 + 2.7 * u; hop = np.abs(np.sin(2 * math.pi * 1.55 * (t[fr] - 38.0)))
    for i, v in enumerate((x, np.full(len(fr), 18.35), ZF + 0.02 + 0.075 * hop)): key(o, 'location', fr, v, i)
    key(o, 'rotation_euler', fr, 0.10 + 0.07 * np.cos(2 * math.pi * 3.1 * (t[fr] - 38.0)), 1); key_hide(o, [(a, b)], N)


def heap_z(x, y):
    H = np.load('/root/work/alice/cache/heap.npy'); g = np.linspace(-1.7, 1.7, len(H)); i, j = int(np.argmin(abs(g - y))), int(np.argmin(abs(g - x))); w = H[max(0, i - 1):i + 2, max(0, j - 1):j + 2]
    return float(np.nanmax(w)) if np.isfinite(w).any() else 0.0


HANDS = (((-.143, -.187), (-.109, -.060), (-.185, -.075), (-.078, -.118)), ((.134, -.108), (.062, .003), (.149, .012), (.054, -.060)))        # wrist, tips of the first finger, the little finger and the thumb on the leaves (measured with where.py)


def press_heap(T, r, WX, WY):
    """the heap as single leaves: those under her palms and under the watch are pressed down flat instead of standing through them"""
    def seg(p, a, b): a, b, p = np.array(a), np.array(b), np.array(p); u = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); return float(np.linalg.norm(p - a - u * (b - a)))
    M0 = Matrix.Translation((0, 0, ZF)); n = 0
    for o in kit.col('ERT_heap').all_objects:
        if o.type != 'MESH': continue
        m = kit.local_matrix(o); e = bpy.data.objects.new(o.name + '_H', o.data); T.objects.link(e); p = m.translation
        if 'core' not in o.name:
            d = min(min(seg(p[:2], w, i), seg(p[:2], w, l), seg(p[:2], i, l), seg(p[:2], w, h_), seg(p[:2], h_, i)) for w, i, l, h_ in HANDS) - .045; dw = min(math.hypot(p.x - WX, p.y - WY) - .035, seg(p[:2], (WX, WY), (WX - .16, WY + .06)) - .015); top = PALM if d < dw else UNDER
            da = min(seg(p[:2], (.134, -.108), (.182, -.24)), seg(p[:2], (-.143, -.187), (-.140, -.31))) - .05
            if da < min(d, dw): d, top = da, FORE
            if min(d, dw) < .060 and p.z > top - .012:
                loc_, q, sc_ = m.decompose(); flat = Quaternion((0, 0, 1), q.to_euler().z); q = q.slerp(flat if q.dot(flat) > 0 else -flat, 0.75); loc_.z = top - r.uniform(0, .022); m = Matrix.LocRotScale(loc_, q, sc_); n += 1
        e.matrix_world = M0 @ m
    print('HEAP leaves pressed down', n)


def build_bottom():
    T = C['bottom']; place('ERT_passage', Matrix.Translation((0, 0, ZF)), T); r = random.Random(21); t = tl.T; ex, ey = EYE[f_(35.5), 0], EYE[f_(35.5), 1]; WX, WY = ex - 0.11, ey + 0.41; press_heap(T, r, WX, WY)
    for h in META.get('ERT_passage', {}).get('hooks', [[0, 6.6 + 1.8 * i, 2.17] for i in range(7)]): place('LAMPV_hanging', Matrix.Translation((h[0], h[1], ZF + h[2])), C['lamps'])
    k0 = f_(B['thump']); hang = [o for o in C['lamps'].objects if o.name.startswith('I_LAMPV_hanging')]
    hang.append(place('LAMPV_iron', Matrix.Translation((0.02, 2.62, ZF + 1.875)) @ rz(200), C['lamps']))
    for i, o in enumerate(hang):
        fr = np.arange(f_(33), N + 1, 2); base = o.rotation_euler[:]; amp = 0.030 * math.exp(-i / 7) if i < len(hang) - 1 else 0.05; w = 2 * math.pi / (1.79 if i < len(hang) - 1 else 1.2)
        for ax_, k_ in ((0, 1.0), (1, 0.55)): key(o, 'rotation_euler', fr, base[ax_] + k_ * amp * np.sin(w * (t[fr] - 35.4) + i * 0.8 + ax_ * 1.3) * np.clip((t[fr] - 34.4) / 1.2, 0, 1), ax_)
    place('LAMPV_mouth', wall_mw(0.72, 1.70, ZF + 1.95), C['lamps'])
    if not rabbit_real(T): rabbit(T)
    leaves = [k for k in sorted(META) if k.startswith('ERT_leaf_')]
    for i in range(46):
        an = r.uniform(-0.6, math.pi + 0.6) if i < 34 else r.uniform(0, 6.28); d0 = r.uniform(0.10, 0.45); v0 = np.array([math.cos(an) * r.uniform(0.3, 1.1), math.sin(an) * r.uniform(0.3, 1.2), r.uniform(1.2, 3.1)]); p = np.array([ex + math.cos(an) * d0, ey + math.sin(an) * d0, 0.0]); p[2] = ZF + heap_z(p[0], p[1]) + 0.01
        n = N + 1 - k0; P = np.empty((n, 3)); v = v0.copy(); sway = r.uniform(4, 7); ph = r.uniform(0, 6.28); rest = None; W = np.zeros(n); w = 0; sp = r.uniform(5, 11)
        for j in range(n):
            P[j] = p; W[j] = w
            if rest is None:
                sp_ = np.linalg.norm(v); v = v + (np.array([0, 0, -9.81]) - v * (1.4 + 4.2 * sp_)) / FPS; s_ = max(0, min(1, -v[2] / 1.1)); v[0] += 1.5 * s_ * math.cos(sway * j / FPS + ph) / FPS * 6 * 0.35; v[1] += 1.5 * s_ * math.sin(sway * 0.8 * j / FPS + ph) / FPS * 6 * 0.35
                p = p + v / FPS; w += (sp * (1 - 0.75 * s_)) / FPS; g_ = ZF + heap_z(float(np.clip(p[0], -1.65, 1.65)), float(np.clip(p[1], -1.65, 1.65))) + 0.006
                if p[2] < g_ and j > 6: p[2] = g_; rest = j
        if min(math.hypot(P[-1, 0] - qx, P[-1, 1] - qy) - lim for qx, qy, lim in ((WX, WY, .10), (-.14, -.12, .09), (.11, -.05, .09))) < 0: r.random(); continue        # none may settle on the watch or in her hands
        e = place(r.choice(leaves) if leaves else 'ERT_leaf_01', Matrix.Identity(4), T); ax = Vector((r.gauss(0, 1), r.gauss(0, 1), 0.3 * r.gauss(0, 1))).normalized(); q0 = Euler((r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6.28))).to_quaternion(); fr = np.arange(k0, N + 1); q = []
        for j in range(n):
            Q_ = Quaternion(ax, W[j]) @ q0
            if rest is not None: Q_ = Q_.slerp(q0 if Q_.dot(q0) > 0 else -q0, float(SMOOTH(np.array((j - rest + 14) / 14.0))))
            q.append(Q_)
        key_pose(e, fr, P, np.array(q)); key_hide(e, [(k0, N)], N)
    # the watch, on its back in the leaves, still going
    x, y = WX, WY; z = ZF + UNDER; root, Pw = local_copy('CLK_pocketwatch', T, '_L'); root.rotation_quaternion = Euler((0.46, -0.20, -0.22)).to_quaternion(); root.location = (x, y, z + 0.032)
    for o in Pw.values(): key_hide(o, [(f_(34.2), N)], N)
    if 'second' in Pw: fr = np.arange(f_(34.2), N + 1); key(Pw['second'], 'rotation_euler', fr, np.floor(t[fr] * 5) / 5 / 60 * 2 * math.pi, 1)


# ---------------------------------------------------------------- camera
def build_camera():
    cam = bpy.data.cameras.new('eye'); o = bpy.data.objects.new('eye', cam); C['cam'].objects.link(o); sc.camera = o; cam.lens = 27; cam.sensor_width = 36; cam.clip_start = 0.02; cam.clip_end = 120
    q = np.array([(rz(-YAW[i]) @ Matrix.Rotation(math.radians(90 + PIT[i]), 4, 'X') @ Matrix.Rotation(math.radians(ROL[i]), 4, 'Z')).to_quaternion() for i in range(N + 1)])
    # the thump: a hard knock down and two smaller ones
    t = tl.T - B['thump']; hit = np.where(t > 0, np.exp(-t * 7.5) * np.sin(t * 34), 0) * 0.035 + np.where(t > 0.33, np.exp(-(t - 0.33) * 9) * np.sin((t - 0.33) * 40), 0) * 0.015
    pos = EYE.copy(); pos[:, 2] -= hit; pos[:, 0] += 0.4 * hit; key_pose(o, FR, pos, q)
    cam.dof.use_dof = True; cam.dof.aperture_blades = 0; key(cam, 'dof.aperture_fstop', FR, tl.smooth([(0, 5.6), (5.6, 5.6), (6.8, 7.1), (11.4, 7.1), (12.6, 10), (13.4, 11), (17, 11), (19, 8), (28.8, 8), (30.4, 6.3), (32.8, 6.3), (33.6, 8), (36.6, 8), (38, 5.6), (40, 5.0)], 0.3))
    foc = tl.smooth([(0, 0.7), (2.4, 0.9), (3.6, 1.6), (5.0, 1.3), (6.3, 0.75), (7.1, 0.46), (8.2, 0.37), (10.0, 0.37), (11.0, 0.50), (11.55, 0.54), (12.1, 0.80), (12.8, 0.90), (13.6, 0.80), (16.4, 0.85), (17.6, 3.0), (19.6, 6), (21, 5), (22.6, 1.8), (24, 1.05), (29, 0.95), (30.6, 0.42), (32.6, 0.42), (33.6, 1.5), (35.0, 1.0), (35.6, 0.6), (36.75, 0.55), (36.98, 1.0), (37.16, 2.5), (37.36, 6.5), (37.6, 9.0), (38.3, 10.5), (39.2, 13.0), (40, 13.5)], 0.22)
    key(cam, 'dof.focus_distance', FR, foc); return pos, q, foc


def action_curves(act):
    out = {}
    for lay in act.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves: out[(fc.data_path, fc.array_index)] = fc
    return out


def action_matrices(act, o, frames):
    """an object action evaluated without touching the scene"""
    c = action_curves(act); M = []
    q = ('rotation_quaternion', 0) in c
    for f in frames:
        ev = lambda p, i, d: c[(p, i)].evaluate(f) if (p, i) in c else d
        loc = Vector([ev('location', i, o.location[i]) for i in range(3)])
        rot = Quaternion([ev('rotation_quaternion', i, o.rotation_quaternion[i]) for i in range(4)]).normalized() if q else Euler([ev('rotation_euler', i, o.rotation_euler[i]) for i in range(3)], o.rotation_mode if len(o.rotation_mode) == 3 else 'XYZ').to_quaternion()
        M.append(Matrix.Translation(loc) @ rot.to_matrix().to_4x4())
    return M


def smooth_arr(v, sig):
    r = int(4 * sig); g = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); g /= g.sum(); return np.convolve(np.pad(v, r, mode='edge'), g, 'valid')


CLIP = dict(HND_reach_up=(0.0, 4.0), HND_take_jar=(T_JAR, T_JAR + 5.7), HND_rest=(12.0, 20.4), HND_drift=(28.9, 34.6), HND_brace=(34.72, 40.0))


def arm_frames():
    """where her shoulders are for every frame: tied to her gaze at the top, to her body later, and to the shelf while she holds on to it"""
    t = tl.T; more = 8.5 * SMOOTH((t - 12.2) / 1.2) * (1 - SMOOTH((t - 16.3) / 1.6))      # while she looks at her dress the arms hang a little lower than her body leans: whole hands in the picture
    low = np.array([Quaternion(rz(180 - BODY[i]).to_quaternion() @ Quaternion((1, 0, 0), math.radians(LEAN[i] + more[i]))) for i in range(N + 1)])
    yl, pl, rl = smooth_arr(YAW, 14), smooth_arr(PIT, 14), smooth_arr(ROL, 14); fix = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_quaternion()
    g = np.clip((4.3 - t) / 1.3, 0, 1); g = g * g * (3 - 2 * g); Q = []
    for i in range(N + 1):
        b = Quaternion(low[i])
        if g[i] > 0:
            gz = (rz(-yl[i]) @ Matrix.Rotation(math.radians(90 + pl[i]), 4, 'X') @ Matrix.Rotation(math.radians(rl[i]), 4, 'Z')).to_quaternion() @ fix; b = b.slerp(gz if b.dot(gz) > 0 else -gz, float(g[i]))
        Q.append(b)
    P = [Vector(EYE[i]) for i in range(N + 1)]
    for fc, h0, h1, e0, e1 in HOLD:
        Pc, Qc = P[fc].copy(), Q[fc].copy()
        for i in range(max(0, h0 - e0), min(N, h1 + e1) + 1):
            u = 1.0 if h0 <= i <= h1 else ((i - (h0 - e0)) / e0 if i < h0 else 1 - (i - h1) / e1); u = u * u * (3 - 2 * u); P[i] = P[i].lerp(Pc, u); Q[i] = Q[i].slerp(Qc if Q[i].dot(Qc) > 0 else -Qc, u)
    # palms on the leaves: the arms stay where they are while she lifts her head
    k = f_(35.62)
    for i in range(k, N + 1): u = 1 - float(SMOOTH(np.array((i - f_(37.0)) / 60.0))); P[i] = P[i].lerp(P[k], u); Q[i] = Q[i].slerp(Q[k] if Q[i].dot(Q[k]) > 0 else -Q[k], u)
    # out of sight between the clips
    off = np.interp(t, [0, 3.0, 4.1, 6.2, 6.3, 11.34, 11.62, 11.9, 12.1, 13.3, 19.2, 20.4, 28.9, 30.2, 33.6, 34.6, 34.72, 37.05, 37.8, 40], [0, 0, 0.5, 0.5, 0, 0, 0.16, 0.42, 0.5, 0, 0, 0.6, 0.6, 0, 0, 0.12, 0, 0, 0.36, 0.36]); off = smooth_arr(off, 6); off[f_(6.15):f_(11.24)] *= 0
    back = np.exp(-((t - 11.62) / 0.22) ** 2) * 0.9                       # out of the cupboard first, then down
    for i in range(N + 1):
        if off[i] > 1e-4: P[i] = P[i] + Q[i] @ Vector((0, 0.10 + back[i], -1 + 0.45 * back[i])) * off[i]
    return np.array([p[:] for p in P]), np.array([q[:] for q in Q])


DRESS = (('dress', '', 11.9, (11.9, 20.8)), ('dress_float', '_F', 28.5, (28.5, 33.0)), ('dress_drop', '_D', 33.0, (33.0, 37.4)))


def hermite(f, f0, p0, v0, f1, p1, v1):
    L = f1 - f0; u = np.clip((f - f0) / L, 0, 1); return (2 * u ** 3 - 3 * u ** 2 + 1) * p0 + (u ** 3 - 2 * u ** 2 + u) * L * v0 + (-2 * u ** 3 + 3 * u ** 2) * p1 + (u ** 3 - u ** 2) * L * v1


F_GONE = f_(T_JAR + JAR_N['released']) - 4


def let_go(act, rest, c):
    """her hand holds the jar from behind. letting go it straightens at the wrist, so that the fingers swing out from behind the jar, and softens into the hanging hand; clip frame c = the moment of release"""
    A, R = action_curves(act), action_curves(rest); path = lambda b: f'pose.bones["{b}"].rotation_quaternion'; bones = sorted({k[0].split('"')[1] for k in A if k[0].endswith('.R"].rotation_quaternion') and k[0].split('"')[1].split('_')[0].split('.')[0] in ('Hand', 'Thumb', 'Index', 'Middle', 'Ring', 'Little')})
    for b in bones:
        fc = [A[(path(b), i)] for i in range(4)]; end = int(act.frame_range[1]); q1 = Quaternion([R[(path(b), i)].evaluate(1) for i in range(4)]).normalized(); V = {}
        if b == 'Hand.R': q1 = Quaternion((1, 0, 0, 0)).slerp(q1, .45)
        for f in range(c - 2, end + 1):
            k = f - c; q0 = Quaternion([x.evaluate(f if b == 'Hand.R' else min(f, c + 2)) for x in fc]).normalized() if k <= 12 else None
            if q0 is None: q0 = last
            last = q0; u = float(SMOOTH(np.array((k + 1) / 11.0 if b == 'Hand.R' else (k - 2) / 16.0))); V[f] = q0.slerp(q1 if q0.dot(q1) > 0 else -q1, u)
        for i in range(4):
            kp = fc[i].keyframe_points; co = np.empty(len(kp) * 2, np.float32); kp.foreach_get('co', co); co = co.reshape(-1, 2)
            for j, f in enumerate(np.round(co[:, 0]).astype(int)):
                if f in V: co[j, 1] = V[f][i]
            kp.foreach_set('co', co.ravel())
            for kk in kp: kk.interpolation = 'LINEAR'
            fc[i].update()
    print('LET GO', len(bones), 'bones from clip frame', c)


def steady(act):
    """the solved arms sometimes turn over: the upper arm by half a turn round its own length, the forearm back again. every whole frame is right, but half way between two of them the hand
    would be somewhere else, and the open shutter sees it. there the pose holds until the middle and then changes at once; it is the same pose for everything that shows"""
    C_ = action_curves(act); held = []; a, b = int(round(act.frame_range[0])), int(round(act.frame_range[1])); F = np.arange(a, b + 1)
    for p in sorted({k[0] for k in C_ if k[0].endswith('rotation_quaternion')}):
        fc = [C_.get((p, i)) for i in range(4)]
        if None in fc: continue
        V = np.array([[x.evaluate(float(f)) for x in fc] for f in F]); V /= np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-9); W = V.copy()
        for i in range(1, len(W)):
            if W[i] @ W[i - 1] < 0: W[i] = -W[i]
        turn = np.degrees(2 * np.arccos(np.clip((W[1:] * W[:-1]).sum(1), -1, 1))); J = set(np.nonzero(turn > 25)[0].tolist())
        if not J and np.array_equal(V, W): continue
        T_, X = [], []
        for i in range(len(F)):
            T_.append(float(F[i])); X.append(W[i])
            if i in J: T_ += [F[i] + .47, F[i] + .53]; X += [W[i], W[i + 1]]; held.append((p.split('"')[1], int(F[i])))
        X = np.array(X)
        for k in range(4):
            kp = fc[k].keyframe_points; kp.clear(); kp.add(len(T_)); co = np.empty(2 * len(T_), np.float32); co[0::2] = T_; co[1::2] = X[:, k]; kp.foreach_set('co', co); kp.foreach_set('interpolation', np.full(len(T_), 1, np.int32)); fc[k].update()
    print('STEADY', act.name, held)


# the weight comes back: her arms fly out sideways, out of sight, and come in again to meet the ground. metres from the pose of the clip, for her left arm (her right is its mirror)
FLING = 0.46 * SMOOTH((tl.T - 34.08) / 0.44) * (1 - SMOOTH((tl.T - 34.74) / 0.42)); FLING_DIR = np.array([1.0, -0.10, 0.28])


def fling(rig):
    for n in ('HND_drift', 'HND_brace'):
        act = bpy.data.actions.get(n); f0 = f_(CLIP[n][0])
        for s_, sx in (('L', 1), ('R', -1)):
            b = rig.data.bones[f'UpperArm.{s_}']; path = f'pose.bones["UpperArm.{s_}"].location'; C_ = action_curves(act); M = np.array(b.matrix_local.to_3x3().inverted())
            F = np.arange(1, int(round(act.frame_range[1])) + 1); D = FLING[np.minimum(F - 1 + f0, N)][:, None] * (FLING_DIR * [sx, 1, 1]) @ M.T
            if n == 'HND_drift' and len(F) < f_(CLIP[n][1]) - f0 - 1: print('FLING: the clip is repeated, check', len(F), f_(CLIP[n][1]) - f0)
            old = [C_.get((path, i)) for i in range(3)]; cb = next(cb for la in act.layers for st in la.strips for cb in st.channelbags)
            for i in range(3):
                v = D[:, i] + (np.array([old[i].evaluate(float(f)) for f in F]) if old[i] else 0); fc = old[i] or cb.fcurves.new(path, index=i)
                kp = fc.keyframe_points; kp.clear(); kp.add(len(F)); co = np.empty(2 * len(F), np.float32); co[0::2] = F; co[1::2] = v; kp.foreach_set('co', co); kp.foreach_set('interpolation', np.full(len(F), 1, np.int32)); fc.update()


def jar_ways(P, Q, J, wrist, f0):
    """shifts both arms (and what they hold) so that nothing is drawn through a board. all numbers in the shelf's own frame: x along it, y towards the wall, z up"""
    n = len(J); E = lambda i: Matrix.Translation(Vector(P[i])) @ Quaternion(Q[i]).to_matrix().to_4x4(); P = P.copy(); D = np.zeros((N + 1, 3))
    # taking it
    L = MW_TAKE.inverted(); R = np.array(MW_TAKE.to_3x3()); cur = np.array([(L @ (E(f0 + k) @ J[k].translation))[:] for k in range(n)]); s = META['JNR_pan_shelf_b']['shelves'][1]
    a = f_(T_JAR + JAR_N['lift_off']) - f0; b, c = a + 21, a + 70; y0, z0 = cur[a, 1], cur[a, 2]; yo = s['y_front'] - 0.086; v = cur[c + 1] - cur[c]
    for k in range(a - 2, c + 1):
        y = hermite(k, a - 2, y0, 0, b, yo, -0.0040) if k <= b else hermite(k, b, yo, -0.0040, c, cur[c, 1], v[1])
        z = z0 + 0.010 * float(SMOOTH(np.array((k - a + 2) / 10.0))) if k <= b - 2 else hermite(k, b - 2, z0 + 0.010, 0, c, cur[c, 2], v[2])
        D[f0 + k] += R @ np.array([0, y - cur[k, 1], z - cur[k, 2]])
    print('JAR out of the shelf: largest shift %.3f m' % np.linalg.norm(D, axis=1).max(), 'edge', round(s['y_front'], 3), 'out at', round(yo, 3))
    # putting it back
    L = MW_PUT.inverted(); R = np.array(MW_PUT.to_3x3()); cur = np.array([(L @ (E(f0 + k) @ J[k].translation))[:] for k in range(n)]); s = META['JNR_pan_cupboard_b']['shelves'][2]
    c = f_(T_JAR + JAR_N['set_down']) - f0; a, b = c - 44, c - 20; yo = s['y_front'] - 0.074; v = cur[a + 1] - cur[a]
    for k in range(a, c + 1):
        y = hermite(k, a, cur[a, 1], v[1], b, yo, 0) if k <= b else hermite(k, b, yo, 0, c, cur[c, 1], 0); D[f0 + k] += R @ np.array([0, y - cur[k, 1], 0])
    P = P + D; Q = Q.copy()
    # letting go: the hand comes straight back over the edge while the elbow swings out to the side and down, clear of her eyes; only then it falls. k, right, back, up (m), elbow out, elbow down (degrees)
    c = f_(T_JAR + JAR_N['released']); K = np.arange(c - 2, min(wrist) + len(wrist)); w0 = np.array((L @ (E(c - 2) @ wrist[c - 2]))[:]); k_ = K - c
    way = np.array([(-2, 0, 0, 0, 0, 0), (2, .004, -.009, .002, 0, 0), (5, .010, -.026, .004, 2, 1), (7, .014, -.048, .006, 4, 2), (12, .028, -.122, .012, 14, 7), (17, .055, -.215, .010, 27, 14), (22, .10, -.297, -.02, 36, 23), (27, .15, -.36, -.09, 41, 34), (32, .20, -.42, -.21, 44, 44), (37, .25, -.475, -.39, 45, 50), (42, .29, -.53, -.62, 45, 52), (50, .32, -.58, -1.0, 45, 52)], float)
    S = np.stack([smooth_arr(np.interp(k_, way[:, 0], way[:, j]), 2.2) for j in range(1, 6)], 1); S -= S[0] * np.exp(-np.arange(len(S)) / 3.0)[:, None]; R3 = MW_PUT.to_3x3().normalized()
    for q, i in enumerate(K):
        al, be = math.radians(S[q, 3]), math.radians(S[q, 4]); ph = math.radians(15.6) + al
        X = R3 @ Matrix.Rotation(be, 3, Vector((math.cos(ph), math.sin(ph), 0))) @ Matrix.Rotation(al, 3, 'Z') @ R3.transposed(); Qn = X.to_quaternion() @ Quaternion(Q[i]); Qn = -Qn if Qn.dot(Quaternion(Q[i - 1])) < 0 else Qn
        Q[i] = Qn[:]; P[i] = np.array((MW_PUT @ Vector(w0 + S[q, :3]))[:]) - np.array((Qn @ wrist[i])[:])
    return P, Q


def build_alice():
    """append (not link) her dress, hands and sleeves so their motion can be tied to the fall"""
    T = C['alice']; info = {}
    def app(fam, cname):
        p = f'{kit.A}/{fam}.blend'
        if not os.path.exists(p): return None
        with bpy.data.libraries.load(p, link=False) as (src, dst):
            dst.collections = [c for c in src.collections if c == cname]; dst.actions = [a for a in src.actions if a.startswith(('HND_', 'DRS_', 'SLV_'))]
        c = dst.collections[0] if dst.collections else None
        if c: T.children.link(c)
        return [o.name for o in c.all_objects] if c else None
    obj = lambda n: bpy.data.objects[n]
    body = np.array([(rz(180 - BODY[i]) @ Matrix.Rotation(math.radians(LEAN[i]), 4, 'X')).to_quaternion() for i in range(N + 1)])
    # three clips of the moving dress: file, tag, film second of cache frame 1, seconds when it can be seen
    first = {}
    for fam, tag, t0, (a, b) in DRESS:
        d = app(fam, 'DRS_alice')
        if not d: print('NO DRESS', fam); continue
        for n in d:
            o = obj(n); base = n.split('.')[0]; o.name = base + tag
            if o.type == 'EMPTY': key_pose(o, FR, EYE, body); continue
            if o.animation_data and o.animation_data.action:      # boots and stockings drift with the legs
                for fc in kit.fcurves(o):
                    kp = fc.keyframe_points
                    for at in ('co', 'handle_left', 'handle_right'): v = np.empty(len(kp) * 2, np.float32); kp.foreach_get(at, v); v[0::2] += f_(t0) - 1; kp.foreach_set(at, v)
                    fc.update()
            for m in o.modifiers:
                if m.type == 'MESH_SEQUENCE_CACHE': n_ = f_(b) - f_(t0) + 2; m.cache_file.override_frame = True; key(m.cache_file, 'frame', [f_(t0), f_(t0) + n_], [1.0, 1.0 + n_])
            if base not in first: first[base] = o
            else:
                for q, sl in enumerate(o.material_slots):          # one set of cloth and leather for all clips
                    if q < len(first[base].material_slots): sl.material = first[base].material_slots[q].material
                if not o.modifiers and len(o.data.vertices) == len(first[base].data.vertices): o.data = first[base].data
            o.visible_glossy = False                 # a mirror must never show a dress without a head
            if 'sleeve' in base or 'thigh' in base: o.hide_render = True; o.hide_viewport = True
            else: key_hide(o, [(f_(a), f_(b))], N)
    h = app('hands', 'HND_alice')
    if h:
        for im in bpy.data.images:              # light that has gone under the skin reads tiled textures far too coarsely: the skin's pictures stay whole, inside the file
            if im.name.startswith('HND_') and not im.library and not im.packed_file and im.filepath: im.pack()
        rig = obj('HND_rig'); ad = rig.animation_data or rig.animation_data_create(); ad.action = None; spans = []
        for tr in list(ad.nla_tracks): ad.nla_tracks.remove(tr)
        for n, (a, b) in CLIP.items():
            act = bpy.data.actions.get(n)
            if not act: print('NO ACTION', n); continue
            tr = ad.nla_tracks.new(); tr.name = n; st = tr.strips.new(n, f_(a), act); L_ = act.frame_range[1] - act.frame_range[0]; spans.append((f_(a), f_(b)))
            if n in ('HND_rest', 'HND_drift') and L_ < f_(b) - f_(a): st.repeat = (f_(b) - f_(a)) / L_ + 0.02
            st.extrapolation = 'HOLD' if n == 'HND_reach_up' else 'HOLD_FORWARD'      # the shutter opens a little before the first frame and closes after the last: there must be a pose then
            if getattr(st, 'action_slot', None) is None and len(act.slots): st.action_slot = act.slots[0]
        bpy.context.view_layer.update()
        for s_ in 'RL':
            o = obj(f'HND_hand_{s_}'); B_ = rig.data.bones; wrist, elbow = np.array(B_[f'Hand.{s_}'].head_local), np.array(B_[f'Forearm_up.{s_}'].head_local); ax = (elbow - wrist) / np.linalg.norm(elbow - wrist); Mx = np.array(rig.matrix_world.inverted() @ o.matrix_world); Mi = np.linalg.inv(Mx)
            for blk in ([o.data.vertices] + ([k.data for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [])):
                co = np.empty(len(blk) * 3, np.float32); blk.foreach_get('co', co); v = np.c_[co.reshape(-1, 3), np.ones(len(blk))] @ Mx.T; v = v[:, :3]; u = (v - wrist) @ ax; k = 1 - 0.32 * SMOOTH((u - 0.014) / 0.022); mid = wrist + u[:, None] * ax; v = mid + (v - mid) * k[:, None]
                blk.foreach_set('co', (np.c_[v, np.ones(len(v))] @ Mi.T)[:, :3].astype(np.float32).ravel())
            o.data.update()
        if bpy.data.actions.get('HND_take_jar') and bpy.data.actions.get('HND_rest'): let_go(bpy.data.actions['HND_take_jar'], bpy.data.actions['HND_rest'], f_(T_JAR + JAR_N['released']) - f_(T_JAR) + 1)
        for n in CLIP:
            if bpy.data.actions.get(n): steady(bpy.data.actions[n])
        fling(rig)
        P, Q = arm_frames(); ja = bpy.data.actions.get('HND_take_jar__jar'); jt = bpy.data.objects.get('HND_jar_target')
        if ja and jt:
            f0 = f_(T_JAR); n_ = int(ja.frame_range[1]); wrist = {}; he = obj('HND_eye')
            for i in range(f_(T_JAR + JAR_N['released']) - 2, f_(CLIP['HND_take_jar'][1])): sc.frame_set(i); wrist[i] = he.matrix_world.inverted() @ (rig.matrix_world @ rig.pose.bones['Hand.R'].head)
            P, Q = jar_ways(P, Q, action_matrices(ja, jt, range(1, n_ + 1)), wrist, f0)
        key_pose(obj('HND_eye'), FR, P, Q)
        for n in h:
            o = obj(n)
            if o.type == 'MESH': o.visible_glossy = False; key_hide(o, [(a, min(b, F_GONE) if a == f_(T_JAR) and n.split('.')[0].endswith('_L') else b) for a, b in spans], N)
        # the jar: on its shelf, in her hands, in the cupboard. one baked path in world space
        ja = bpy.data.actions.get('HND_take_jar__jar'); jt = bpy.data.objects.get('HND_jar_target')
        E = lambda i: Matrix.Translation(Vector(P[i])) @ Quaternion(Q[i]).to_matrix().to_4x4()
        if ja and jt:
            f0 = f_(T_JAR); n_ = int(ja.frame_range[1]); J = action_matrices(ja, jt, range(1, n_ + 1)); pose = []
            for i in range(N + 1):
                k = min(max(i - f0, 0), n_ - 1); lo, hi = f_(T_JAR + JAR_N['lift_off']) - f0, f_(T_JAR + JAR_N['set_down']) - f0
                pose.append(E(F_TAKE) @ J[0] if k <= lo - 2 else (E(F_PUT) @ J[-1] if k >= hi else E(i) @ J[k]))
            root, Pj = local_copy('PRP_marmalade', T, '_J'); key_pose(root, FR, np.array([m.translation[:] for m in pose]), np.array([m.to_quaternion()[:] for m in pose]))
            st_ = [(pose[i + 1].translation - pose[i].translation).length * FPS for i in range(f0, f0 + n_)]; info['jar top speed m/s'] = round(max(st_), 2); info['jar at rest'] = [tuple(round(x, 3) for x in pose[0].translation), tuple(round(x, 3) for x in pose[-1].translation)]
            for q in list(Pj.values()): q.visible_glossy = True
    s_ = app('sleeves', 'SLV_alice')
    if s_ and h:
        e = obj('SLV_eye'); e.parent = obj('HND_eye'); e.matrix_parent_inverse = Matrix.Identity(4); e.matrix_basis = Matrix.Identity(4)
        for n in s_:
            o = obj(n)
            if o.type != 'MESH': continue
            o.visible_glossy = False
            for cn, (a, b) in CLIP.items():
                if f"SLV_{cn.replace('HND_', '')}_" in n:
                    key_hide(o, [(f_(a), min(f_(b), F_GONE) if cn == 'HND_take_jar' and n.split('.')[0].endswith('_L') else f_(b))], N)
                    if cn in ('HND_drift', 'HND_brace'):
                        w = np.arange(f_(33.9), f_(35.4)); sx = 1 if n.split('.')[0].endswith('_L') else -1
                        for i in range(3): key(o, 'location', w, FLING[w] * FLING_DIR[i] * (sx if i == 0 else 1), i)
                    for m in o.modifiers:
                        if m.type == 'MESH_SEQUENCE_CACHE':
                            m.cache_file.override_frame = True; L_, F_, V_ = 360, [], []; loop = cn in ('HND_rest', 'HND_drift'); i = 0
                            while True:                  # cache frame 1 = clip frame 1; the loops jump back within a fiftieth of a frame (Blender merges keys closer than a hundredth), so motion blur never sees it
                                n_ = min(L_, f_(b) - f_(a) - i) if loop else f_(b) - f_(a); F_ += [f_(a) + i + (0.02 if i else 0), f_(a) + i + n_]; V_ += [1.0 + (0.02 if i else 0), 1.0 + n_]; i += n_
                                if i >= f_(b) - f_(a): break
                            key(m.cache_file, 'frame', F_, V_)
        for n in h:
            if 'sleeve' in n: obj(n).hide_render = True; obj(n).animation_data_clear()
    print('ALICE', info)


def settle_heap():
    """no leaf or stick may stand through her sleeves, her hands or the watch: each one is lowered until it is clear, or taken away"""
    from mathutils.bvhtree import BVHTree
    trees = []; near = []
    for t_, what in ((35.47, ('DRS_',)), (35.60, ('DRS_',)), (35.75, ('SLV_', 'HND_', 'DRS_')), (36.3, ('SLV_', 'HND_')), (36.95, ('SLV_', 'HND_'))):
        sc.frame_set(f_(t_)); dg = bpy.context.evaluated_depsgraph_get(); V, F = [], []
        for o in list(C['alice'].all_objects) + [q for q in C['bottom'].all_objects if q.name.startswith('CLK_') and t_ > 35.7]:      # the watch lies open on top as well
            if o.type != 'MESH' or o.hide_render or o.hide_viewport or not o.name.startswith(what + ('CLK_',)): continue
            ev = o.evaluated_get(dg); me = ev.to_mesh(); k = len(V); mw = ev.matrix_world; V += [mw @ v.co for v in me.vertices]; F += [[i + k for i in p.vertices] for p in me.polygons]; ev.to_mesh_clear()
        if F: trees.append(BVHTree.FromPolygons(V, F)); near.append(np.array(V)[::25])
    if not trees: return
    near = np.concatenate(near); low = gone = 0
    def clear(co, F, dz): t = BVHTree.FromPolygons([Vector((c[0], c[1], c[2] - dz)) for c in co], F); return not any(t.overlap(b) for b in trees)
    for e in list(C['bottom'].objects):
        heap = (e.name.endswith('_H') or '_H.' in e.name) and e.type == 'MESH' and 'core' not in e.name; thrown = e.instance_collection is not None and e.instance_collection.name.startswith('ERT_leaf')
        if not (heap or thrown): continue
        sc_f = e.matrix_world if heap else Matrix.LocRotScale(e.location, e.rotation_quaternion if e.rotation_mode == 'QUATERNION' else e.rotation_euler, e.scale)
        if np.min(np.linalg.norm(near[:, :2] - np.array(sc_f.translation[:2]), axis=1)) > 0.20: continue
        co, F = [], []
        for m_, mw in ([(e.data, sc_f)] if heap else [(o.data, sc_f @ o.matrix_world) for o in e.instance_collection.all_objects if o.type == 'MESH']):
            k = len(co); co += [mw @ v.co for v in m_.vertices]; F += [[i + k for i in p.vertices] for p in m_.polygons]
        dz = 0.0
        while dz < 0.10 and not clear(co, F, dz): dz += 0.007
        if dz == 0: continue
        if heap and dz < 0.10: m = e.matrix_world.copy(); m.translation.z -= dz; e.matrix_world = m; low += 1
        else: e.animation_data_clear(); e.hide_render = True; e.hide_viewport = True; gone += 1
    print('HEAP lowered', low, 'taken away', gone, round(time.time() - T0, 1))


def render_settings():
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = 128; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02; cy.adaptive_min_samples = 24
    cy.max_bounces = 7; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 6; cy.transparent_max_bounces = 14; cy.volume_bounces = 0; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 3.0; cy.sample_clamp_direct = 0; cy.blur_glossy = 1.0; cy.use_light_tree = True; cy.light_sampling_threshold = 0.004
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5; sc.render.motion_blur_position = 'CENTER'; sc.render.use_persistent_data = True
    sc.render.resolution_x = 2560; sc.render.resolution_y = 1440; sc.view_settings.view_transform = 'AgX'; sc.render.film_transparent = False
    sc.render.use_simplify = True; cy.texture_limit_render = '2048'
    sc.world.mist_settings.start = 0; sc.world.mist_settings.depth = 70; sc.world.mist_settings.falloff = 'LINEAR'


for v, a, m in (('LAMPV_table', 'LMP_table_brass', 3.0), ('LAMPV_finger', 'LMP_finger', 4.5), ('LAMPV_moderator', 'LMP_moderator', 3.0), ('LAMPV_lantern', 'LMP_lantern', 4.0), ('LAMPV_hanging', 'LMP_hanging', 2.2), ('LAMPV_bracket', 'LMP_bracket', 1.5), ('LAMPV_mouth', 'LMP_bracket', 4.5), ('LAMPV_iron', 'LMP_iron', 8.0)): lamp_variant(v, a, m)
build_shell(); print('shell', round(time.time() - T0, 1))
build_top(); build_pantry(); print('pantry', round(time.time() - T0, 1))
build_library(); print('library', round(time.time() - T0, 1))
build_clocks(); print('clocks', len(CLOCK_MOVES), round(time.time() - T0, 1))
build_lamps(); build_float(); build_watch(); build_bottom(); build_fill(); static_glow(); CAMP, CAMQ, CAMF = build_camera()
if '--no-alice' not in argv: build_alice(); settle_heap(); cloth.creases(); cloth.weave(); cloth.tune(4.0, 2.2); cloth.skin(1.25, 45, .42, .32)
render_settings()
np.savez_compressed(OUT.replace('.blend', '_glow.npz'), P=np.array([g[0] for g in GLOW], np.float32), E=np.array([g[1] for g in GLOW], np.float32), C=np.array([g[2] for g in GLOW], np.float32), cam_p=np.asarray(CAMP), cam_q=np.array([list(x) for x in CAMQ]), focus=np.asarray(CAMF))
print('GLOW', len(GLOW), 'lights')
print('MISSING', sorted(kit.MISSING))
print('OBJECTS', len(bpy.data.objects), 'LIGHTS', sum(o.type == 'LIGHT' for o in bpy.data.objects))
bpy.ops.wm.save_as_mainfile(filepath=OUT + '.tmp.blend', compress=False); os.replace(OUT + '.tmp.blend', OUT); print('SAVED', OUT, round(time.time() - T0, 1), 's')
