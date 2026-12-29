"""Numbers for both clips: ground contact, foot slide, loop seam, joint pops."""
import sys; sys.path.insert(0, '/path/to/gecko/work')
from bl import *; import numpy as np, pickle, rig, anim
wipe(); D = pickle.load(open(f'{ROOT}/work/retopo.pkl', 'rb')); ob = mesh_from('Gecko', D['V'], D['F']); ro = rig.build(ob, D); acts = anim.make(ro); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); T = D['TAG']
grp = {n: np.array([i for i, t in enumerate(T) if t[0] == n and t[1] in ('palm', 'toe')]) for n in ('armL', 'armR', 'legL', 'legR')}; tail = np.array([i for i, t in enumerate(T) if t[0] == 'skin' and isinstance(t[1], int) and t[1] >= D['TAILRING0']]); belly = np.array([i for i, t in enumerate(T) if t[0] == 'skin' and i not in set(tail)])
for name, n in (('Walk', anim.WALK_N), ('Idle', anim.IDLE_N)):
    ro.animation_data.action = acts[name]; P = []; B = []
    for f in range(1, n + 2): sc.frame_set(f); P.append(verts(ob.evaluated_get(dg).data)); B.append([np.array(ro.pose.bones[b].matrix)[:3] for b in ('forearm.L', 'forearm.R', 'shin.L', 'shin.R', 'upperarm.L', 'thigh.L')])
    P = np.array(P); B = np.array(B); print(f'== {name}: seam gap mm {np.abs(P[0] - P[-1]).max() * 1000:.4f}')
    print('lowest mm: tail %.1f belly %.1f' % (P[:, tail, 2].min() * 1000, P[:, belly, 2].min() * 1000), {k: round(P[:, g, 2].min() * 1000, 1) for k, g in grp.items()})
    d = np.linalg.norm(np.diff(P, axis=0), axis=2); print('largest per-frame move mm', (d.max() * 1000).round(1), 'at vert', T[int(d.max(0).argmax())][:3]); a = np.diff(B[..., :3, 1], axis=0); ang = np.degrees(2 * np.arcsin(np.clip(np.linalg.norm(a, axis=2) / 2, 0, 1))); print('largest joint turn per frame deg', dict(zip(('foreL', 'foreR', 'shinL', 'shinR', 'uaL', 'thL'), ang.max(0).round(1))))
    tv = np.array([i for i, t in enumerate(T) if t[0] == 'tongue']); cf = [f for f, p in zip(D['F'], D['FPART']) if p in ('body', 'mouth')]
    from mathutils.bvhtree import BVHTree; tf = [f for f, p in zip(D['F'], D['FPART']) if p == 'tongue']; hit = []
    for f in range(0, n, 2 if n < 60 else 6): hit.append(len(BVHTree.FromPolygons(P[f].tolist(), cf).overlap(BVHTree.FromPolygons(P[f].tolist(), tf))))
    print('tongue faces crossing skin, per sampled frame', hit)
    if name == 'Walk':
        v = anim.WALK_SPEED / anim.FPS
        for (c, t, sd, ph, l), k in zip(anim.LIMBS, ('armL', 'legR', 'armR', 'legL')):
            sole = [i for i in grp[k] if D['V'][i, 2] < .004 and T[i][1] == 'palm']; st = [f for f in range(n) if ((f / n - ph) % 1) < anim.DUTY * .70 and ((f / n - ph) % 1) + 1 / n < anim.DUTY * .72]
            s = np.array([(P[f + 1][sole] - P[f][sole]).mean(0) for f in st]) - [0, v, 0]; print(k, 'stance slide mm/frame', (np.abs(s[:, :2]).max() * 1000).round(2), 'foot height mm', (P[st][:, sole, 2].max() * 1000).round(1))
