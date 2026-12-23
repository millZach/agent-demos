"""How far the cloth stands off the skin round the wrist and lower forearm, every skin point, every frame.
bl clear.py <action> ... [--sides R] [--frames 211,212] [--full]      the arm is thinned inside the sleeve as in the film; --full: also with the hands as they are"""
import bpy, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, shape as S
from mathutils.bvhtree import BVHTree
from mathutils import Vector


class Hands:
    def __init__(s, thin=True):
        bpy.ops.wm.open_mainfile(filepath='/root/work/alice/assets/hands.blend'); s.sc = bpy.context.scene; s.rig = bpy.data.objects['HND_rig']; s.pick = {}
        for o in list(bpy.data.objects):
            if 'sleeve' in o.name: bpy.data.objects.remove(o)
        sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
        for d in 'RL':                                           # as src/film/build.py, build_alice
            o = bpy.data.objects['HND_hand_' + d]; B = s.rig.data.bones; wrist, elbow = np.array(B['Hand.' + d].head_local), np.array(B['Forearm_up.' + d].head_local); ax = (elbow - wrist) / np.linalg.norm(elbow - wrist); Mx = np.array(s.rig.matrix_world.inverted() @ o.matrix_world); Mi = np.linalg.inv(Mx)
            for blk in [o.data.vertices] + ([k.data for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []):
                co = np.empty(len(blk) * 3, 'f4'); blk.foreach_get('co', co); v = (np.c_[co.reshape(-1, 3), np.ones(len(blk))] @ Mx.T)[:, :3]; u = (v - wrist) @ ax
                if d not in s.pick: s.pick[d] = np.where(u > .002)[0]; s.u = u
                if thin: mid = wrist + u[:, None] * ax; v = mid + (v - mid) * (1 - .32 * sm((u - .014) / .022))[:, None]; blk.foreach_set('co', (np.c_[v, np.ones(len(v))] @ Mi.T)[:, :3].astype('f4').ravel())
            o.data.update()

    def act(s, a):
        a = bpy.data.actions['HND_' + a]; s.rig.animation_data_create(); s.rig.animation_data.action = a
        if a.slots and s.rig.animation_data.action_slot is None: s.rig.animation_data.action_slot = a.slots[0]

    def skin(s, d):
        """skin points past the cuff edge in eye space, their normals, wrist position, lower forearm axes"""
        dg = bpy.context.evaluated_depsgraph_get(); o = bpy.data.objects['HND_hand_' + d].evaluated_get(dg); me = o.data; n = len(me.vertices); v = np.empty(3 * n, 'f4'); me.vertices.foreach_get('co', v); mw = np.array(o.matrix_world); p = s.pick[d]
        v = v.reshape(-1, 3)[p] @ mw[:3, :3].T + mw[:3, 3]; P = lambda b: np.array(s.rig.matrix_world @ s.rig.pose.bones[b + '.' + d].matrix); return v, P('Hand')[:3, 3], P('Forearm_lo')[:3, :3]


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]; opt = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d; sides = opt('--sides', 'RL'); fr = opt('--frames'); acts = [a for a in argv if a in ('rest', 'reach_up', 'take_jar', 'drift', 'brace')]
    for thin in ((True, False) if '--full' in argv else (True,)):
        H = Hands(thin)
        for a in acts:
            H.act(a); G = {d: geo.Sleeve(a, d) for d in sides}; bad = {d: {} for d in sides}; low = {d: (9e9,) for d in sides}
            for f in ([int(x) for x in fr.split(',')] if fr else range(1, G[sides[0]].N + 1)):
                H.sc.frame_set(f)
                for d in sides:
                    g = G[d]; V = g.verts(f); v, W, lo = H.skin(d); M = g.m['cuff'][min(g.skip + f - 1, int(g.m['F']) - 1)]; C = M[:3, :3].copy(); O = M[:3, 3].copy()
                    if d == 'L': C[0] *= -1; O[0] *= -1
                    y = lo[:, 1]; h = -(v - W) @ y; hc = -(v - O) @ C[:, 1]; k = np.where((hc > .0085) & (h < .10))[0]; q = v[k]; c = W - h[k, None] * y; R = q - c; rr = np.linalg.norm(R, axis=1); D = R / rr[:, None]
                    t = BVHTree.FromPolygons(V.tolist(), g.F[g.mi != 3].tolist()); gap = np.full(len(k), 9.)
                    for i in range(len(k)):
                        x = t.ray_cast(Vector(c[i]), Vector(D[i]), .12)
                        if x[0] is not None: gap[i] = x[3] - rr[i]
                        else: gap[i] = -9.
                    b = gap < 0; j = gap.argmin(); ang = np.degrees(np.arctan2(D @ lo[:, 0] * (1 if d == 'R' else -1), D @ lo[:, 2]))
                    if gap[j] < low[d][0]: low[d] = (gap[j], f, round(float(h[k][j]), 3), int(ang[j]))
                    if b.any(): bad[d][f] = (int(b.sum()), round(float(h[k][b].min()), 3), round(float(h[k][b].max()), 3), int(np.median(ang[b])), round(float(gap.min()) * 1000, 1))
            for d in sides: print('CLEAR', a, d, 'film arm' if thin else 'hands as they are', '| nearest %.1f mm at frame %d, height %.3f, angle %d' % (low[d][0] * 1000, *low[d][1:]), '| skin outside at (points, from, to, angle, mm):', bad[d] or 'NO FRAME', flush=True)
