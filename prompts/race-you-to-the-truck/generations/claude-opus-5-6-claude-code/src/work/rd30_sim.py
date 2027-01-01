"""rd30_sim.py: cloth on the graphics card, in the bike frame, in real seconds.   flock /root/shared/card.lock venv/bin/python rd30_sim.py woman jacket [f0 f1] [tag]
XPBD with small steps: threads that do not stretch, soft diagonals, bending, skin and shorts as obstacles with friction, cloth against itself, head wind with gusts, a longest reach from the skinned place.
Result: cache/rd30/sim_<who>_<what><tag>.npy  offsets from the skinned place in the local frame, 30 per real second, float16 metres x 10"""
import sys, time, os; sys.path.insert(0, "/root/collie/work"); os.environ.get("KIN") and sys.path.insert(0, os.environ["KIN"]); import numpy as np, warp as wp, ride, rd30_kin as K, rd30_bind as G
import os
wp.config.quiet = True; wp.init(); DEV = os.environ.get("DEV", "cuda:0"); D = "/root/collie/cache/rd30/"
who, what = sys.argv[1:3]; nf = int(float(ride.C.tau[-1]) * 30) + 1; f0, f1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, nf); tag = sys.argv[5] if len(sys.argv) > 5 else ""; SUB = 6; dt = 1 / 120 / SUB; w = who == "woman"
P_ = dict(jacket=dict(bend=.015, shear=.12, off=.0035, rho=.11, thick=.0055, self_=1), shorts=dict(bend=.10 if w else .05, shear=.6 if w else .25, off=.0016 if w else .003, rho=.20 if w else .15, thick=.005, self_=0 if w else 1))[what]
for q in sys.argv[6:]: k_, v_ = q.split("="); P_[k_] = float(v_)
v3 = wp.vec3
@wp.kernel
def skin(rest: wp.array(dtype=v3), wi: wp.array2d(dtype=int), ww: wp.array2d(dtype=float), R: wp.array(dtype=wp.mat33), o: wp.array(dtype=v3), base: int, br: float, dv: wp.array(dtype=v3), out: wp.array(dtype=v3)):
    i = wp.tid(); x = rest[i] + br * dv[i]; s = v3(0.0, 0.0, 0.0)
    for j in range(6): b = base + wi[i, j]; s = s + ww[i, j] * (R[b] * x + o[b])
    out[i] = s
@wp.kernel
def elb(p: wp.array(dtype=v3), e0: v3, d0: v3, e1: v3, d1: v3):
    i = wp.tid(); q = p[i] - e0; r = p[i] - e1; p[i] = p[i] + d0 * wp.exp(-wp.dot(q, q) / .00075) + d1 * wp.exp(-wp.dot(r, r) / .00075)
@wp.kernel
def mesh_pose(a: wp.array(dtype=v3), b: wp.array(dtype=v3), u: float, inv: float, p: wp.array(dtype=v3), vel: wp.array(dtype=v3)):
    i = wp.tid(); p[i] = a[i] * (1.0 - u) + b[i] * u; vel[i] = (b[i] - a[i]) * inv
@wp.kernel
def predict(x: wp.array(dtype=v3), xp: wp.array(dtype=v3), v: wp.array(dtype=v3), n: wp.array(dtype=v3), sa: wp.array(dtype=v3), sb: wp.array(dtype=v3), g: v3, wind: v3, t: float, spd: float, rho: float, lift: float, infl: wp.array(dtype=float), dt: float):
    i = wp.tid(); vs = (sb[i] - sa[i]) * 120.0; s = wp.rand_init(71); q = v3(x[i][0] * 9.0, x[i][1] * 7.0 + spd * t * 3.0, x[i][2] * 9.0 + t * 2.0); q2 = v3(x[i][0] * 4.0 + 30.0, x[i][1] * 3.0 + spd * t * 1.2, x[i][2] * 4.0 + t)
    gu = v3(wp.noise(s, q), .6 * wp.noise(s, q + v3(17.0, 0.0, 0.0)), wp.noise(s, q + v3(0.0, 0.0, 31.0))) * (.42 * spd); gu = gu + v3(wp.noise(s, q2), wp.noise(s, q2 + v3(0.0, 9.0, 0.0)), wp.noise(s, q2 + v3(5.0, 0.0, 0.0))) * (.30 * spd)
    rel = wind + gu - v[i]; vn = wp.dot(rel, n[i]); a = n[i] * (0.6 * vn * wp.abs(vn) / rho)
    fl = wp.max(0.0, -wp.dot(wp.normalize(wind + v3(0.0, -1.0e-4, 0.0)), n[i]) * -1.0 + .35); a = a + n[i] * (lift * spd * spd * fl * (1.0 + 1.3 * wp.noise(s, q2 * 1.7))) + n[i] * (infl[i] * spd * spd * (1.0 + .9 * wp.noise(s, q2 * 1.3 + v3(0.0, spd * t * .8, 7.0))))      # air caught under the jacket
    l = wp.length(a); a = a * (1.0 / (1.0 + l / 70.0)); vv = v[i] + (a + g) * dt; vv = vs + (vv - vs) * wp.exp(-2.2 * dt); m = wp.length(vv - vs)
    if m > 3.5: vv = vs + (vv - vs) * (3.5 / m)
    v[i] = vv; xp[i] = x[i]; x[i] = x[i] + vv * dt
@wp.kernel
def stretch(x: wp.array(dtype=v3), c: wp.array2d(dtype=int), L: wp.array(dtype=float), o: int, k: float, kc: float):
    i = wp.tid() + o; a = c[i, 0]; b = c[i, 1]; d = x[b] - x[a]; l = wp.length(d) + 1.0e-9; e = l - L[i]; q = k
    if e < 0.0: q = kc
    m = d * (0.5 * q * e / l); x[a] = x[a] + m; x[b] = x[b] - m
@wp.kernel
def bendk(x: wp.array(dtype=v3), c: wp.array2d(dtype=int), h: wp.array(dtype=float), o: int, k: float):
    i = wp.tid() + o; a = c[i, 0]; m = c[i, 1]; b = c[i, 2]; d = x[m] - (x[a] + x[m] + x[b]) / 3.0; l = wp.length(d)
    if l > h[i] and l > 1.0e-7: q = d * (k * (1.0 - h[i] / l)); x[a] = x[a] + .5 * q; x[b] = x[b] + .5 * q; x[m] = x[m] - q
@wp.kernel
def body(x: wp.array(dtype=v3), xp: wp.array(dtype=v3), m: wp.uint64, off: float, mu: float, dt: float, far: float):
    i = wp.tid(); q = wp.mesh_query_point_sign_normal(m, x[i], far)
    if q.result:
        c = wp.mesh_eval_position(m, q.face, q.u, q.v); d = x[i] - c; l = wp.length(d); s = l * q.sign
        if s < off:
            n = wp.mesh_eval_face_normal(m, q.face)
            if l > 1.0e-5: n = d * (q.sign / l)
            p = off - s; x[i] = x[i] + n * p; vel = wp.mesh_eval_velocity(m, q.face, q.u, q.v); t = (x[i] - xp[i]) - vel * dt; t = t - n * wp.dot(t, n); tl = wp.length(t) + 1.0e-9; x[i] = x[i] - t * wp.min(1.0, mu * p / tl)
@wp.kernel
def sheet(x: wp.array(dtype=v3), m: wp.uint64, off: float, use: wp.array(dtype=float)):
    i = wp.tid()
    if use[i] > 0.0:
        q = wp.mesh_query_point_no_sign(m, x[i], .03)
        if q.result:
            c = wp.mesh_eval_position(m, q.face, q.u, q.v); n = wp.mesh_eval_face_normal(m, q.face); s = wp.dot(x[i] - c, n)
            if s < off and s > -.026 and wp.length(x[i] - c - n * s) < .010: x[i] = x[i] + n * wp.min(off - s, .006)
@wp.kernel
def reach(x: wp.array(dtype=v3), sa: wp.array(dtype=v3), sb: wp.array(dtype=v3), u: float, r: wp.array(dtype=float)):
    i = wp.tid(); s = sa[i] * (1.0 - u) + sb[i] * u; d = x[i] - s; l = wp.length(d)
    if l > r[i]: x[i] = s + d * (r[i] / l)
@wp.kernel
def self_(g: wp.uint64, x: wp.array(dtype=v3), rest: wp.array(dtype=v3), h: float, near: float, out: wp.array(dtype=v3)):
    i = wp.tid(); p = x[i]; d = v3(0.0, 0.0, 0.0); n = int(0); it = wp.hash_grid_query(g, p, h); j = int(0)
    while wp.hash_grid_query_next(it, j):
        if j != i:
            q = p - x[j]; l = wp.length(q)
            if l < h and l > 1.0e-7 and wp.length(rest[i] - rest[j]) > near: d = d + q * (.5 * (h - l) / l); n = n + 1
    if n > 0: out[i] = d / float(n)
    else: out[i] = d
@wp.kernel
def addd(x: wp.array(dtype=v3), d: wp.array(dtype=v3)): i = wp.tid(); x[i] = x[i] + d[i]
@wp.kernel
def vel(x: wp.array(dtype=v3), xp: wp.array(dtype=v3), v: wp.array(dtype=v3), dt: float): i = wp.tid(); v[i] = (x[i] - xp[i]) / dt
@wp.kernel
def nzero(n: wp.array(dtype=v3)): n[wp.tid()] = v3(0.0, 0.0, 0.0)
@wp.kernel
def nadd(x: wp.array(dtype=v3), f: wp.array2d(dtype=int), n: wp.array(dtype=v3)):
    i = wp.tid(); a = f[i, 0]; b = f[i, 1]; c = f[i, 2]; q = wp.cross(x[b] - x[a], x[c] - x[a]); wp.atomic_add(n, a, q); wp.atomic_add(n, b, q); wp.atomic_add(n, c, q)
@wp.kernel
def nnorm(n: wp.array(dtype=v3)): i = wp.tid(); n[i] = wp.normalize(n[i])
B = K.Body(who); Z = G.bind(who, what); n = len(Z["v"]); A3 = lambda a: wp.array(np.asarray(a, np.float32), dtype=v3, device=DEV); AF = lambda a: wp.array(np.asarray(a, np.float32), dtype=float, device=DEV); AI = lambda a: wp.array(np.asarray(a, np.int32), dtype=int, device=DEV)
# poses of every 1/120 s of real time
t0 = time.time(); tau = np.arange(f0 * 4, f1 * 4 + 1) / 120.0; Ct = np.asarray(ride.C.tau, float); kf = np.interp(tau, Ct, np.arange(len(Ct))); Rs, Os, br, Ms, sp_ = [], [], [], [], []
for q in kf: a = K.lerp_args(who, q); a["tau"] = float(np.interp(q, np.arange(len(Ct)), Ct)); s = B.solve(a); Rs.append(s["R"]); Os.append(s["p"] - np.einsum("bij,bj->bi", s["R"], B.h)); br.append(s["br"]); Ms.append(a["M"]); sp_.append(a["speed"])
Rs, Os, Ms = np.array(Rs, np.float32), np.array(Os, np.float32), np.array(Ms); nT = len(tau); nb = B.nb; pos = Ms[:, :3, 3]; from_ = np.array([np.convolve(np.pad(pos[:, i], 12, mode="edge"), np.hanning(25) / np.hanning(25).sum(), "valid") for i in range(3)]).T; acc = np.gradient(np.gradient(from_, 1 / 120, axis=0), 1 / 120, axis=0) if nT > 30 else 0 * pos; acc[:14] = acc[14]; acc[-14:] = acc[-15]; al = np.linalg.norm(acc, axis=1)[:, None]; acc = acc / np.maximum(1, al / 14); gb = np.einsum("tji,tj->ti", Ms[:, :3, :3], np.array([0, 0, -9.81]) - acc); print(who, what, "poses %.1f s" % (time.time() - t0), "max a", al.max().round(1), "n", n, flush=True)
bo = np.argsort(-B.W, 1)[:, :6]; bw = np.take_along_axis(B.W, bo, 1); bw /= bw.sum(1)[:, None]; tri = lambda f4: np.concatenate([f4[:, [0, 1, 2]], f4[:, [0, 2, 3]]]); dvb = np.zeros_like(B.v); ch = B.W[:, [B.ix["spine01"], B.ix["spine02"]]].sum(1); dvb[:, 1] = .009 * ch * np.clip(B.v[:, 1] * 8, 0, 1); dvb[:, 0] = .005 * ch * np.clip(B.v[:, 0] / .15, -1, 1)
keepf = tri(B.f4); hd = B.W[:, [i for b, i in B.ix.items() if b[:4] in ("fing", "meta", "head") or b[:4] == "neck" and b != "neck01"]].sum(1); keepf = keepf[(hd[keepf] < .6).all(1)] if what == "jacket" else keepf[(B.W[:, [i for b, i in B.ix.items() if b.startswith(("upperarm", "lowerarm", "wrist", "meta", "finger", "head", "neck", "foot"))]].sum(1)[keepf] < .5).all(1)]
Rw, Ow = wp.array(Rs.reshape(-1, 3, 3), dtype=wp.mat33, device=DEV), A3(Os.reshape(-1, 3)); brest, bwi, bww, bdv = A3(B.v), wp.array(bo.astype(np.int32), dtype=int, device=DEV), wp.array(bw.astype(np.float32), dtype=float, device=DEV), A3(dvb); rest, wi, ww = A3(Z["v"]), wp.array(Z["wi"], dtype=int, device=DEV), wp.array(Z["ww"], dtype=float, device=DEV); zero = A3(np.zeros((n, 3)))
m = wp.Mesh(points=A3(B.v), indices=AI(keepf.ravel()), velocities=A3(np.zeros_like(B.v))); ba, bb = A3(B.v), A3(B.v); sa, sb = A3(Z["v"]), A3(Z["v"]); x, xp, v, nn, dd = [A3(np.zeros((n, 3))) for _ in range(5)]
ce, cs, cb = [wp.array(Z[q].astype(np.int32), dtype=int, device=DEV) for q in "esb"]; Le, Ls, hb = AF(Z["eL"]), AF(Z["sL"]), AF(Z["bh"]); rr = AF(Z["r"]); tr = tri(Z["f4"]); tr = np.concatenate([tr, Z["f3"]]) if len(Z["f3"]) else tr; tw = wp.array(tr.astype(np.int32), dtype=int, device=DEV); grid = wp.HashGrid(128, 128, 128, device=DEV)
sh = None
if what == "jacket":                                                       # the shorts lie under the jacket
    import os
    f_ = D + "simx_%s_shorts%s.npy" % (who, "")
    if os.path.exists(f_) and np.load(f_, mmap_mode="r").shape[1] == len(G.bind(who, "shorts")["v"]):
        SX = np.load(f_, mmap_mode="r"); ZS = G.bind(who, "shorts"); ns = SX.shape[1]; st = tri(ZS["f4"]); sh = wp.Mesh(points=A3(SX[min(f0, len(SX) - 1)]), indices=AI(st.ravel())); use = AF((Z["v"][:, 2] < B.J("pelvis")[2] + .20) & (np.abs(Z["v"][:, 0]) < .30))
def elbows(R_, O_):
    """place and push of the two elbow tips for every pose: a bent elbow is pointed"""
    out_ = np.zeros((len(R_), 2, 2, 3), np.float32)
    for q_, sd in enumerate("RL"):
        P_e = lambda bn: np.einsum("tij,j->ti", R_[:, B.ix[bn]], B.J(bn)) + O_[:, B.ix[bn]]; S_, E_, H_ = P_e("upperarm01." + sd), P_e("lowerarm01." + sd), P_e("wrist." + sd); u_, f_ = K.nz(E_ - S_), K.nz(H_ - E_); d_ = K.nz(u_ - f_); be = np.degrees(np.arccos(np.clip((u_ * f_).sum(1), -1, 1))); out_[:, q_, 0] = E_ + d_ * .034; out_[:, q_, 1] = d_ * (P_.get("elbow", .034) * np.clip((be - 15) / 50, 0, 1))[:, None]
    return out_
EL = elbows(Rs, Os) if what == "jacket" else None; aw_ = (np.isin(Z["wi"], [i for b, i in B.ix.items() if b.startswith(("upperarm", "lowerarm", "wrist"))]) * Z["ww"]).sum(1); v_ = Z["v"]; sh_ = B.J("upperarm01.R"); st_ = lambda q, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((q - a) / (b - a), 0, 1)); low_ = st_(-v_[:, 1], -.04, .05) * st_(-v_[:, 2], -(sh_[2] - .10), -(sh_[2] - .26)); arm_b = st_(-(v_[:, 1] - sh_[1]), -.01, .03) * st_(v_[:, 2], B.J("lowerarm01.R")[2] - .02, B.J("lowerarm01.R")[2] + .05)
INF = AF(0 * aw_ + (P_.get("infl", .18) * np.where(aw_ > .5, .30 + P_.get("sl", 0) * arm_b, 1.0 + P_.get("bk", 0) * low_) if what == "jacket" else 0.0))      # most air under the lower back and at the back of the upper arm
def skins(k, a, b):
    wp.launch(skin, len(B.v), [brest, bwi, bww, Rw, Ow, k * nb, float(br[k]), bdv, a], device=DEV); wp.launch(skin, n, [rest, wi, ww, Rw, Ow, k * nb, 0.0, zero, b], device=DEV)
    if EL is not None: e_ = [v3(*map(float, q)) for q in EL[k].reshape(4, 3)]; [wp.launch(elb, len(q), [q, *e_], device=DEV) for q in (a, b)]
def normals(): wp.launch(nzero, n, [nn], device=DEV); wp.launch(nadd, len(tr), [x, tw, nn], device=DEV); wp.launch(nnorm, n, [nn], device=DEV)
def solve_(c, L, cc, kern, *k):
    for j in range(len(cc) - 1): wp.launch(kern, int(cc[j + 1] - cc[j]), [x, c, L, int(cc[j]), *k], device=DEV)
def tick(k, k2, t, still=False):
    skins(k, ba, sa); skins(k2, bb, sb); spd = 0.0 if still else float(sp_[k]); g = v3(*map(float, gb[k])); wind = v3(0.0, -.50 * spd, 0.0); off = P_["off"]; normals()
    for s in range(SUB):
        u = (s + 1) / SUB; wp.launch(mesh_pose, len(B.v), [ba, bb, u, 120.0, m.points, m.velocities], device=DEV); m.refit(); wp.launch(predict, n, [x, xp, v, nn, sa, sb, g, wind, t + s * dt, spd, P_["rho"], P_.get("lift", .30 if what == "jacket" else .10), INF, dt], device=DEV)
        solve_(cs, Ls, Z["sc"], stretch, P_["shear"], P_["shear"] * .35); solve_(cb, hb, Z["bc"], bendk, P_["bend"]); solve_(ce, Le, Z["ec"], stretch, 1.0, P_.get("comp", .55))
        if P_["self_"] and s % 2 == 0: grid.build(x, P_["thick"]); wp.launch(self_, n, [grid.id, x, rest, P_["thick"], .020, dd], device=DEV); wp.launch(addd, n, [x, dd], device=DEV)
        if sh is not None: wp.launch(sheet, n, [x, sh.id, .0035, use], device=DEV)
        wp.launch(reach, n, [x, sa, sb, u, rr], device=DEV); wp.launch(body, n, [x, xp, m.id, off, .35, dt, .11], device=DEV); wp.launch(vel, n, [x, xp, v, dt], device=DEV)
R0, O0 = [], []; pre = int(P_.get("pre", 150)); a = K.lerp_args(who, kf[0]); a["tau"] = float(tau[0]); s0 = B.solve(a)     # from the resting pose into the first one
for i in range(pre + 1): q = B.ramp(s0, K.sm(min(1, i / max(1, pre - 40)))); R0.append(q["R"]); O0.append(q["p"] - np.einsum("bij,bj->bi", q["R"], B.h))
EL_ = EL; EL = elbows(np.array(R0, np.float32), np.array(O0, np.float32)) if EL is not None else None; Rw_, Ow_, br_ = Rw, Ow, br; Rw, Ow = wp.array(np.array(R0, np.float32).reshape(-1, 3, 3), dtype=wp.mat33, device=DEV), A3(np.array(O0).reshape(-1, 3)); br = [0.0] * (pre + 1); gb_, sp__ = gb, sp_; gb = np.repeat(gb[:1], pre + 1, 0); sp_ = [0.0] * (pre + 1); skins(0, ba, x); sh_ = sh; sh = None
for i in range(pre): tick(i, i + 1, i / 120, True)
Rw, Ow, br, gb, sp_, sh, EL = Rw_, Ow_, br_, gb_, sp__, sh_, EL_
nF = f1 - f0; out = np.empty((nF, n, 3), np.float32); xs = np.empty((nF, n, 3), np.float32); strain = []; t0 = time.time()
for f in range(nF):
    out[f] = x.numpy(); el_ = EL; EL = None; skins(f * 4, ba, sa); xs[f] = sa.numpy(); EL = el_
    if f % 100 == 0: print("  at", f, round(time.time() - t0), "s", flush=True)
    if f % 15 == 0: e = Z["e"]; l = np.linalg.norm(out[f][e[:, 0]] - out[f][e[:, 1]], axis=1) / Z["eL"]; strain.append((f + f0, np.percentile(l, [2, 50, 98, 99.9]).round(3).tolist(), round(float(np.linalg.norm(out[f] - xs[f], axis=1).mean()) * 1000, 1)))
    if sh is not None: sh.points.assign(A3(SX[min(f + f0, len(SX) - 1)])); sh.refit()
    if f < nF - 1 or True:
        for j in range(4): tick(f * 4 + j, f * 4 + j + 1, (f0 + f) / 30 + j / 120)
print("sim %.1f s for %d pictures" % (time.time() - t0, nF)); [print("  ", *q) for q in strain[::max(1, len(strain) // 10)]]; assert np.isfinite(out).all()
np.save(D + "simx_%s_%s%s.npy" % (who, what, tag), out)
# offsets in the local frame of the skin

of = np.empty((nF, n, 3), np.float32)
for f in range(nF): Af = np.einsum("nk,nkij->nij", Z["ww"], Rs[f * 4][Z["wi"]]); of[f] = np.linalg.solve(Af, (out[f] - xs[f])[..., None])[..., 0]
np.save(D + "sim_%s_%s%s.npy" % (who, what, tag), np.round(np.clip(of, -.16, .16) * 200000).astype(np.int16)); print("written", of.shape, "largest offset mm", (np.abs(of).max() * 1000).round(1))
