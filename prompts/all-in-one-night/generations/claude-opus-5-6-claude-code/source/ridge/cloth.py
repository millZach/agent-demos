"""real cloth for the coat: one piece of back, chest and right sleeve, simulated once and written to coat.pc2 (one entry per picture)"""
import sys, os; sys.path.insert(0, "/root/work/christmas/ridge"); from santa import *; import time
a = args(vox=".0135", bend="6", quality="5", stop="", out="coat"); vox = float(a["vox"]); s = clean(); c = coll("SIM"); PRE = 170; TT = np.arange(round(C0 * 60), round(C1 * 60) + 1) / 60; NFR = PRE + len(TT) if not a["stop"] else int(a["stop"]); s.frame_start = 1; s.frame_end = NFR
def body(g=0.0, arm_=None):
    """the person under the coat; g makes it fatter. with arm_ = (S, E, W) also the right arm"""
    v = Vol((-.60, -.44, -.26), (.95, .80, .82), vox if g else .032); v.ell((0, 0, -.02), (.315 + g, .285 + g, .22 + g)); v.ell((0, .05, .25), (.305 + g, .265 + g, .27 + g), .10); v.ell((0, .11, .45), (.30 + g, .205 + g, .21 + g), .10); v.cap((-.20, .165, .540), (.20, .165, .540), .100 + g, None, .08); v.cap((0, .15, .61), (.17, .16, .57), .066 + g, None, .06); v.cap((0, .15, .61), (-.17, .16, .57), .066 + g, None, .06)
    v.cap((0, .15, .6), (0, .20, .80), .085 + g * .5, None, .04); v.cap((-.24, .18, .53), (-.35, .26, .24), .096 + g, .080 + g, .05); v.cap((-.35, .26, .24), (-.20, .52, .12), .078 + g, .068 + g, .05)
    if arm_ is not None: S_, E, W_ = arm_; v.cap(S_, E, .088 + g, .070 + g * 1.05, .06); v.cap(E, W_, .068 + g * 1.0, .044 + g * .95, .03)
    return v
# start with the arm held away from the body, then lay it in the lap, let it settle, then the film
A0 = (SH, SH + UA * np.array([.80, .28, -.53]) / np.linalg.norm([.80, .28, -.53]), None); d = np.array([.62, .66, -.42]); d /= np.linalg.norm(d); A0 = (SH, A0[1], A0[1] + FA * d)
def pose(f):
    t = C0 if f <= PRE else TT[min(f - PRE - 1, len(TT) - 1)]; S_, E, W_, _ = arm(t); u = float(mj((f - 8) / 95))
    if u >= 1: return S_, E, W_
    d1 = (E - S_) / UA * u + (A0[1] - A0[0]) / UA * (1 - u); d1 /= np.linalg.norm(d1); d2 = (W_ - E); d2 = d2 / np.linalg.norm(d2) * u + (A0[2] - A0[1]) / FA * (1 - u); d2 /= np.linalg.norm(d2); S2 = SH * (1 - u) + S_ * u; return S2, S2 + d1 * UA, S2 + d1 * UA + d2 * FA
v = body(.026, A0); P, Q = v.mesh(); W0 = A0[2]; ax = (A0[2] - A0[1]) / FA; keep = ((P - W0) @ ax < .012) & (P[:, 2] > -.16) & (P[:, 2] - .28 * (P[:, 1] - .165) < .655); F = Q[keep[Q].all(1)]; used = np.unique(F); mp = -np.ones(len(P), int); mp[used] = np.arange(len(used)); P, F = P[used], mp[F]
g = quads("coat", P, F, c); print("cloth points", len(P), "faces", len(F), flush=True); np.savez(HERE + a["out"] + "_mesh.npz", P=P, F=F)
import bmesh; bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table(); rim = np.array([x.is_boundary for x in bm.verts]); near = rim.copy()
for _ in range(1):
    for e in bm.edges:
        i, j = e.verts[0].index, e.verts[1].index
        if rim[i] or rim[j]: near[i] = near[j] = True
bm.free(); cuff = near & (((P - A0[1]) @ ax) > .6 * FA) & (P[:, 0] > .3); fixed = near & ~cuff; vg = g.vertex_groups.new(name="pin"); vg.add([int(i) for i in np.nonzero(near)[0]], 1.0, "REPLACE"); vc = g.vertex_groups.new(name="cuff"); vc.add([int(i) for i in np.nonzero(cuff)[0]], 1.0, "REPLACE"); print("pins", fixed.sum(), "cuff", cuff.sum(), flush=True)
def frame(S_, E, W_): x = (W_ - E) / np.linalg.norm(W_ - E); z = np.array([-.3, .2, 1.0]); z -= x * (z @ x); z /= np.linalg.norm(z); return np.stack([x, np.cross(z, x), z], 1)
def keyed(name, me, fn):
    """rigid part that follows fn(frame) -> (origin, 3x3)"""
    o = me if isinstance(me, bpy.types.Object) else None; o.rotation_mode = "QUATERNION"; last = None; n = np.arange(1, NFR + 1); L_, R_ = [], []
    for f in n:
        p, M = fn(f); q = Matrix(M.tolist()).to_quaternion(); 
        if last and last.dot(q) < 0: q.negate()
        last = q; L_.append(p); R_.append(list(q))
    L_, R_ = np.array(L_), np.array(R_); o.location = L_[0]; o.rotation_quaternion = R_[0]; o.keyframe_insert("location", frame=1); o.keyframe_insert("rotation_quaternion", frame=1)
    for fc in fcurves(o): w = (L_ if fc.data_path == "location" else R_)[:, fc.array_index]; fc.keyframe_points.add(len(w) - 1); co = np.empty(2 * len(w), np.float32); co[0::2] = n; co[1::2] = w; fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", [1] * len(w)); fc.update()
    return o
# hook that carries the cuff; it slips 2.5 cm up the arm so the sleeve is too long and falls in folds
hk = bpy.data.objects.new("wrist hook", None); c.objects.link(hk); M0 = frame(*A0)
def wr(f): p = pose(f); M = frame(*p); return p[2] - M[:, 0] * .028 * float(mj((f - 20) / 90)), M
keyed("w", hk, wr); bpy.context.view_layer.update(); hm = g.modifiers.new("hook", "HOOK"); hm.object = hk; hm.vertex_group = "cuff"; hm.falloff_type = "NONE"; s.frame_set(1); hm.matrix_inverse = hk.matrix_world.inverted() @ g.matrix_world
def collide(o): m = o.modifiers.new("hit", "COLLISION"); q = o.collision; q.thickness_outer = .006; q.thickness_inner = .03; q.cloth_friction = 22; q.damping = .6; return o
collide(quads("torso", *body(0.0).mesh(), c)); 
def limb(name, r0, r1, L): v = Vol((-.13, -.13, -.13), (L + .13, .13, .13), .021); v.cap((0, 0, 0), (L, 0, 0), r0, r1); return quads(name, *v.mesh(), c)
def fr2(i): return lambda f: (lambda p: (p[i], (lambda x, z: np.stack([x, np.cross(z, x), z], 1))((p[i + 1] - p[i]) / np.linalg.norm(p[i + 1] - p[i]), (lambda x, z: (z - x * (z @ x)) / np.linalg.norm(z - x * (z @ x)))((p[i + 1] - p[i]) / np.linalg.norm(p[i + 1] - p[i]), np.array([-.3, .2, 1.0])))))(pose(f))
collide(keyed("u", limb("upper arm", .086, .066, UA), fr2(0))); collide(keyed("f", limb("fore arm", .064, .042, FA), fr2(1)))
m = g.modifiers.new("cloth", "CLOTH"); t = m.settings; t.quality = int(a["quality"]); t.mass = .32 * (vox / .0115) ** 2; t.tension_stiffness = 25; t.compression_stiffness = 25; t.shear_stiffness = 8; t.bending_model = "ANGULAR"; t.bending_stiffness = float(a["bend"]); t.tension_damping = t.compression_damping = 12; t.shear_damping = 10; t.bending_damping = 1.2; t.air_damping = 1.5; t.vertex_group_mass = "pin"; t.pin_stiffness = 1.0
q = m.collision_settings; q.collision_quality = 2; q.distance_min = .004; q.use_self_collision = True; q.self_distance_min = .0055; q.self_friction = 10; m.point_cache.frame_start = 1; m.point_cache.frame_end = NFR
import struct; path = HERE + a["out"] + ".pc2"; fl = open(path + ".new", "wb"); fl.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, len(P), float(C0 * 60), 1.0, len(TT))); t0 = time.time(); snaps = []
for f in range(1, NFR + 1):
    s.frame_set(f); e = g.evaluated_get(bpy.context.evaluated_depsgraph_get()); X = np.empty(len(P) * 3, np.float32); e.data.vertices.foreach_get("co", X)
    if f > PRE: fl.write(X.tobytes())
    if f % 10 == 0 or f < 4: print(f, round(time.time() - t0, 1), "s", "far", float(np.abs(X).max().round(2)), flush=True)
    if f in (1, 60, 110, PRE, 300, 360, 420, 480, NFR): snaps.append((f, X.reshape(-1, 3).copy()))
fl.close(); os.replace(path + ".new", path) if not a["stop"] else None; np.savez(HERE + "tmp/" + a["out"] + "_snaps.npz", F=F, f=[x[0] for x in snaps], X=np.stack([x[1] for x in snaps])); print("SIM DONE", round(time.time() - t0))
