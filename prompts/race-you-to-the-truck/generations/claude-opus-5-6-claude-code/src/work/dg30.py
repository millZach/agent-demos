"""dg30.py: the border collie of the film.
  import dg30;  d = dg30.Dog(col);  d.pose(j, k)   j = instant 0, 1, 2 (scene frame), k = step of the film's clock;  d.show(True or False)
hair is fixed to the skin, the skin follows the recorded skeleton (ride.dog), long hair, ears, tongue and cloth sway as a smooth function of the real time tau"""
import bpy, os, sys, numpy as np
sys.path.insert(0, "/root/collie/cache/dg30_source/work"); import ride
from dg30_pose import repair, hind
from mathutils import Matrix, Quaternion
_B = np.load("/root/collie/cache/dg30_source/work/dg30_bones.npz") if os.path.exists("/root/collie/cache/dg30_source/work/dg30_bones.npz") else np.load("/root/collie/cache/dg30_source/work/dg30_bones.npz"); BN = [str(b) for b in _B["bones"]]; Q0, R0 = _B["Q"][int(_B["i0"])], _B["R"][int(_B["i0"])]; LIB = os.environ.get("DG30LIB", "/root/collie/lib") + "/dg30.blend"
_J = [str(j) for j in _B['J']]; _FE = {S: _B['restall'][_J.index(S + 'Foot_end')] - _B['restall'][_J.index(S + 'Foot')] for S in ('Left', 'Right')}; _I = {b: i for i, b in enumerate(BN)}; _RS = {j: _B['restall'][i] for i, j in enumerate(_J)}
_HIND = [i for b, i in _I.items() if b == 'Hips' or 'Tail' in b or 'UpLeg' in b or b in ('LeftLeg', 'RightLeg') or 'Foot' in b]
def skeleton(k):
    """ride.dog(k) with the small repairs of dg30_pose"""
    d = dict(ride.dog(k)); Q, R = repair(d['Q'], d['R'], _I, _FE); Q, R = hind(Q, R, _I, _RS, float(ride.C.U_AIR[int(k)])); Q = np.array(Q, float); f = np.asarray(R[_I['Hips']]) @ np.array([0, 1.0, 0]); Q[_HIND] += .030 * f; Q[_I['Spine']] += .015 * f; d['Q'], d['R'] = Q, R; return d          # hind quarters 3 cm nearer: he looked too long
def _curves(o):
    a = o.animation_data.action; return a.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves if hasattr(a, "layers") and len(a.layers) else a.fcurves
class Keys:
    """three keys (frames 0, 1, 2) for a list of channels of one object, written directly"""
    def __init__(s, o, chans):
        s.o = o; o.animation_data_create(); s.last = {}
        for path, n in chans:
            for i in range(n):
                for j in (0, 1, 2): o.keyframe_insert(path, index=i, frame=j)
        f = {(c.data_path, c.array_index): c for c in _curves(o)}; s.f = [[f[(p, i)] for i in range(n)] for p, n in chans]
        for q in s.f:
            for c in q:
                for kp in c.keyframe_points: kp.interpolation = "LINEAR"
    def set(s, j, vals):
        for q, v in zip(s.f, vals):
            for c, x in zip(q, v): c.keyframe_points[j].co = (j, float(x))
    def quat(s, name, j, q):
        """sign kept continuous over the three instants"""
        for i in (j - 1, j + 1):
            if (name, i) in s.last and s.last[(name, i)].dot(q) < 0: q = -q; break
        s.last[(name, j)] = q; return q
    def done(s):
        for q in s.f:
            for c in q: c.update()
        s.o.animation_data.action.update_tag(); s.o.update_tag()
class Dog:
    def __init__(s, col=None):
        with bpy.data.libraries.load(LIB, link=False) as (a, b): b.collections = ["dg30 dog"]
        c = b.collections[0]; col = col or bpy.context.scene.collection; s.obs = []
        for o in list(c.objects): col.objects.link(o); s.obs.append(o)
        bpy.data.collections.remove(c); g = lambda n: next(o for o in s.obs if o.name.startswith("dg30 " + n)); s.root, s.clock, s.arm, s.skin, s.parts, s.hair = [g(n) for n in ("root", "clock", "bones", "skin", "parts", "hair")]; s.root.rotation_mode = "QUATERNION"; s.kr = Keys(s.root, [("location", 3), ("rotation_quaternion", 4)]); s.kc = Keys(s.clock, [("location", 3)]); s.ka = Keys(s.arm, [q for b in BN for q in (('pose.bones["%s"].location' % b, 3), ('pose.bones["%s"].rotation_quaternion' % b, 4))]); s.vis = [s.skin, s.parts, s.hair]; s.eye = next((o for o in s.obs if o.name.startswith("dg30 eye")), None); s.ke = Keys(s.eye, [("location", 3)]) if s.eye else None          # the lens: single hairs thin out before it
        s.arm.pose.bones["Head"].scale = (1.09,) * 3
        for o in (s.root, s.clock, s.arm) + ((s.eye,) if s.eye else ()): o.hide_render = True
    def pose(s, j, k, world=None):
        """world: another 4x4 place for the dog frame (for tests)"""
        d = skeleton(k); Wd = np.array(d["W"] if world is None else world, float); q = s.kr.quat("root", j, Matrix(Wd[:3, :3].tolist()).to_quaternion()); s.kr.set(j, [Wd[:3, 3], q]); s.kr.done(); tau = float(ride.C.tau[int(k)]); s.kc.set(j, [(2 * np.pi * 4.6 * tau, 2 * np.pi * 7.9 * tau, 0)]); s.kc.done(); v = []
        if s.ke: s.ke.set(j, [Wd[:3, :3].T @ (np.array(ride.C.cam_pos[int(k)], float) - Wd[:3, 3]) if world is None else (0, 0, 1000.)]); s.ke.done()
        for i, b in enumerate(BN): A = np.asarray(d["R"][i]) @ R0[i].T; v += [np.asarray(d["Q"][i]) - Q0[i], s.ka.quat(b, j, Matrix(A.tolist()).to_quaternion())]
        s.ka.set(j, v); s.ka.done()
    def show(s, on):
        for o in s.vis: o.hide_render = not on
class Own:
    """what he sees of himself: the bridge of his muzzle and his forelegs.  o = Own(col); o.pose(j, k); o.show(on).  place and movement: C.nose_y/p/r and C.LEGS of the film's clock"""
    def __init__(s, col=None):
        with bpy.data.libraries.load(LIB.replace("dg30.blend", "dg30o.blend"), link=False) as (a, b): b.collections = ["dg30o own" if "dg30o own" in a.collections else "dg30o dog"]
        c = b.collections[0]; col = col or bpy.context.scene.collection; s.obs = list(c.objects)
        for o in s.obs: col.objects.link(o)
        bpy.data.collections.remove(c); g = lambda n: next(o for o in s.obs if o.name.split(".")[0] == "dg30o " + n); s.root, s.arm, s.snout = g("root"), g("bones"), g("snout"); s.vis = [o for o in s.obs if o.type in ("MESH", "CURVES")]; s.snout.rotation_mode = s.root.rotation_mode = "QUATERNION"
        s.kr, s.ks = [Keys(o, [("location", 3), ("rotation_quaternion", 4)]) for o in (s.root, s.snout)]; s.kc = [Keys(g(n), [("location", 3)]) for n in ("clock", "tick")]; s.LB = [q + b for q in ("Left", "Right") for b in ("Arm", "ForeArm", "Hand")]; s.ka = Keys(s.arm, [q for b in s.LB for q in (('pose.bones["%s"].location' % b, 3), ('pose.bones["%s"].rotation_quaternion' % b, 4), ('pose.bones["%s"].scale' % b, 3))]); s.M0 = {b: np.array(s.arm.data.bones[b].matrix_local) for b in s.LB}; s.L0 = {b: s.arm.data.bones[b].length for b in s.LB}
        for o in s.obs:
            if o.type in ("EMPTY", "ARMATURE"): o.hide_render = True
    def pose(s, j, k, pre=None):
        """pre: a 4x4 put in front of everything (only for tests with a standing camera)"""
        C = ride.C; k = min(max(int(k), 0), len(C.t) - 1); eye = np.array(C.eye[k], float); G = np.eye(4) if pre is None else np.array(pre, float); T = np.eye(4); T[:3, 3] = eye; W = G @ T; s.kr.set(j, [W[:3, 3], s.kr.quat("root", j, Matrix(W[:3, :3].tolist()).to_quaternion())]); s.kr.done()
        H = Matrix(C.cam_rot[k].tolist()).to_4x4() @ Matrix.Rotation(-np.pi / 2, 4, "X") @ Matrix.Rotation(float(C.nose_y[k]), 4, "Z") @ Matrix.Rotation(float(C.nose_p[k]), 4, "X") @ Matrix.Rotation(float(C.nose_r[k]), 4, "Y"); W2 = W @ np.array(H); s.ks.set(j, [W2[:3, 3], s.ks.quat("snout", j, Matrix(W2[:3, :3].tolist()).to_quaternion())]); s.ks.done(); tau = float(C.tau[k])
        for c in s.kc: c.set(j, [(2 * np.pi * 4.6 * tau, 2 * np.pi * 7.9 * tau, 0)]); c.done()
        rx = np.array(C.RGT(np.array([C.body_h[k]]))[0], float); v = []
        for q in ("Left", "Right"):
            P = np.array(C.LEGS[q][k], float) - eye
            for i, b in enumerate(("Arm", "ForeArm", "Hand")):
                y = P[i + 1] - P[i]; n = np.linalg.norm(y); y = y / n; z = np.cross(rx, y); z /= np.linalg.norm(z); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(y, z), y, z, P[i]; m0 = s.M0[q + b]; r = m0[:3, :3].T @ m[:3, :3]; v += [m0[:3, :3].T @ (P[i] - m0[:3, 3]), s.ka.quat(q + b, j, Matrix(r.tolist()).to_quaternion()), (1, n / s.L0[q + b], 1)]
        s.ka.set(j, v); s.ka.done()
    def show(s, on):
        for o in s.vis: o.hide_render = not on
