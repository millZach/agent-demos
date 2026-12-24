"""The whole film in one scene.
blender -b --factory-startup -t 8 --python-exit-code 3 -P scene.py -- run=<data set> frames=a:b[:step] or f,f,f out=<dir> w=1280 s=48 q=film|preview cam=main|top|below|floor|ride|centre fmt=jpg|png [ev=0] [set=cycles_property:value;...] [dry=1]
Blender frame = film frame = middle of the shutter."""
import bpy, sys, os, math, time, json, resource, numpy as np
R = os.environ.get('BALL', '/root/work/ball/'); sys.path[:0] = [R, R + 'lead', R + 'workshop', R + 'machine', R + 'breaking']; import geo, workshop, look, machine, balls
from mathutils import Vector
A = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:]); S = bpy.context.scene; CA = R + f"cache/{A.get('run', 't1')}/"; W = int(A.get('w', 1280)); H = int(A.get('h', W * 9 // 16)); out = A['out']; os.makedirs(out, exist_ok=True); T0 = time.time(); Z = geo.Z0
def say(*a): print('SCENE %.1f s %.2f GB' % (time.time() - T0, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6), *a, flush=True)
def gaussian_filter1d(a, s, axis=0):
    """smooth along the first axis (Blender's Python has no scipy)"""
    if np.ndim(a) == 1: return gaussian_filter1d(np.asarray(a, float)[:, None], s)[:, 0]
    n = int(4 * s + .5); k = np.exp(-.5 * (np.arange(-n, n + 1) / s) ** 2); k /= k.sum(); p = np.concatenate([np.repeat(a[:1], n, 0), a, np.repeat(a[-1:], n, 0)]); return np.stack([np.convolve(p[:, i], k, 'valid') for i in range(a.shape[1])], 1)
fr = A['frames']; FR = list(range(*map(int, fr.split(':')))) if ':' in fr else [int(x) for x in fr.split(',')]; FMT = A.get('fmt', 'jpg'); lo, hi = min(FR), max(FR); every = len(FR) > (hi - lo) / 12
KF = np.unique(np.concatenate([np.arange(f - 2, f + 3) for f in FR])) if not every else np.arange(lo - 2, hi + 3); KF = KF[KF >= 0]                  # frames that need keys
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
rig = {k: v for k, v in np.load(CA + 'rigid.npz').items()}; FN = len(rig['arm']); KF = KF[KF < FN]; real = rig['real'] if 'real' in rig else np.array([[geo.real_time((4 * f + k) / 240) for k in range(3)] for f in range(FN)])
COLL = workshop.build(); DUST = look.dust(); say('room'); O = machine.build(); BO = balls.make_balls(8193); BO.data.attributes['col'].data[8192].color = balls.materials.lin(geo.PALETTE[1]) + [1.]; say('machine', len(O)); FB = 2340; burst = hi >= 2370; B = None
QF = (KF[:, None] + np.array([-.25, 0, .25])).ravel()                                                                                                      # quarter frames
def keyrows(a): return a[KF].reshape(len(QF), *a.shape[2:])
def curves(o, name, kind='OBJECT'): o.animation_data_clear(); a = bpy.data.actions.new(name); s = a.slots.new(id_type=kind, name=o.name); d = o.animation_data_create(); d.action = a; d.action_slot = s; return a.layers.new('L').strips.new(type='KEYFRAME').channelbag(s, ensure=True).fcurves
def curve(fc, path, i, x, y, step=False): c = fc.new(path, index=i); c.keyframe_points.add(len(x)); c.keyframe_points.foreach_set('co', np.stack([x, y], 1).astype(np.float32).ravel()); c.keyframe_points.foreach_set('interpolation', np.full(len(x), 0 if step else 1, np.int32)); c.update()
# machine: only the frames of this block
for name, path, i, v in machine._channels(*(keyrows(rig[k]) for k in ('arm', 'gate', 'slats', 'wheels', 'bow', 'cover'))):
    ob = O[name]; idb = ob.data.shape_keys if path == 'value' else ob; key = ('c', idb.name); globals().setdefault('FC', {})
    if key not in FC: FC[key] = curves(idb, 'film_' + name, idb.id_type)
    curve(FC[key], 'key_blocks["bow"].value' if path == 'value' else path, i or 0, QF, np.broadcast_to(np.asarray(v, float), (len(QF),)))
for n, k in (('W_stool', 'stool'), ('W_bucket', 'bucket')):
    o = bpy.data.objects[n]; o.rotation_mode = 'QUATERNION'; v = keyrows(rig[k]).astype(float); s = np.where((v[1:, 3:] * v[:-1, 3:]).sum(1) < 0, -1., 1.); v[1:, 3:] *= np.cumprod(s)[:, None]; fc = curves(o, 'film_' + n)
    for i in range(3): curve(fc, 'location', i, QF, v[:, i])
    for i in range(4): curve(fc, 'rotation_quaternion', i, QF, v[:, 3 + i])
DUST.driver_remove('["time"]'); curve(curves(DUST, 'film_dust'), '["time"]', 0, QF, keyrows(real))
# broken parts
SWITCH = {}
if hi >= 2200 and A.get('crack', '1') == '1':
    import crack; CR = crack.build_crack(O['M_lid']); crack.key_run(CR, first=36.8); say('hair crack')
else: CR = None
if burst:
    import broken; wh = rig['wheels'][min(FN - 1, 2460), 1]; B = broken.build_broken(machine_objs=O, wheels=tuple(float(x) for x in wh)); say('broken', len(B)); PZ = np.load(CA + 'pieces.npz'); names = [str(n) for n in PZ['names']]; ff = int(PZ['first_frame']); pk = KF[(KF >= ff) & (KF < ff + len(PZ['x3']))]
    X, Q = PZ['x3'], PZ['q3']; com = {p['name']: p['com'] for p in json.load(open(R + 'breaking/shapes.json'))['pieces']}; c0 = np.array([com[n] for n in names]) + [0, 0, Z]; mv = np.linalg.norm(X[:, 1] - c0, axis=2); g = np.array([n[0] for n in names])
    broken.key_pieces(B, dict(names=PZ['names'], x=X[pk - ff].reshape(-1, len(names), 3), q=Q[pk - ff].reshape(-1, len(names), 4)), ff, hide=False, frames=(pk[:, None] + np.array([-.25, 0, .25])).ravel())
    def first(sel, lim=2e-5, ref=None): d = np.linalg.norm(X[:, 1][:, sel] - (c0[sel] if ref is None else X[ref, 1][:, sel] if False else X[ref, 1][sel]), axis=2).max(1); k = np.flatnonzero(d[1 if ref is None else ref:] > lim); return ff + (1 if ref is None else ref) + int(k[0]) - 1 if len(k) else 10 ** 9
    WZ = np.load(CA + 'wall.npz'); w = WZ['w']; WF = int(WZ['first_frame']); d = np.abs(w[:, :, :2] - w[0, :, :2]).max((1, 2)); k = np.flatnonzero(d > 2e-5); SWITCH['wall'] = WF + int(k[0]) - 1 if len(k) else 10 ** 9
    trig = SWITCH['bolt'] = min(first(np.flatnonzero(g == 'B')), SWITCH['wall']); ref = trig + 1 - ff        # the lid pieces sit on the bowed lid from the first bolt on
    li = np.flatnonzero(g == 'L'); rr = np.hypot(c0[li, 0], c0[li, 1]); bw = np.where(rr < geo.R_IN, (1 - np.minimum(rr / geo.R_IN, 1) ** 2) ** 2, 0.)[None] * rig['bow'][ff:ff + len(X), 1][:, None]; tg = c0[li][None] + np.stack([bw * 0, bw * 0, bw], -1); k = np.flatnonzero(np.linalg.norm(X[:, 1][:, li] - tg, axis=2).max(1)[ref:] > 1.5e-4); SWITCH['lid'] = trig + int(k[0]) if len(k) else 10 ** 9
    for a, k in (('F', 'floor'), ('R', 'rail'), ('C', 'cover'), ('P', 'counter')): SWITCH[k] = first(np.flatnonzero(g == a), 2e-5, ref)
    SWITCH['rail'] = min(SWITCH['rail'], SWITCH['wall'])          # its last piece R3 carries the strip of wall between the two tears: without it there is a hole next to the counter for six pictures
    def grow(q): x = np.clip((np.asarray(q, float) - SWITCH['wall']) / 9, 0, 1); return x * x * (3 - 2 * x)          # the torn wall starts as the whole wall with closed lines; its wrinkles, slits and fresh metal come within 9 pictures, while the gap opens to 9 mm
    for i in range(geo.N_SLATS): SWITCH['S_%02d' % i] = first(np.array([names.index('S_%02d' % i)]), 2e-5, ref)
    for i in range(12): SWITCH['B_%02d' % i] = first(np.array([names.index('B_%02dh' % i), names.index('B_%02dn' % i)]), 2e-5)
    be = np.flatnonzero(rig['bend'][:, 1] > 1e-4); SWITCH['arm'] = int(be[0]) - 1 if len(be) else 10 ** 9; BA = B['ARM']; BA.rotation_mode = 'XYZ'; curve(curves(BA, 'film_ARM'), 'rotation_euler', 2, QF, -keyrows(rig['arm'])); curve(curves(BA.data.shape_keys, 'film_ARMb', 'KEY'), 'key_blocks["bent"].value', 0, QF, keyrows(rig['bend'])); say('switch frames', {k: v for k, v in SWITCH.items() if k[1] != '_'})
    curve(curves(B['R3'].data.shape_keys, 'film_R3b', 'KEY'), 'key_blocks["calm"].value', 0, QF, 1 - grow(QF))
    CD = None
    if A.get('crumbs', '1') == '1':
        import crumbs; CD = crumbs.prepare(PZ, real[ff:ff + len(X)], wall=None); CO = crumbs.build(B, CD); say('crumbs', len(CD['t']))
def group(n):
    for a, k in (('M_wall', 'wall'), ('M_lid', 'lid'), ('M_floor', 'floor'), ('M_rail', 'rail'), ('M_gate', 'rail'), ('M_cover', 'cover'), ('M_counter', 'counter'), ('M_wheel', 'counter'), ('M_arm', 'arm')):
        if n.startswith(a): return k
    for a, b in (('M_slat_', 'S_'), ('M_bolt_', 'B_'), ('M_washer_', 'B_'), ('M_nut_', 'B_')):
        if n.startswith(a): return b + n[len(a):][:2]
GR = {n: group(n) for n in O}; print('stays whole:', [n for n, k in GR.items() if k is None])
def vis(o, on):
    if o.hide_render == on: o.hide_render = not on
def switch(f):
    if CR is not None: vis(CR, 36.75 < f / 60 and f <= SWITCH.get('lid', 10 ** 9))
    if not burst: return
    for n, k in GR.items():
        if k: vis(O[n], f <= SWITCH[k])
    for n in names: k = {'L': 'lid', 'F': 'floor', 'R': 'rail', 'C': 'cover', 'P': 'counter'}.get(n[0], n[:4]); vis(B[n], f > SWITCH[k])
    vis(B['WALL'], f > SWITCH['wall']); vis(B['ARM'], f > SWITCH['arm'])
# cameras
cd = bpy.data.cameras.new('CAM'); cam = bpy.data.objects.new('CAM', cd); S.collection.objects.link(cam); S.camera = cam; cd.clip_start = .002; cd.clip_end = 60; cd.sensor_width = 36; cd.dof.use_dof = True; cd.dof.aperture_blades = 7; cam.rotation_mode = 'XYZ'; view = A.get('cam', 'main')
def aim(p, q): d = np.asarray(q, float) - p; return math.degrees(math.atan2(d[1], d[0])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
n_ = np.arange(FN); u = np.clip((n_ - 2380) / 760., 0, 1)
ROT = None
if view == 'main': C = np.load(CA + 'cam.npz'); pos, ROT, lens, fst, foc = (C[k].astype(float) for k in ('pos', 'rot', 'lens', 'fstop', 'focus')); yaw = pit = np.zeros(FN)
elif view == 'top': pos = np.c_[n_ * 0, n_ * 0 - .06 * u, Z + .92 + .85 * u]; yaw = 90 + 25 * u; pit = np.full(FN, -89.99); lens = np.full(FN, 28.); fst = np.full(FN, 5.6); foc = pos[:, 2] - Z
elif view == 'below': pos = np.c_[n_ * 0 + .02, n_ * 0 - .05, .10 + .12 * u]; yaw = 80 + 20 * u; pit = np.full(FN, 88.); lens = np.full(FN, 25.); fst = np.full(FN, 5.6); foc = Z - pos[:, 2]
elif view == 'floor': pos = np.c_[.45 + .10 * u, -.74 - .14 * u, .07 + .02 * u]; a = np.array([aim(p, (0, 0, Z + .02 + .16 * k)) for p, k in zip(pos, u)]); yaw, pit = a.T; lens = np.full(FN, 30.); fst = np.full(FN, 5.); foc = np.linalg.norm(pos - [0, 0, Z], axis=1)
elif view == 'centre':    # floats up with the burst and lets the cloud close around it (centre_path.py)
    pos = np.load(CA + 'cam_centre.npy').astype(float)[:FN]; t_ = n_ / 60; yaw = -115 + 70 * u; pit = gaussian_filter1d(np.interp(t_, (39.2, 40.6, 43.4, 46.6, 52.4, 55, 58), (-4, -14, -46, -20, -8, -18, -24)), 28); lens = np.full(FN, 18.); fst = np.full(FN, 11.); foc = np.full(FN, .35)
elif view == 'ride':      # on a flying ball: 2119 is the front ball of the sideways jet, its camera place stays 45 mm free of everything (ride_pick.py); the red ball (0) flies in the thick of it, others cover the lens
    rb = int(A.get('ball', 2119)); tr = np.zeros((FN, 3)); off = float(A.get('off', .085))
    for f in range(2240, FN): tr[f] = np.load(CA + f'balls/{f:05d}.npy', mmap_mode='r')[rb, 8:11]      # always the whole flight: when each block only read its own piece, the camera jumped at the borders by up to 30 points of 960 (found 2026-12-23)
    tr[:2240] = tr[2240]; out_ = tr[min(FN - 1, 3000)] - [0, 0, Z]; out_ /= np.linalg.norm(out_)
    soft = np.clip((n_ / 60 - 52.7) / .9, 0, 1)[:, None]; soft = soft * soft * (3 - 2 * soft); raw = tr + out_ * off + [0, 0, .022]; pos = gaussian_filter1d(raw, 3, axis=0) * (1 - soft) + gaussian_filter1d(raw, 34, axis=0) * soft   # when the ball starts to bounce the camera goes on calmly
    pos = np.clip(pos, [-4.05, -4.45, .05], [4.85, 4.05, 5.]); see = gaussian_filter1d(tr, 3, axis=0) * (1 - soft) + gaussian_filter1d(tr, 34, axis=0) * soft
    a = np.array([aim(p, q) for p, q in zip(pos, see * (.75 - .55 * soft) + np.array([0, 0, Z]) * (.25 + .55 * soft))]); yaw, pit = a.T; yaw = np.degrees(np.unwrap(np.radians(yaw))); yaw = gaussian_filter1d(yaw, 4); pit = gaussian_filter1d(pit, 4); lens = np.full(FN, 22.); fst = np.full(FN, 11.); foc = np.full(FN, off + .02)
fst = fst * float(A.get('fmul', 1))      # test: wider (< 1) or smaller lens opening
fc, fd = curves(cam, 'film_cam'), curves(cd, 'film_lens', 'CAMERA'); K = KF.astype(float)
for i in range(3): curve(fc, 'location', i, K, pos[KF, i])
if ROT is None:
    for i, v in enumerate((90 + pit[KF], 0 * K, yaw[KF] - 90)): curve(fc, 'rotation_euler', i, K, np.radians(v))
else:
    cam.rotation_mode = 'QUATERNION'
    for i in range(4): curve(fc, 'rotation_quaternion', i, K, ROT[KF, i])
for p, v in (('lens', lens), ('dof.focus_distance', foc), ('dof.aperture_fstop', fst)): curve(fd, p, 0, K, v[KF])
if view == 'main' and lo < 330:
    pl = bpy.data.lights.new('PROBE', 'AREA'); pl.shape = 'DISK'; pl.size = .011; pl.color = (1., .90, .78); po = bpy.data.objects.new('PROBE', pl); S.collection.objects.link(po); po.parent = cam; po.location = (0, .0075, .001); po.rotation_euler = (math.radians(-6), 0, 0); po.visible_camera = False; tt = KF / 60.; u_ = np.clip((tt - 3.7) / 1.1, 0, 1); curve(curves(pl, 'film_probe', 'LIGHT'), 'energy', 0, K, float(A.get('probe', .011)) * (1 - u_ * u_ * (3 - 2 * u_)))
look.setup(S, W, H, int(A.get('s', 48)), A.get('q', 'film')); EV = S.view_settings.exposure + float(A.get('ev', 0)); ex = np.load(CA + 'exposure.npy') if view == 'main' and os.path.exists(CA + 'exposure.npy') and A.get('auto', '1') == '1' else np.zeros(FN)
S.cycles.caustics_reflective = True; S.cycles.glossy_bounces = 14 if A.get('q', 'film') == 'film' else 10; S.cycles.max_bounces = 24 if A.get('q', 'film') == 'film' else 16; S.cycles.adaptive_threshold = .035 if A.get('q', 'film') == 'film' else .06      # without the light from brass the channel is almost black
for kv in filter(None, A.get('set', '').split(';')): k, v = kv.split(':'); setattr(S.cycles, k, type(getattr(S.cycles, k))(float(v)) if not isinstance(getattr(S.cycles, k), str) else v)
if 'blur' in A: S.render.use_motion_blur = A['blur'] == '1'
S.render.use_persistent_data = A.get('keep', '0') == '1'      # keeping data on the card between pictures drew resting balls white or hollow (found 2026-12-23): only with nudge=1 (see balls.load_frame), and check with whites.py
if 'crop' in A: S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, a_, b_ = map(float, A['crop'].split(',')); S.render.border_min_y, S.render.border_max_y = 1 - b_, 1 - a_      # crop=left,right,top,bottom as parts of the picture: only this window, at full size
im = S.render.image_settings; im.file_format = 'JPEG' if FMT == 'jpg' else 'PNG'; im.quality = 93 if FMT == 'jpg' else 90; im.compression = 30; say('ready'); LAST = None
NR = 0
STILL = float(A.get('still', 0))      # picture points: balls and crumbs that move less than this while the shutter is open, or are out of the picture, get no motion blur. On a shared card every moving one costs 2 to 3 ms. 0 = all as they are. With keep=1 only use a huge number (nothing ever has blur), a changing choice needs keep=0
def calm(f):
    if ROT is not None: w_, x_, y_, z_ = ROT[f]; look_ = -np.array([2 * (x_ * z_ + w_ * y_), 2 * (y_ * z_ - w_ * x_), 1 - 2 * (x_ * x_ + y_ * y_)])
    else: a_, b_ = np.radians(yaw[f]), np.radians(pit[f]); look_ = np.array([math.cos(a_) * math.cos(b_), math.sin(a_) * math.cos(b_), math.sin(b_)])
    edge = math.cos(min(math.atan(20.65 / lens[f]) + .06, 1.5))
    def g(p0, p2): d = .5 * (p0 + p2) - pos[f]; r = np.maximum(np.linalg.norm(d, axis=1), .03); return (np.linalg.norm(p2 - p0, axis=1) / r * W * lens[f] / 36 < STILL) | ((d @ look_) / r < edge)
    return g
def ready(f):
    global LAST, NR
    f = min(f, FN - 1); NR += 1
    if f != LAST: balls.load_frame(BO, CA + f'balls/{f:05d}.npy', nudge=((1 if NR % 2 else -1) if A.get('nudge', '0') == '1' else 0), calm=calm(f) if STILL else None); LAST = f
    if burst:
        if f > SWITCH['wall'] - 1: k = min(max(f - WF, 1), len(w) - 2); m, a, b = w[k].astype(float), w[k - 1].astype(float), w[k + 1].astype(float); broken.set_wall(B['WALL'], m, m + (a - m) * .25, m + (b - m) * .25, f, [float(grow(f + d)) for d in (-.25, 0, .25)]); broken.grow_r3(B['R3'], float(grow(f)))
        if CD is not None: crumbs.load_frame(CO, CD, real[f], calm(f) if STILL else None)
    switch(f); S.frame_set(f); S.view_settings.exposure = EV + float(ex[f])
if __name__ == '__main__':
    if A.get('meter') == '1':
        im.file_format = 'OPEN_EXR'; im.color_depth = '32' if False else '16'; M = []
        for f in FR:
            ready(f); S.render.filepath = f'{out}/m_{f:05d}.exr'; bpy.ops.render.render(write_still=True); g = bpy.data.images.load(S.render.filepath); p = np.empty(W * H * 4, np.float32); g.pixels.foreach_get(p); p = p.reshape(H, W, 4)[..., :3] @ [.2126, .7152, .0722]; bpy.data.images.remove(g); os.remove(S.render.filepath); y_, x_ = np.mgrid[0:H, 0:W]; w_ = np.exp(-(((x_ / W - .5) / .38) ** 2 + ((y_ / H - .5) / .42) ** 2)); M.append((f, float(np.exp((np.log(np.clip(p, 2e-4, 6)) * w_).sum() / w_.sum())), float((np.clip(p, 0, 3) * w_).sum() / w_.sum()))); print('METER %d %.4f' % (M[-1][0], M[-1][1]), flush=True); np.save(f'{CA}meter_{FR[0]:05d}.npy', np.array(M))
        np.save(f'{CA}meter_{FR[0]:05d}.npy', np.array(M)); say('metered', len(M)); sys.exit(0)
    for f in FR:
        p = f'{out}/{f:05d}.{FMT}'
        if os.path.exists(p) and A.get('again', '0') == '0': continue
        t = time.time(); ready(f); t1 = time.time() - t; S.render.filepath = p if A.get('safe', '1') == '0' else f'{out}/tmp_{f:05d}.{FMT}'
        if A.get('dry') == '1': print('dry', f, '%.2f' % t1); continue
        bpy.ops.render.render(write_still=True)
        if A.get('safe', '1') != '0': os.replace(S.render.filepath, p)
        print('PICTURE %d prepare %.2f all %.2f s' % (f, t1, time.time() - t), flush=True)
    say('done', len(FR))
