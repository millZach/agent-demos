"""Rows of small pictures of the sock from the film's camera (plain shapes, quick).
  blender -b -P sock_rows.py -- <a.npz | sock_move> <out.jpg> <columns> <zoom: film | metres across> <width> <second> ... | from:to:per_second"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if os.environ.get('SOCKDIR'): sys.path.insert(0, os.environ['SOCKDIR'])          # look at sock/new before it is put in place
import bpy, numpy as np, kit, sock
from mathutils import Matrix
import line_move as line
from curve import Curve
ROOT = os.environ.get('ATEASE', '/work/atease')
q = sys.argv[sys.argv.index('--') + 1:]
INS = os.environ.get('INSERT')                                                          # INSERT=1: the seconds are u of the insert, the rope stands at 14.20
src, out, cols, zoom, W = q[0], q[1], int(q[2]), q[3], int(q[4])
T = []
for k in q[5:]:
    if ':' in k:
        a, b, n = (float(x) for x in k.split(':')); T += [a + i / n for i in range(int(round((b - a) * n)) + 1)]
    else: T.append(float(k))
if src == 'sock_move':
    import sock_move as sm
    cloth, pins = sm.cloth, sm.pins
    if INS: cloth, pins = sm.insert, lambda u: [('old', sm.insert_pins(u)['old_spring'][0], 1.45, True)]
else:
    d = np.load(src); Z = {k: d[k] for k in d.files}
    cloth = lambda t: Z['P'][int(np.clip(round((t - Z['T'][0]) * 60), 0, len(Z['P']) - 1))].astype(float)
    def pins(t):
        if INS or T[0] < 20 and 'T2' not in Z: return [('old', Z['pin'][int(np.clip(round((t - Z['T'][0]) * 60), 0, len(Z['P']) - 1))], 1.45, True)]
        i = int(np.clip(round((t - Z['T'][0]) * 60), 0, len(Z['P']) - 1)); r = []
        if 'T2' in Z:
            r.append(('old', Z['pin'][i], float(Z['open'][i]), t < 15.))
            for n in ('old_L', 'old_R', 'old_spring'):
                j = int(round((t - 15.) * 60)); r.append((n, Z[n][min(max(j, 0), len(Z[n]) - 1)], 1.45, t >= 15.))
        else: r.append(('new', Z['pin'][i], float(Z['open'][i]), True))
        return r
p = ROOT + '/flow/camera2.json'; C = json.load(open(p if os.path.exists(p) else ROOT + '/flow/camera.json'))
if INS: C = [dict(c, t=c['u']) for c in json.load(open(ROOT + '/flow/insert.json'))]
else: C = [c for c in C if c['t'] > 14.2 - 1e-6] if min(T) > 14.19 else C
S = Curve([c['t'] for c in C], [[*c['pos'], *c['target'], c['lens']] for c in C])
try:
    import heron_move; tip = heron_move.tip; PP, PF = heron_move.tip_mesh()
except Exception as e: print('no finger', repr(e)); tip = None
if src != 'sock_move' and 'tip' in Z: tip = lambda t: Z['tip'][int(np.clip(round((t - Z['T'][0]) * 60), 0, len(Z['tip']) - 1))]          # a finger path of its own
sc = kit.fresh()
if not os.environ.get('CPU'): kit.use_gpu(sc)
else: sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
def mat(n, c, r=.7):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return m
RED, DARN, WOOD, STEEL, HEMP, RUB = mat('r', (.42, .012, .015)), mat('d', (.60, .22, .17)), mat('w', (.42, .38, .31)), mat('s', (.2, .2, .22), .3), mat('h', (.35, .27, .17)), mat('p', (.09, .10, .11))
def mesh(n, P, F, *ms):
    me = bpy.data.meshes.new(n); me.from_pydata(np.asarray(P).tolist(), [], np.asarray(F).tolist()); [me.materials.append(m) for m in ms]
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); return o
R, K = sock.RS, sock.CS
SF = [(i * K + j, i * K + (j + 1) % K, (i + 1) * K + (j + 1) % K, (i + 1) * K + j) for i in range(R) for j in range(K)]
so = mesh('sock', cloth(T[0]), SF, RED, DARN)
darn = [int(.50 * R <= i < .655 * R and abs((j + .5) / K - .5) < .22) for i in range(R) for j in range(K)]
so.data.polygons.foreach_set('material_index', darn)
m = so.modifiers.new('t', 'SOLIDIFY'); m.thickness, m.offset = .0045, 0.
KK = kit.Kit(1, 'P'); kit.MAKERS['pinwood'] = lambda: WOOD
def pin(n):
    r = sock.clothespin(KK, n, 0.); bpy.context.view_layer.update(); return {c.name.split('.')[0].rsplit('_', 1)[1]: c for c in r.children}
OLD, NEW = pin('old'), pin('new')
for o in (*OLD.values(), *NEW.values()): o.parent = None
fing = mesh('finger', PP, PF, RUB) if tip else None
def half(M, s, op):
    a = math.radians(op * 7.5) * s; Q = np.eye(4); Q[0, 0] = Q[2, 2] = math.cos(a); Q[0, 2], Q[2, 0] = -math.sin(a), math.sin(a); L = np.eye(4); L[2, 3] = .034; I = np.eye(4); I[2, 3] = -.034
    return M @ L @ Q @ I
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .02
kit.daylight(sc, 32, 215 if T[0] < 20 else 160)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, W * 9 // 16, 100
sc.cycles.samples, sc.cycles.use_denoising = 12, True
sc.render.use_persistent_data = False; sc.render.image_settings.file_format = 'PNG'
tmp = ROOT + f'/sock/tmp_{os.getpid()}'; os.makedirs(tmp)
rp = None
for n, t in enumerate(T):
    P = cloth(t); so.data.vertices.foreach_set('co', P.astype('f').ravel()); so.data.update()
    for o in (*OLD.values(), *NEW.values()): o.hide_render = True
    for name, M, op, vis in pins(t):
        G = NEW if name.startswith('new') else OLD
        if not vis: continue
        for part, o in G.items():
            if name in ('old', 'new') or name.endswith(part):
                o.hide_render = False; o.matrix_world = Matrix((half(M, {'L': -1, 'R': 1}.get(part, 0), op) if part != 'spring' and name in ('old', 'new') else M).tolist())
    if rp: bpy.data.objects.remove(rp)
    x = np.linspace(-11.7, 11.7, 700); v = []
    for f_ in (line.strand, line.back):
        for yy in (-.6, .6):
            y, z = f_(x, yy, 14.2 if INS else t); v.append(np.stack([x, y, z], 1))
    a = np.arange(8) / 8 * 2 * math.pi; ring = np.stack([0 * a, np.cos(a) * .0042, np.sin(a) * .0042], 1)
    V = np.concatenate([(w[:, None] + ring).reshape(-1, 3) for w in v]); F = [(l * 5600 + i * 8 + j, l * 5600 + i * 8 + (j + 1) % 8, l * 5600 + (i + 1) * 8 + (j + 1) % 8, l * 5600 + (i + 1) * 8 + j) for l in range(4) for i in range(699) for j in range(8)]
    rp = mesh('rope', V, F, HEMP)
    if fing: fing.matrix_world = Matrix(np.asarray(tip(t)).tolist()); fing.hide_render = bool(INS) or not 19 < t < 56
    k = S(t); pos, tar, lens = k[:3], k[3:6], float(k[6])
    if zoom != 'film':
        c = P.mean(0)
        if zoom[0] == 'p': c = [M for _, M, _, v_ in pins(t) if v_][0][:3, 3] + np.array([0, 0, -.02])
        tar = c; lens = 36 * np.linalg.norm(c - pos) / float(zoom.strip('p'))
    f = tar - pos; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1.)); r /= np.linalg.norm(r); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = r, np.cross(r, f), -f, pos
    co.matrix_world = Matrix(M.tolist()); cam.lens = min(lens, 4000)
    sc.render.filepath = f'{tmp}/{n:04d}.png'; bpy.ops.render.render(write_still=True)
import subprocess
subprocess.check_call(['python3', '-c', '''
import sys, os
from PIL import Image, ImageDraw
tmp, out, cols, W, *T = sys.argv[1:]; cols, W = int(cols), int(W)
h = W * 9 // 16; rows = (len(T) + cols - 1) // cols; A = Image.new("RGB", (cols * W, rows * h))
for n, t in enumerate(T):
    f = f"{tmp}/{n:04d}.png"; im = Image.open(f).convert("RGB"); ImageDraw.Draw(im).text((4, 3), t, fill=(0, 0, 0)); A.paste(im, (n % cols * W, n // cols * h)); im.close(); os.remove(f)
os.rmdir(tmp); A.save(out, quality=88); print("ROWS", out, A.size)
''', tmp, out, str(cols), str(W), *[f'{t:.2f}' for t in T]], env={k: v for k, v in os.environ.items() if not k.startswith('PYTHON')})
