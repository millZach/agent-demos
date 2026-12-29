"""Skeleton, skin weights and IK controls for the gecko."""
import numpy as np, bpy, math, gecko_sdf as G
from gecko_sdf import P, PH, rotz, norm
from mathutils import Vector, Matrix
HF, HZ = G.HF, G.HZ
def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
JAW = P(0, .312, .280)
TS = [0, .085, .170, .255, .340, .420, G.TAIL_S[-1]]
def tail_pt(s): return P(0, np.interp(s, G.TAIL_S, G.TAIL_D[:, 0]), np.interp(s, G.TAIL_S, G.TAIL_D[:, 1]))
def bones():
    B = []                                              # name, head, tail, parent, roll axis (local X wanted), deform
    X = np.array([1., 0, 0])
    B.append(('root', P(0, 0, 0), P(0, -.12, 0), None, X))
    for n, a, b, p in (('hips', P(0, -.150, .182), P(0, -.060, .192), 'root'), ('spine', P(0, -.060, .192), P(0, .040, .195), 'hips'), ('chest', P(0, .040, .195), P(0, .165, .208), 'spine'),
                       ('neck', P(0, .165, .208), P(0, .275, .255), 'chest'), ('head', P(0, .275, .255), P(0, .520, .285), 'neck'), ('jaw', JAW, P(0, .520, .222), 'head'),
                       ('tongue.01', PH(0, .330, .213), PH(0, .392, .213), 'jaw'), ('tongue.02', PH(0, .392, .213), PH(0, .450, .214), 'tongue.01'), ('tongue.03', PH(0, .450, .214), PH(0, .512, .217), 'tongue.02'), ('belly', P(0, .0, .120), P(0, .0, .040), 'spine')):
        B.append((n, a, b, p, X))
    for i in range(6): B.append((f'tail.{i+1:02d}', tail_pt(TS[i]), tail_pt(TS[i + 1]), 'hips' if i == 0 else f'tail.{i:02d}', X))
    for sd, L in ((1, 'L'), (-1, 'R')):
        m = np.array([sd, 1, 1]); M = G.eye_frame(sd); hinge = M[:, 0] * sd          # same-handed hinge so equal angles do equal things
        B.append((f'eye.{L}', G.EYE_C * m, G.EYE_C * m + M[:, 2] * .09, 'head', hinge))
        B.append((f'lid_up.{L}', G.EYE_C * m, G.EYE_C * m + M[:, 2] * .075, 'head', hinge)); B.append((f'lid_low.{L}', G.EYE_C * m, G.EYE_C * m + M[:, 2] * .06, 'head', hinge))
        for a, b, c, pts, fc, yaw, s, par in (('upperarm', 'forearm', 'hand', (G.SHO, G.ELB, G.WRI), G.HAND, G.HAND_YAW, 1.0, 'chest'), ('thigh', 'shin', 'foot', (G.HIP, G.KNE, G.ANK), G.FOOT, G.FOOT_YAW, 1.06, 'hips')):
            S, E, W = pts; fwd = rotz(yaw) @ [0, -1., 0]; ax = np.cross(E - S, W - E); ax = norm(ax) * np.sign(ax[0] if abs(ax[0]) > .3 * np.linalg.norm(ax) else ax[2]) if np.linalg.norm(ax) > 1e-9 else X
            B.append((f'{a}.{L}', S * m, E * m, par, None)); B.append((f'{b}.{L}', E * m, W * m, f'{a}.{L}', None))
            tip = np.r_[fc[:2], .018] + fwd * .045; B.append((f'{c}.{L}', W * m, tip * m, f'{b}.{L}', rotz(yaw * sd) @ X))
            for t in range(4):
                d = rotz(yaw + G.TOE_ANG[t]) @ [0, -1., 0]; o = np.r_[fc[:2], .014]
                B.append((f'{"finger" if c == "hand" else "toe"}{t+1}.{L}', (o + d * .036 * s) * m, (o + d * (G.TOE_LEN + .022) * s) * m, f'{c}.{L}', rotz((yaw + G.TOE_ANG[t]) * sd) @ X))
    return B
CHAIN = ['tail.06', 'tail.05', 'tail.04', 'tail.03', 'tail.02', 'tail.01', 'hips', 'spine', 'chest', 'neck', 'head']
def chain_weights(p):
    """position along the spine, then smooth hand-over at each joint"""
    f = -p[:, 1]; z = p[:, 2]; u = f + .45 * np.clip(f - .10, 0, .12) / .12 * (z - .235)          # rings lean with the neck
    s, _, _ = G.tail_coord(p); tb = -.155; tu = tb - s; u = np.where(f < -.12, np.minimum(u, tb) * 0 + np.where(f < tb, tu, u), u)
    J = [tb - t for t in TS[1:6]][::-1] + [tb, -.060, .040, .160, .272]; H = [.040] * 5 + [.068, .055, .055, .050, .040]
    S = [ss(j - h, j + h, u) for j, h in zip(J, H)]; W = np.zeros((len(p), len(CHAIN))); W[:, 0] = 1 - S[0]
    for k in range(1, len(CHAIN) - 1): W[:, k] = np.clip(S[k - 1] - S[k], 0, 1)
    W[:, -1] = S[-1]; return W
def weights(D):
    V, TAG, F, NB = D['V'], D['TAG'], D['F'], D['NBODY']; names = [b[0] for b in bones()]; ix = {n: i for i, n in enumerate(names)}
    W = np.zeros((len(V), len(names))); cw = chain_weights(V[:NB])
    for k, n in enumerate(CHAIN): W[:NB, ix[n]] = cw[:, k]
    nb = [set() for _ in V]
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a)
    # --- jaw
    f, z = -V[:, 1], V[:, 2]; fp, zp = -JAW[1], JAW[2]; th = np.degrees(np.arctan2(zp - z, f - fp)); jw = np.zeros(NB)
    for i in range(NB):
        t = TAG[i]; low = None
        if t[0] in ('lip', 'in'): low = {'t': 0., 'b': 1., 'c': .5}[t[1]]
        elif t[0] == 'skin' and t[1] == -1: low = float(t[2][0] > 3) if t[2][0] != 3 else float(i in D['LOW'])
        elif t[0] == 'skin' and isinstance(t[1], int) and t[1] <= 5: low = (float(6 < t[2] < 18) if t[2] not in (6, 18) else (float(i in D['LOW']) if t[1] < 5 else .5))
        elif t[0] == 'socket': low = 0.; W[i] = 0; W[i, ix['head']] = 1
        if low is None: low = float(th[i] > 0) * .9 if t[0] == 'skin' and isinstance(t[1], int) and t[1] < 9 else 0.
        k = 1 - ss(62, 138, th[i]) if low not in (.5,) else 1.
        jw[i] = low * k
    J = jw.copy()
    for _ in range(3):                                   # soften the cheek and throat, never across the lips
        for i in range(NB):
            if TAG[i][0] == 'skin' and isinstance(TAG[i][1], int) and TAG[i][1] >= 5 and TAG[i][1] < 10: J[i] = .5 * jw[i] + .5 * np.mean([jw[k] for k in nb[i] if k < NB])
        jw = J.copy()
    W[:NB] *= (1 - jw)[:, None]; W[:NB, ix['jaw']] = jw
    # --- belly jiggle
    b = .75 * np.exp(-((f[:NB] + .005) / .115) ** 2) * (1 - ss(.045, .19, z[:NB])); b *= np.array([TAG[i][0] == 'skin' for i in range(NB)]); W[:NB] *= (1 - b)[:, None]; W[:NB, ix['belly']] += b
    # --- limbs
    for nm, bn in (('armL', ('upperarm.L', 'forearm.L', 'hand.L', 'finger%d.L')), ('armR', ('upperarm.R', 'forearm.R', 'hand.R', 'finger%d.R')), ('legL', ('thigh.L', 'shin.L', 'foot.L', 'toe%d.L')), ('legR', ('thigh.R', 'shin.R', 'foot.R', 'toe%d.R'))):
        own = [i for i in range(NB) if TAG[i][0] == nm]; lw = np.zeros(NB)
        for i in own: lw[i] = 1 if TAG[i][1] != 'leg' or TAG[i][2][0] >= 0 else .62
        for _ in range(3):
            nw = lw.copy()
            for i in range(NB):
                if TAG[i][0] == 'skin' or (TAG[i][0] == nm and TAG[i][1] == 'leg' and TAG[i][2][0] == -1): nw[i] = .45 * lw[i] + .55 * np.mean([lw[k] for k in nb[i] if k < NB])
            lw = nw
        lw[lw < .03] = 0; W[:NB] *= (1 - lw)[:, None]
        for i in range(NB):
            if lw[i] <= 0: continue
            if TAG[i][0] != nm: W[i, ix[bn[0]]] += lw[i]; continue
            k, t = TAG[i][1], TAG[i][2]
            if k == 'leg': w = {-1: (1, 0, 0), 0: (.88, .12, 0), 1: (.5, .5, 0), 2: (.12, .88, 0), 3: (0, 1, 0), 4: (0, .60, .40)}[t[0]]
            else: w = (0, .06, .94) if k == 'palm' and t[0] == 't' else (0, 0, 1)
            if k == 'toe':
                m = {0: .55, 1: .95, 2: 1, 3: 1}[t[1]]; W[i, ix[bn[3] % (t[0] + 1)]] += m; W[i, ix[bn[2]]] += 1 - m
            else:
                for q, n in zip(w, bn): W[i, ix[n]] += q * lw[i]
    # --- ease the crease where the thigh, hips and tail base meet
    z_ = (1 - ss(-.10, -.05, f[:NB])) * ss(-.30, -.24, f[:NB]) * np.array([TAG[i][0] == 'skin' or (TAG[i][0] in ('legL', 'legR') and TAG[i][1] == 'leg' and TAG[i][2][0] == -1) for i in range(NB)])
    for _ in range(5): W[:NB] += (.6 * z_)[:, None] * (np.array([W[[k for k in nb[i] if k < NB]].mean(0) for i in range(NB)]) - W[:NB])
    # --- rigid shells
    for i in range(NB, len(V)):
        t = TAG[i]
        if t[0] == 'eye': W[i, ix['eye.L' if t[1] > 0 else 'eye.R']] = 1
        elif t[0].startswith('lid'): W[i, ix[('lid_up.' if t[0][3] == 'U' else 'lid_low.') + t[0][4]]] = 1
        elif t[0] == 'tongue': W[i, [ix['tongue.01'], ix['tongue.02'], ix['tongue.03']]] = [(1, 0, 0), (.75, .25, 0), (.25, .75, 0), (0, .62, .38), (0, .1, .9), (0, 0, 1), (0, 0, 1)][t[1]]
    o = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, o, 0, 1); W[W < .01] = 0; W /= W.sum(1, keepdims=True); return names, W
IK = (('upperarm', 'forearm', 'hand', 'chest'), ('thigh', 'shin', 'foot', 'hips'))
def build(ob, D, controls=True):
    names, W = weights(D); arm = bpy.data.armatures.new('GeckoRig'); ro = bpy.data.objects.new('GeckoRig', arm); bpy.context.scene.collection.objects.link(ro)
    bpy.context.view_layer.objects.active = ro; ro.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    for n, h, t, p, ax in bones():
        b = arm.edit_bones.new(n); b.head, b.tail = Vector(h), Vector(t); b.use_deform = True
        if p: b.parent = arm.edit_bones[p]; b.use_connect = (b.parent.tail - b.head).length < 1e-5
        if ax is not None: b.align_roll(Vector(ax).cross(Vector(np.asarray(t) - np.asarray(h))))
        else: b.align_roll(Vector((0, 0, 1)))
    if controls:
        for sd in 'LR':
            for a, b, c, par in IK:
                e = arm.edit_bones[f'{c}.{sd}']; k = arm.edit_bones.new(f'ik_{c}.{sd}'); k.head, k.tail, k.roll = e.head, e.tail, e.roll; k.parent = arm.edit_bones['root']; k.use_deform = False
                up, lo = arm.edit_bones[f'{a}.{sd}'], arm.edit_bones[f'{b}.{sd}']; mid = up.tail; line = (lo.tail - up.head); foot = up.head + line * ((mid - up.head).dot(line) / line.length_squared)
                q = arm.edit_bones.new(f'pole_{a}.{sd}'); d = (mid - foot).normalized(); q.head = mid + d * .22; q.tail = q.head + Vector((0, 0, .04)); q.parent = arm.edit_bones[par]; q.use_deform = False
    bpy.ops.object.mode_set(mode='OBJECT')
    for j, n in enumerate(names):
        g = ob.vertex_groups.new(name=n)
        for i in np.nonzero(W[:, j])[0]: g.add([int(i)], float(W[i, j]), 'REPLACE')
    ob.parent = ro; m = ob.modifiers.new('Armature', 'ARMATURE'); m.object = ro
    if controls:
        for sd in 'LR':
            for a, b, c, par in IK:
                pb = ro.pose.bones[f'{b}.{sd}']; k = pb.constraints.new('IK'); k.target = ro; k.subtarget = f'ik_{c}.{sd}'; k.pole_target = ro; k.pole_subtarget = f'pole_{a}.{sd}'; k.chain_count = 2; k.use_stretch = False
                k.pole_angle = pole_angle(ro, f'{a}.{sd}', f'{b}.{sd}', f'pole_{a}.{sd}')
                r = ro.pose.bones[f'{c}.{sd}'].constraints.new('COPY_ROTATION'); r.target = ro; r.subtarget = f'ik_{c}.{sd}'
    for pb in ro.pose.bones: pb.rotation_mode = 'XYZ'
    for col, test in (('Controls', lambda n: n.startswith(('ik_', 'pole_'))), ('Deform', lambda n: not n.startswith(('ik_', 'pole_')))):
        c = arm.collections.new(col)
        for b in arm.bones:
            if test(b.name): c.assign(b)
    return ro
def pole_angle(ro, up, lo, pole):
    b, i, pl = ro.data.bones[up], ro.data.bones[lo], ro.data.bones[pole].head_local; pn = (i.tail_local - b.head_local).cross(pl - b.head_local); pa = pn.cross(b.tail_local - b.head_local)
    x = b.matrix_local.to_3x3().col[0]; an = x.angle(pa); return -an if x.cross(pa).angle(b.tail_local - b.head_local) < 1 else an
