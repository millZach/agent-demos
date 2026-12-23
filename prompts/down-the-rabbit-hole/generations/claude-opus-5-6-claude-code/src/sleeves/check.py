"""Does any skin above the wrist show, and does the cuff cut the hand?   bl check.py <action> ... [--step 10] [--png frame]
From points of the real arm skin (from 3.3 cm above the wrist crease up) a ray goes straight out: it must meet cloth. In the cuff the skin must stay inside the band."""
import bpy, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, shape as S
from mathutils.bvhtree import BVHTree
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; step = int(argv[argv.index('--step') + 1]) if '--step' in argv else 10; SD = argv[argv.index('--sides') + 1] if '--sides' in argv else 'RL'; acts = [a for a in argv if not a.startswith('--') and not a.isdigit() and a not in ('R', 'L', 'RL')]
bpy.ops.wm.open_mainfile(filepath='/root/work/alice/assets/hands.blend'); sc = bpy.context.scene; rig = bpy.data.objects['HND_rig']; HS = {}
for o in list(bpy.data.objects):
    if 'sleeve' in o.name: bpy.data.objects.remove(o)
for s in 'RL':
    v = np.empty(3 * len(bpy.data.objects['HND_hand_' + s].data.vertices), 'f4'); bpy.data.objects['HND_hand_' + s].data.vertices.foreach_get('co', v); d = v.reshape(-1, 3)[:, 1] + .36; r = np.random.default_rng(1); print('skin of', s, 'ends', round(float(d.max()), 4)); i = np.where((d > -.004) & (d < .40))[0]; HS[s] = r.choice(i, 2200, replace=False)
for act in acts:
    a = bpy.data.actions['HND_' + act]; rig.animation_data.action = a
    if a.slots and rig.animation_data.action_slot is None: rig.animation_data.action_slot = a.slots[0]
    G = {s: geo.Sleeve(act, s) for s in SD}; bad = {'R': {}, 'L': {}}; slim = {'R': {}, 'L': {}}; inner = {'R': [], 'L': []}; far = {}; worst = {'R': (9,), 'L': (9,)}; cut = {'R': [], 'L': []}
    for f in range(1, G[SD[0]].N + 1, step):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for s in SD:
            g = G[s]; o = bpy.data.objects['HND_hand_' + s].evaluated_get(dg); v = np.empty(3 * len(o.data.vertices), 'f4'); o.data.vertices.foreach_get('co', v); mw = np.array(o.matrix_world); v = v.reshape(-1, 3)[HS[s]] @ mw[:3, :3].T + mw[:3, 3]
            lo = np.array(rig.matrix_world @ rig.pose.bones['Forearm_lo.' + s].matrix); W = np.array(rig.matrix_world @ rig.pose.bones['Hand.' + s].matrix)[:3, 3]; y = lo[:3, 1]; h = -(v - W) @ y; c = W - h[:, None] * y; R = v - c; rr = np.linalg.norm(R, axis=1); D = R / rr[:, None]
            tt = np.degrees(np.arctan2(R @ lo[:3, 0] * (1 if s == 'R' else -1), R @ lo[:3, 2])); q_ = np.where(h > .15)[0]; j = q_[rr[q_].argmax()]; far[s] = max(far.get(s, (0,)), (round(float(rr[j]) * 1000, 1), round(float(h[j]), 3), int(tt[j])))
            thin = c + R * np.where(h > .019, .68, 1.)[:, None]                # the film makes the arm inside the sleeve 32 % thinner
            V = g.verts(f); q = g.F; clo = BVHTree.FromPolygons(V.tolist(), q[g.mi != 3].tolist()); band = BVHTree.FromPolygons(V.tolist(), q[(g.mi == 1) | (g.mi == 2)].tolist())
            A = V[-(len(geo.AS) * geo.NA + len(geo.CAP) * S.NU):-len(geo.CAP) * S.NU].reshape(-1, geo.NA, 3); mid = A.mean(1, keepdims=True); dd = S.unit(A - mid)      # the hidden inner arm must stay hidden
            n_ = sum(clo.ray_cast(Vector(p_), Vector(d_), .6)[0] is None for p_, d_ in zip(A[1:].reshape(-1, 3), dd[1:].reshape(-1, 3))); inner[s] += [f] * (n_ > 0)
            for k in np.where(h > .033)[0]:
                if clo.ray_cast(Vector(v[k] - D[k] * .0002), Vector(D[k]), .60)[0] is None: bad[s].setdefault(f, []).append(round(float(h[k]), 3))
                if clo.ray_cast(Vector(thin[k] - D[k] * .0002), Vector(D[k]), .60)[0] is None: slim[s].setdefault(f, []).append(round(float(h[k]), 3))
            for k in np.where((h > .004) & (h < .030))[0]:
                x = band.ray_cast(Vector(c[k]), Vector(D[k]), .06)
                if x[0] is not None: cut[s].append(x[3] - rr[k]); worst[s] = min(worst[s], (float(x[3] - rr[k]) * 1000, f, round(float(h[k]), 3), int(tt[k])))
    for s in SD: print('CHECK', act, s, 'frames with bare skin above the wrist:', {f: (len(b), min(b), max(b)) for f, b in bad[s].items()} or 'none', '; with the thinner arm of the film:', {f: (len(b), min(b), max(b)) for f, b in slim[s].items()} or 'none', '; inner arm out at frames', inner[s] or 'none', '| band to skin: nearest %.1f mm, inside the band on %.2f%% of points' % (min(cut[s]) * 1000, 100 * np.mean(np.array(cut[s]) < 0)), 'worst (mm, frame, height, angle)', worst[s], '| widest skin near the elbow (mm, height, angle)', far[s], flush=True)
