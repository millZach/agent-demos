"""the real giants around our tree -> share/green_giants.blend: collections green_giant_00 .. with light boughs (instances), green_giant_00_hi with real ones; foot at the origin"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from green_bpy import *
import green_lib as Lb, green_trees as T, green_airy as AI
from green_today import limb_mat
from green_mesh import quat
A = argv(); import green_bpy; green_bpy.SMALL = True; clean(); d = np.load('crown_giants_open.npz'); n = len(d['rows']); lm, bm = limb_mat(), giant_mat(); hi = Lb.units('seqold', 1); lo = Lb.units('seqold', 0)
SCARS = {9: [(np.radians(-28), 1.9, 7.2), (np.radians(-101), .9, 3.4)], 11: [(np.radians(-88), 1.5, 5.0), (np.radians(40), 2.1, 6.)], 4: [(np.radians(-120), .8, 3.2)]}                    # seen from the last camera (-1.5, -84)
for k in ([int(v) for v in A['only'].split(',')] if 'only' in A else range(n)):
    tr = {q: d[f'{k}_t{q}'] for q in 'vfc'}; wd = {q: d[f'{k}_w{q}'] for q in 'vfc'}; bo = {x: d[f'{k}_b{x}'] for x in ('pos', 'R', 'scl', 'idx', 'tint', 'brown')}; bo['tint'] = AI.shade(bo); wd = G.join([wd, T.top_wood(min(float(np.asarray(tr['v'])[:, 2].max()) / .955, (AI.crown_top(bo) - .5) / .988), k)]); x_, y_ = d['rows'][k][:2]; near_ = np.hypot(x_ + 1.5, y_ + 84.) < 60; kt = [T.rooted(*T.giant_trunk(tr, 28, gr, k, scars=SCARS.get(k)), gr[0], k) for gr in ((72, 60), (480, 420) if near_ else (200, 150))]; al, ah = [mesh(f'green_giant_{k:02d}_trunk' + '_f' * i, x[0], bm, True, x[1]) for i, x in enumerate(kt)]; b = mesh(f'green_giant_{k:02d}_wood', wd, lm, True); q = bo; Q = quat(q['R'])
    for tag, u in (('', lo), ('_hi', hi)):
        C = coll(f'green_giant_{k:02d}{tag}', hide=True); C.use_fake_user = True; a = ah if tag else al; obj(f'green_giant_{k:02d}_trunk{tag}', a, C); obj(b.name + tag, b, C); instancer(f'green_giant_{k:02d}_green{tag}', C, u, q['pos'], Q, q['scl'], q['idx'] % 6, q['tint'], q['brown'])
if 'only' in A: import runpy; sys.argv += ['x']; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'green_giantlook.py')).read()); sys.exit()
p = '/root/work/holdstill/share/green_giants.blend'; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); print(n, 'giants', os.path.getsize(p) // 2 ** 20, 'MB')
