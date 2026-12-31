"""own60.py: only his own snout and front legs, as he sees them, on a see-through ground: sharp fur, whiskers, a wet nose, the paws blurred by their real movement, light from above as in the forest.
blender -b -P own60.py -- FIRST LAST OUT STEP [SIZE] [SPP] [cpu]      files are numbered from 1 like the rough film; only where the camera is in his eyes"""
import bpy, sys, os, math, time, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; F0, F1, OUT, STEP = int(a[0]), int(a[1]), a[2], int(a[3]); SIZE = a[4] if len(a) > 4 else "1920x1088"; SPP = int(a[5]) if len(a) > 5 else 64; CPU = "cpu" in a[6:]; E = os.environ.get; os.environ["FPS"] = "48"; os.makedirs(OUT, exist_ok=True); SH = float(E("SHUT", .56)); LAY = E("LAY", "scene.py")
sys.argv = ["x", "--", "--frames", "1-1", "--size", SIZE, "--spp", str(SPP), "--out", "/tmp/none", "--open"] + (["--cpu"] if CPU else [])
src = open("/root/collie/work/" + LAY).read(); ns = {"__name__": "layout_scene", "__file__": "/root/collie/work/" + LAY}; sys.path.insert(0, "/root/collie/work"); exec(compile(src, LAY, "exec"), ns); sc = ns["sc"]; C = ns["C"]
from mathutils import Matrix, Vector
pn = ns["pnoise"]; SY, ST, SW, SHh = ns["SY"], ns["ST"], ns["SW"], ns["SH"]
_r = np.random.default_rng(41); NT_, NS_ = int(E('NTICK', 90)), int(E('NSPLAT', 22)); _s = _r.choice([-1, 1], NT_); TICK = (_s * _r.uniform(.004, .0225, NT_), _r.uniform(.072, .1010, NT_), _r.uniform(.00055, .00115, NT_), _r.uniform(.55, .95, NT_)); SPLAT = (_r.uniform(-.026, .026, NS_), _r.uniform(-.01, .0925, NS_), _r.uniform(.0004, .0012, NS_) * _r.choice([1, 1, 1, 1.9], NS_), _r.uniform(.5, .95, NS_)); BLY = [float(q) for q in E('BLY', '0,.050,.068,.080,.090,.100').split(',')]; BLW = [float(q) for q in E('BLW', '.0036,.0048,.0070,.0112,.0190,.0320').split(',')]
def coat(p, seed):
    """white blaze, white front of the muzzle with a few small grey freckles, the rest black"""
    n_ = pn(p, 330, seed); n2 = pn(p, 1500, seed + 5); w_ = np.interp(p[:, 1], BLY, BLW); e_ = C.smooth((w_ + .0022 * n_ + .0010 * n2 - np.abs(p[:, 0])) / .0022 + .5); fr = C.smooth((pn(p, 1500, seed + 1) + .5 * pn(p, 420, seed + 8) - .62) / .30) * C.smooth((np.abs(p[:, 0]) - .0025) / .006) * C.smooth((p[:, 1] - .045) / .03) * float(E("FRECK", .30))
    white = np.array([.42, .405, .375]) * float(E('WHI', 1.22)) * (1 + .05 * pn(p, 160, seed + 2))[:, None]; mud = C.smooth((pn(p, 210, seed + 3) - .75) / .5) * .35; white = white * (1 - mud)[:, None] + np.array([.15, .11, .08]) * mud[:, None]; white = white * (1 - fr)[:, None] + np.array([.10, .10, .105]) * fr[:, None]
    for (x_, y_, r_, o_), tint in ((TICK, np.array([.030, .029, .030])), (SPLAT, np.array([.055, .038, .026]))):          # his freckles, and small splashes of mud
        q_ = np.full(len(p), 9.0); s_ = np.zeros(len(p))
        for x1, y1, r1, o1 in zip(x_, y_, r_, o_): d_ = np.hypot(p[:, 0] - x1, (p[:, 1] - y1) / 1.5) / r1; m_ = d_ < q_; q_ = np.where(m_, d_, q_); s_ = np.where(m_, o1, s_)
        k_ = (C.smooth((1.25 - q_ + .25 * n2) / .7) * s_)[:, None]; white = white * (1 - k_) + tint * k_
    dark = np.array([.012, .012, .013]) * (1 + .3 * n_)[:, None]; return np.clip(white * e_[:, None] + dark * (1 - e_)[:, None], .004, 1)
def legcoat(p, seed, black_to, mud, ramp):
    """white with many small dark flecks, wet and dirty: brown mud thickens towards the toes and hangs in the fur; black_to: the upper part is black down to this place"""
    black_to = .066 if black_to is None and seed == 21 else black_to          # his left leg is black at the elbow
    sp = C.smooth((pn(p, 330, seed) + .45 * pn(p, 900, seed + 6) - .50) / .25) * .90; c_ = np.array([.165, .153, .134]) * (1 + .16 * pn(p, 120, seed + 1))[:, None]; c_ = c_ * (1 - sp)[:, None] + np.array([.022, .021, .021]) * sp[:, None]
    if black_to is not None: k = C.smooth((black_to + .010 * pn(p, 160, seed + 4) - p[:, 1]) / .018 + .5)[:, None]; c_ = c_ * (1 - k) + np.array([.010, .010, .011]) * k
    q = C.smooth((pn(p, 75, seed + 7) + .6 * pn(p, 210, seed + 8) + ramp + .55) / .60 + .5)[:, None] * min(1.0, mud * 1.25); return np.clip(c_ * (1 - q) + np.array([.030, .0205, .0135]) * (1 + .30 * pn(p, 300, seed + 9))[:, None] * q, .004, 1)
for o in ns["sn"].obs + ns["lg"].obs: bpy.data.objects.remove(o, do_unlink=True)
ns["legcoat"] = legcoat; ns["lg"] = ns["Legs"]()
ns["coat"] = coat
class Snout2(ns["Snout"]):
    """the same muzzle, rounder on top and slimmer in front, with fine short fur that lies flat and sticks together in small wet tufts, very short and greyer around the leather"""
    def __init__(s):
        from mathutils.kdtree import KDTree
        SW2 = SW * np.interp(SY, [.02, .07, .12], [1.0, .95, .92]); keep = ns["SW"]; ns["SW"] = SW2; ns["Snout"].__init__(s); ns["SW"] = keep; bpy.data.objects.remove(s.fur, do_unlink=True); bpy.data.objects.remove(s.skin, do_unlink=True); add, paint, cmat = ns["add"], ns["paint"], ns["cmat"]; NY, NW = ns["NY"], ns["NW"]
        r = np.random.default_rng(12); y_ = np.linspace(SY[0], SY[-1], 80); an = np.linspace(0, 2 * np.pi, 96, endpoint=False); ip = lambda A_: np.interp(y_, SY, A_); pw = lambda v_, e_: np.sign(v_) * np.abs(v_) ** e_; hw, hg, tp_ = ip(SW2), ip(SHh), ip(ST); ex = np.interp(y_, [.04, .09], [.92, 1.0])[:, None]; X = hw[:, None] * pw(np.cos(an)[None], ex); Z = (tp_ - hg / 2)[:, None] + (hg / 2)[:, None] * pw(np.sin(an)[None], ex); V = np.stack([X, np.repeat(y_[:, None], 96, 1), Z], -1).reshape(-1, 3)
        F = np.array([[i * 96 + j, i * 96 + (j + 1) % 96, (i + 1) * 96 + (j + 1) % 96, (i + 1) * 96 + j] for i in range(79) for j in range(96)]); s.skin = paint(add("Snout", V, F[:, ::-1], cmat("snoutskin", .9)), coat(V, 5) * .45 * np.interp(np.maximum(NY[0] - V[:, 1], 0) + .4 * np.maximum(np.abs(V[:, 0]) - .012, 0) * (V[:, 1] > .09), [0, .004, .012], [.10, .45, 1.0])[:, None])
        n = int(E("HAIRS", 460000)); up_ = np.where(V[F].mean(1)[:, 2] > np.interp(V[F].mean(1)[:, 1], SY, ST - SHh * .75))[0]; ar = np.linalg.norm(np.cross(V[F[up_, 1]] - V[F[up_, 0]], V[F[up_, 3]] - V[F[up_, 0]]), axis=1) * np.interp(V[F[up_]].mean(1)[:, 1], [-.04, .03, .07], [.35, .6, 1.0]); k = r.choice(up_, n, p=ar / ar.sum()); a_, b_ = r.random(n)[:, None], r.random(n)[:, None]; q = V[F[k]]; p = (q[:, 0] * (1 - a_) + q[:, 1] * a_) * (1 - b_) + (q[:, 3] * (1 - a_) + q[:, 2] * a_) * b_
        nm = np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0]); nm /= np.linalg.norm(nm, axis=1)[:, None]; c0 = np.stack([0 * p[:, 0], p[:, 1], np.interp(p[:, 1], SY, ST - SHh / 2)], 1); nm *= np.sign((nm * (p - c0)).sum(1))[:, None]
        nw_ = np.interp(p[:, 1], NY[:9], NW[:9], left=0.0); gap = np.hypot(np.maximum(np.abs(p[:, 0]) - nw_, 0), np.maximum(NY[0] - p[:, 1], 0)); on = (np.abs(p[:, 0]) < nw_ + .0003) & (p[:, 1] < .1185) & (p[:, 1] > NY[0])          # distance to the leather
        L = np.interp(p[:, 1], [-.04, .02, .05, .08, .117], [.017, .0125, .0085, .0058, .0040]) * np.interp(gap, [0, .003, .010], [.28, .55, 1.0]) * r.uniform(.70, 1.18, n); L = np.where(on, 0, L)
        w1, w2 = pn(p, 260, 71), pn(p, 620, 72); fl = np.stack([.30 * np.sign(p[:, 0]) * np.clip(np.abs(p[:, 0]) / .02, 0, 1.2) + .17 * w1 + .09 * w2, -np.ones(n), 0 * L], 1); lift = np.interp(p[:, 1], [.0, .06, .11], [.30, .20, .15]) * r.uniform(.5, 1.6, n) * (1 + .25 * pn(p, 340, 73)); t = fl - nm * (fl * nm).sum(1)[:, None]; t /= np.linalg.norm(t, axis=1)[:, None]; d = t + nm * np.clip(lift, .03, .7)[:, None] + r.normal(0, .07, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; tip = p + d * L[:, None]
        m = n // 34; kd = KDTree(m)
        for i in range(m): kd.insert(p[i], i)
        kd.balance(); ce = np.array([kd.find(q_)[1] for q_ in p]); w = (float(E("CLUMP", .42)) * r.uniform(.4, 1.0, n))[:, None]; tip = tip * (1 - w) + (p[ce] + d[ce] * np.maximum(L[ce], L * .6)[:, None]) * w; e_ = tip - p; sd = np.cross(e_, nm); sd /= np.linalg.norm(sd, axis=1)[:, None] + 1e-12; hw_ = np.interp(p[:, 1], [-.02, .05, .11], [.00011, .000085, .000075])[:, None]
        mid = p + e_ * .55 + nm * (np.linalg.norm(e_, axis=1) * .10)[:, None]; B = np.stack([p - sd * hw_, p + sd * hw_, mid - sd * hw_ * .85, mid + sd * hw_ * .85, tip], 1).reshape(-1, 3); fr = (np.arange(n)[:, None, None] * 5 + np.array([[0, 1, 3], [0, 3, 2], [2, 3, 4]])[None]).reshape(-1, 3)
        c_ = coat(p, 5) * r.uniform(.86, 1.12, n)[:, None] * r.uniform(.90, 1.08, m)[ce][:, None]; gs_ = gap + .0016 * pn(p, 520, 74); g_ = np.interp(gs_, [0, .0025, .006, .011], [.95, .55, .15, 0.0])[:, None] * float(E('GAPG', 1)); c_ = c_ * (1 - g_) + np.array([.030, .027, .027]) * g_; s.fur = paint(add("Snout fur", B, fr, cmat("snoutfur", .50)), np.repeat(c_, 5, 0)); s.obs = [s.skin, s.fur, s.pad]
ns["sn"] = sn = Snout2(); lg = ns["lg"]; cam = ns["cam"]
def whiskers():
    r = np.random.default_rng(9); V, F, col = [], [], []; k = 0
    for sg in (-1, 1):
        for j in range(13):
            y0 = r.uniform(.050, .090); x0 = sg * np.interp(y0, SY, SW) * .93; z0 = np.interp(y0, SY, ST) - np.interp(y0, SY, SHh) * r.uniform(.22, .50); L = r.uniform(.026, .050); d = np.array([sg * r.uniform(.70, 1.0), r.uniform(-.55, .10), r.uniform(-.25, .45)]); d /= np.linalg.norm(d); b = np.array([-sg * .15, -r.uniform(.45, .95), -r.uniform(.10, .45)]); t = np.linspace(0, 1, 10)[:, None]; p = np.array([x0, y0, z0]) + d * L * t + b * L * .5 * t ** 2; rad = .00012 * (1 - .8 * t[:, 0]) * r.uniform(.8, 1.2)
            tg = np.gradient(p, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; u = np.cross(tg, [0, 0, 1.0]); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(tg, u); ring = np.stack([p + u * rad[:, None], p + w * rad[:, None], p - u * rad[:, None], p - w * rad[:, None]], 1).reshape(-1, 3); V.append(ring)
            for i in range(9):
                for q in range(4): F.append([k + i * 4 + q, k + i * 4 + (q + 1) % 4, k + (i + 1) * 4 + (q + 1) % 4, k + (i + 1) * 4 + q])
            k += 40; col.append(np.repeat([[.62, .60, .56] if r.random() < .7 else [.012, .012, .012]], 40, 0))
    return ns["paint"](ns["add"]("Whiskers", np.concatenate(V), np.array(F), ns["cmat"]("whisker", .4), True), np.concatenate(col))
wh = whiskers(); sn.obs.append(wh); mine = sn.obs + lg.obs; keep = {o.name for o in mine} | {cam.name}
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o, do_unlink=True)
for nm_ in ("legfur", "legfur2", "snoutfur", "snoutskin", "coat"):          # wet fur keeps its own colour, no grey shine all over
    if nm_ in ns["MATS"]: ns["MATS"][nm_].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .10
nb = ns["MATS"]["nosepad"].node_tree.nodes["Principled BSDF"]; nb.inputs["Roughness"].default_value = float(E("NROUGH", .26)); nb.inputs["Specular IOR Level"].default_value = float(E("NSPEC", .22)); nb.inputs["Base Color"].default_value = (.0045, .0040, .0040, 1)
for n_ in ns["MATS"]["nosepad"].node_tree.nodes:
    if n_.type == "BUMP": n_.inputs["Distance"].default_value = float(E("NBUMP", .0011)); n_.inputs["Strength"].default_value = 1.0
    if n_.type == "TEX_VORONOI": n_.inputs["Scale"].default_value = 760
# light: white sky through the crowns above, mist and dark trunks at eye height, dark wet ground below, turned with his head
w = sc.world; nt = w.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new; tc = N("ShaderNodeTexCoord"); dt = N("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; L(tc.outputs["Generated"], dt.inputs[0]); ra = N("ShaderNodeValToRGB"); mr = N("ShaderNodeMath"); mr.operation = "MULTIPLY_ADD"; mr.inputs[1].default_value = .5; mr.inputs[2].default_value = .5; L(dt.outputs["Value"], mr.inputs[0]); L(mr.outputs[0], ra.inputs[0]); cr = ra.color_ramp
for i, (p, c_) in enumerate(((0, (.040, .032, .024)), (.46, (.060, .052, .042)), (.56, (.17, .19, .18)), (.72, (.42, .47, .46)), (1.0, (1.0, 1.05, 1.06)))): e = cr.elements[i] if i < 2 else cr.elements.new(p); e.position = p; e.color = (*c_, 1)
no = N("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 3.2; no.inputs["Detail"].default_value = 4; L(tc.outputs["Generated"], no.inputs["Vector"]); mm = N("ShaderNodeMapRange"); mm.inputs["From Min"].default_value = .40; mm.inputs["From Max"].default_value = .62; mm.inputs["To Min"].default_value = .30; mm.inputs["To Max"].default_value = 1.7; L(no.outputs[0], mm.inputs["Value"]); vm = N("ShaderNodeVectorMath"); vm.operation = "SCALE"; L(ra.outputs[0], vm.inputs[0]); L(mm.outputs[0], vm.inputs["Scale"]); bg = N("ShaderNodeBackground"); bg.inputs[1].default_value = float(E("SKY", 2.3)); L(vm.outputs[0], bg.inputs[0]); wo = N("ShaderNodeOutputWorld"); L(bg.outputs[0], wo.inputs[0])
r = sc.render; r.film_transparent = True; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.image_settings.compression = 30; r.use_motion_blur = True; r.motion_blur_shutter = SH; r.motion_blur_position = "CENTER"; r.use_border = True; r.use_crop_to_border = False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0, 1, 0, float(E("TOPB", .42)); c = sc.cycles; c.samples = SPP; c.use_denoising = False; c.use_adaptive_sampling = False; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transparent_max_bounces = 8; c.use_animated_seed = True; c.sample_clamp_indirect = 2.0
v = sc.view_settings; v.view_transform = "Standard"; v.look = "None"; v.exposure = float(E("EV", 0)); v.gamma = 1.0
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = .30; cam.matrix_world = Matrix.Identity(4); cam.rotation_mode = "QUATERNION"
for o in mine: o.hide_render = False; o.rotation_mode = "QUATERNION"
def camm(i): m = np.eye(4); m[:3, :3] = C.cam_rot[i]; m[:3, 3] = C.cam_pos[i]; return Matrix(m.tolist())
n = len(C.t); own = lambda i: 0 <= i < n and np.linalg.norm(np.array(C.cam_pos[i]) - np.array(C.eye[i])) < float(E("OWNR", .060))
for o in mine:
    if o.animation_data: o.animation_data_clear()
def curves(o, fr, M, qlast):
    """three keys (one picture before, now, one after) in the picture's own stretch of time"""
    for t_, m in zip(fr, M):
        lo, qu, sc_ = m.decompose()
        if qlast.get(o.name) is not None and qlast[o.name].dot(qu) < 0: qu = -qu
        qlast[o.name] = qu; o.location, o.rotation_quaternion, o.scale = lo, qu, sc_
        for ch in ("location", "rotation_quaternion", "scale"): o.keyframe_insert(ch, frame=t_)
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
t0 = time.time(); cnt = 0; ql = {}
def between(A_, s_): i_ = min(int(s_ + 1e-9), n - 2); w_ = s_ - i_; return np.array(A_[i_], float) * (1 - w_) + np.array(A_[i_ + 1], float) * w_
own_s = lambda s_: s_ <= n - 1 and np.linalg.norm(between(C.cam_pos, s_) - between(C.eye, s_)) < float(E("OWNR", .060))
def turn(s_):
    i_ = min(int(s_ + 1e-9), n - 2); q0, q1 = (Matrix(np.array(C.cam_rot[j_]).tolist()).to_quaternion() for j_ in (i_, i_ + 1)); return np.array(q0.slerp(q1, s_ - i_).to_matrix())
for f in range(F0, F1 + 1, STEP):
    s_ = min(.8 * f, n - 1.0); i = min(int(s_ + 1e-9), n - 2); part = s_ - i
    if not own_s(s_) or os.path.exists("%s/%04d.png" % (OUT, f)): continue
    if time.time() - t0 > float(E("TLIM", 1e9)): break
    js = (i - 1, i, i + 1, i + 2); Ms = {o.name: [] for o in mine}
    for j in js:
        j2 = min(max(j, 0), n - 1); sn.pose(j2); lg.pose(j2); inv = camm(j2).inverted(); tt = j2 / 48.0; wh.matrix_world = wh.matrix_world @ Matrix.Rotation(.020 * math.sin(tt * 19) + .008 * math.sin(tt * 31 + 1), 4, "Z") @ Matrix.Rotation(.022 * math.sin(tt * 23 + 2), 4, "Y")
        for o in mine: Ms[o.name].append(inv @ o.matrix_world)
    base = 10 + 10 * cnt
    for o in mine:
        if o.animation_data: o.animation_data_clear()
        curves(o, (base - 1, base, base + 1, base + 2), Ms[o.name], ql)
    dt.inputs[1].default_value = tuple(turn(s_).T @ np.array([0, 0, 1.0])); cam.data.lens = float(between(C.lens, s_)); cam.data.dof.aperture_fstop = cam.data.lens / (2 * float(E("PUPIL", .35)))
    sc.frame_set(base, subframe=float(part)); r.filepath = "%s/%04d.png" % (OUT, f); bpy.ops.render.render(write_still=True); cnt += 1
print("OWN done %d pictures, %.2f s each" % (cnt, (time.time() - t0) / max(cnt, 1)), flush=True)
