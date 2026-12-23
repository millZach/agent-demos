"""Checks on world 2's finished geometry, run when W2_CHECK=1 is set: nothing inside the drop, nothing between the camera and the drop, everything inside the sky globe."""
from base import *
def run(W):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); near, far, tri, ni, cache = [], [], 0, 0, {}
    for it in dg.object_instances:
        ob = it.object
        if ob.type != 'MESH' or not len(ob.data.vertices) or ob.name.startswith(('W2_shafts',)): continue
        k = ob.data.name
        if k not in cache: v = np.empty(len(ob.data.vertices) * 3, 'f4'); ob.data.vertices.foreach_get('co', v); cache[k] = v.reshape(-1, 3)
        M = np.array(it.matrix_world); v = cache[k]; c = (v.min(0) + v.max(0)) / 2; rad = np.linalg.norm(v - c, axis=1).max() * np.linalg.norm(M[:3, :3], axis=0).max(); p = M[:3, :3] @ c + M[:3, 3]; ni += 1; tri += len(ob.data.polygons)
        if np.linalg.norm(p) - rad < 3.5: near.append((ob.name, v @ M[:3, :3].T + M[:3, 3]))
        if np.linalg.norm(p) + rad > 39.0: q = np.linalg.norm(v @ M[:3, :3].T + M[:3, 3], axis=1).max(); far.append((round(float(q), 2), ob.name))
    r = {}
    for n, P in near: r[n] = min(r.get(n, 9), float(np.linalg.norm(P, axis=1).min()))
    print('CHECK instances', ni, 'faces shown', tri); print('CHECK closest to the origin', sorted((round(v, 4), n) for n, v in r.items())[:6]); print('CHECK furthest out', sorted(far)[-4:])
    names = [n for n, _ in near]; P = np.concatenate([p for _, p in near]); own = np.concatenate([np.full(len(p), j) for j, (_, p) in enumerate(near)])
    for f in range(262, 452, 6):
        fr, i, u = state(f); d = R * math.exp(-u * LN); e = cam_dir(fr['az'], fr['el']); q = P - d * e; s = -(q @ e); off = np.linalg.norm(q + s[:, None] * e, axis=1); rc = RC * 1.01
        hit = (s > 0) & (s < math.sqrt(max(d * d - rc * rc, 0))) & (off < s * rc / math.sqrt(max(d * d - rc * rc, 1e-9)) * .995) & (np.linalg.norm(q, axis=1) < d)
        if hit.any() and (f - 262) % 24 == 0: h = P[hit]; print(f'CHECK frame {f}: in front of the drop:', {names[j]: int(c) for j, c in zip(*np.unique(own[hit], return_counts=True))}, 'height %.3f to %.3f' % (h[:, 2].min(), h[:, 2].max()), 'at most %.3f from the axis' % np.hypot(h[:, 0], h[:, 1]).max(), 'nearest to the middle of the drop (0 middle, 1 edge): %.2f' % (off[hit] / (s[hit] * rc / math.sqrt(d * d - rc * rc))).min())
    for n in ('W2_hanger', 'W2_case', 'W2_bowl'):          # nothing new may stand in the camera's way or between it and the centre
        o = bpy.data.objects[n]; v = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); bad = np.concatenate([W.clear(v[k:k + 20000], .3) for k in range(0, len(v), 20000)]); print('CHECK', n, len(v), 'points, in the way:', int(bad.sum()), 'furthest out %.2f' % np.linalg.norm(v, axis=1).max())
    print('CHECK done', flush=True)

def motion(W, tick):
    """The tick, read back from the objects themselves: tooth steps per frame, and whether touching floor wheels turn opposite ways at the same rim speed."""
    J = [(o, r) for o, _, r in W.spin if r and o.name not in W.orient and not o.name.startswith('W2_shade')]; A = []; rate = np.array([r for _, r in J])
    for f in range(300, 331): tick(FR[f], .4); A.append([o.rotation_euler.z for o, _ in J])
    bpy.context.view_layer.update(); S = np.diff(np.array(A), axis=0) / rate
    print('MOTION floor wheels', len(J), 'biggest step %.2f teeth, most backward %.3f, spread between wheels %.5f' % (S.max(), S.min(), (S.max(1) - S.min(1)).max())); print('MOTION teeth moved per frame, 300 on:', np.round(S[:, 0], 2).tolist())
    import world2 as w2; D = {o.name[3:]: (np.array(o.matrix_world.translation[:2]), o.matrix_world.to_scale()[0], r) for o, r in J}; pr = w2.AR * 8 / 48; n = bad = 0; gap = sp = 0.0
    def pair(a, b, ka=1.0, kb=1.0):            # ka, kb: pitch radius of this tier at scale 1
        nonlocal n, bad, gap, sp
        if a not in D or b not in D: return
        (ca, sa, ra), (cb, sb, rb) = D[a], D[b]; Ra, Rb = sa * ka, sb * kb; g = abs(np.hypot(*(ca - cb)) / (Ra + Rb) - 1); e = abs(ra * Ra + rb * Rb) / abs(ra * Ra); gap, sp = max(gap, g), max(sp, e); n += 1; bad += g > .002 or e > .002
    for m in range(5):
        for k in range(1, 13): pair(f'w{m}_{k}', f'p{m}_{k}', 1, pr); pair(f'p{m}_{k}', f'w{m}_{k + 1}', pr * w2.Q, 1); pair(f'w{m}_{k}', f's{m}_{k}')
        cw = [q for q in D if abs(abs(D[q][2]) - 2 * math.pi / 140) < 1e-9]
        for q in cw: pair(f'w{m}_1', q, 1, w2.AR * w2.R0 * w2.Q * 140 / 48 / D[q][1])
    print('MOTION meshing pairs', n, 'failing', bad, 'worst distance error %.5f' % gap, 'worst rim speed error %.5f (0 = opposite ways at the same speed)' % sp, flush=True)
    def phase(a, b, Na, Nb):          # where two wheels touch, a tooth of one must face a gap of the other: 0 = perfect, .5 = tooth on tooth
        A_, B_ = (np.array(bpy.data.objects[q].matrix_world) for q in (a, b)); d = B_[:3, 3] - A_[:3, 3]; la, lb = np.linalg.inv(A_[:3, :3]) @ d, np.linalg.inv(B_[:3, :3]) @ -d
        f_ = (math.atan2(la[1], la[0]) * Na + math.atan2(lb[1], lb[0]) * Nb) / (2 * math.pi) - .5; return abs(f_ - round(f_)), np.linalg.norm(d) / (np.linalg.norm(A_[:3, 0]) + np.linalg.norm(B_[:3, 0]))
    sides_ = [(f'W2_w{m}_{k}', f'W2_s{m}_{k}', 48, 36) for m in range(5) for k in range(1, 13) if f'W2_s{m}_{k}' in bpy.data.objects]
    for name, prs in (('wall', W.mesh_pairs), ('floor side', sides_)):
        q = []
        for f in (268, 275, 283, 340, 347, 355): tick(FR[f], .4); bpy.context.view_layer.update(); q += [phase(*p) for p in prs]
        q = np.array(q); print(f'MOTION {name} pairs', len(prs), 'worst tooth error %.4f of a tooth' % q[:, 0].max(), 'distance over radii %.4f to %.4f' % (q[:, 1].min(), q[:, 1].max()), flush=True)
    tr = bpy.data.objects[[o.name for o in W.col.objects if o.name.startswith('W2_trams')][0]].data; n = len(tr.vertices)
    for a, b in ((268, 284), (340, 356)):
        Z = []
        for f in range(a, b): tick(FR[f], .4); P = np.empty(n * 3, 'f4'); tr.vertices.foreach_get('co', P); sc_ = np.empty(n * 3, 'f4'); tr.attributes['i_scale'].data.foreach_get('vector', sc_); P = P.reshape(-1, 3); Z.append((np.array([o.rotation_euler.z for o in W.swing]), np.array([o.rotation_euler.z for o, _ in W.forks]), P / np.linalg.norm(P, axis=1)[:, None].clip(1e-6), np.linalg.norm(P, axis=1), sc_.reshape(-1, 3)[:, 0] / np.linalg.norm(P, axis=1)))
        dd = [np.abs(np.diff(np.array([z[k] for z in Z]), axis=0)) for k in range(5)]; far = np.linalg.norm(dd[2], axis=2); jump = far > .05
        print(f'MOTION frames {a}-{b - 1}: balance at most %.1f deg a frame, fork %.1f deg, trams %.4f of their distance, %d tram jumps, size change of a jumping tram %.4f' % (math.degrees(dd[0].max()), math.degrees(dd[1].max()), far[~jump].max(), int(jump.sum()), float(dd[4][jump].max()) if jump.any() else 0), flush=True)
