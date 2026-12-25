"""The army shirt of the nine riders of 1913: flannel that hangs. Used by folk_ride.build only (spec "flannel"); everybody else keeps folk_wear.shirt_trousers.
Difference to folk_wear: the shoulder under the cloth is slimmer, cuffs and waist slide along the body while the cloth falls (real spare length instead of air), soft against pressing together, pockets and strip are flat pieces with an edge."""
import os, json, numpy as np
import folk_human as H, folk_dress as DR, folk_wear as FW
from folk_human import unit


def laplace(v, F, it, m, k=.5):
    """plain smoothing where m > 0 (flattens folds)"""
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))]); i, j = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]; n = len(v); d = np.maximum(np.bincount(i, minlength=n), 1)[:, None]; w = (k * m)[:, None]
    for _ in range(it): v = v + w * (np.stack([np.bincount(i, v[j, a], n) for a in range(3)], 1) / d - v)
    return v


def slim(h, r1=.047, r2=.041):
    """the muscle of the upper arm gives way under the cloth: the shirt falls from the corner of the shoulder and not over a ball. -> shift of the posed body for the simulation"""
    s = h.k / .1; b = h.body(); W = h.b["W"][:13380]; I = h.I; out = np.zeros((len(b), 3)); B = b[:13380]
    for q in "lr":
        a, c = h.P[I["upperarm_" + q]], h.P[I["lowerarm_" + q]]; ax = unit(c - a); ln = np.linalg.norm(c - a); d = B - a; t = d @ ax; o = d - t[:, None] * ax; r = np.linalg.norm(o, axis=1); m = np.clip(W[:, [I["upperarm_" + q], I["clavicle_" + q]]].sum(1) * 1.6 - .4, 0, 1) * np.clip((t + .005 * s) / (.03 * s), 0, 1) * np.clip((.92 * ln - t) / (.2 * ln), 0, 1); lim = np.interp(t / ln, [0, .35, .9], [r1, r1 * .96, r2]) * s; k = np.where(r > lim, lim / np.maximum(r, 1e-6), 1.); out[:13380] += o * ((k - 1) * m)[:, None]
    return out


def colours(E, n):
    """sorts pairs so that no point is used twice in one group"""
    used = [set() for _ in range(n)]; c = np.zeros(len(E), int)
    for k, (a, b) in enumerate(E.tolist()):
        q = 0; ua, ub = used[a], used[b]
        while q in ua or q in ub: q += 1
        c[k] = q; ua.add(q); ub.add(q)
    return [np.flatnonzero(c == q) for q in range(c.max() + 1)]


_C = """#include <math.h>
void solve(double*x,const double*w,int m,const int*I,const int*J,const double*L0,const double*ks,const double*kp){
 for(int e=0;e<m;e++){double*a=x+3*I[e],*b=x+3*J[e];double d0=b[0]-a[0],d1=b[1]-a[1],d2=b[2]-a[2];double l=sqrt(d0*d0+d1*d1+d2*d2)+1e-12,wi=w[I[e]],wj=w[J[e]],q=wi+wj;double c=(l-L0[e])/l/(q>1e-9?q:1e-9);c*=c>0?ks[e]:kp[e];d0*=c;d1*=c;d2*=c;a[0]+=d0*wi;a[1]+=d1*wi;a[2]+=d2*wi;b[0]-=d0*wj;b[1]-=d1*wj;b[2]-=d2*wj;}}
void push(double*x,const double*w,int m,const int*ids,const int*T,const double*ba,const double*P,const double*N,double gap,double mu,const double*base,const double*go,double deep){
 for(int e=0;e<m;e++){double c[3]={0,0,0},n[3]={0,0,0},g[3]={0,0,0};for(int k=0;k<3;k++){int v=T[3*e+k];double b=ba[3*e+k];for(int a=0;a<3;a++){c[a]+=b*P[3*v+a];n[a]+=b*N[3*v+a];if(go)g[a]+=b*go[3*v+a];}}
  double l=sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]);if(l<1e-12)l=1e-12;for(int a=0;a<3;a++)n[a]/=l;double*p=x+3*ids[e],wi=w[ids[e]];double d=(p[0]-c[0])*n[0]+(p[1]-c[1])*n[1]+(p[2]-c[2])*n[2];if(!(d<gap&&d>deep))continue;
  double q[3],s=0;for(int a=0;a<3;a++){p[a]+=n[a]*(gap-d)*wi;q[a]=p[a]-base[3*ids[e]+a]-g[a];s+=q[a]*n[a];}double r=0;for(int a=0;a<3;a++){q[a]-=n[a]*s;r+=q[a]*q[a];}r=sqrt(r);if(r<1e-9)r=1e-9;double f=mu*(gap-d)/r;if(f>1)f=1;for(int a=0;a<3;a++)p[a]-=f*q[a]*wi;}}
"""


def compiled():
    """the two inner loops of fall() in C (same steps, same order, many times quicker); None if there is no compiler: then numpy does it"""
    import ctypes, hashlib, subprocess
    so = os.path.abspath("tmp/keep/fall_%s.so" % hashlib.md5(_C.encode()).hexdigest()[:10])
    try:
        if not os.path.exists(so): os.makedirs("tmp/keep", exist_ok=True); a = f"{so[:-3]}_{os.getpid()}"; open(a + ".c", "w").write(_C); subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", a + ".so", a + ".c", "-lm"], check=True); os.replace(a + ".so", so); os.remove(a + ".c")
        return ctypes.CDLL(so)
    except Exception as e: print("FALL without C:", e); return None


def fall(h, v, F, W, pin, slide, grow, move=34, rest=36, sub=14, bend=.12, press=.45, thick=.0050, seed=1, damp=.985, grav=5., tag=""):
    """cloth of nearly fixed length (position based, small steps): moves with the body from the rest pose into the final one and falls into folds. Some seconds. grow = spare length per point"""
    import time, hashlib; from mathutils.bvhtree import BVHTree; from mathutils import Vector
    by = lambda a: np.asarray(a, np.float32).tobytes(); key = hashlib.md5(b"f1" + by(v) + by(pin) + by(slide) + by(grow) + by(W.sum(0)) + by(h.mats()) + by(h.v0[:13380:7]) + by(h.squash[:13380]) + repr((len(F), move, rest, sub, bend, press, thick, seed, damp, grav)).encode()).hexdigest()[:12]; keep = f"tmp/keep/fall_{tag}_{key}.npy"
    if os.environ.get("FOLK_DRAPE") == "last": import glob; keep = max(glob.glob(f"tmp/keep/fall_{tag}_*.npy"), key=os.path.getmtime); assert len(np.load(keep)) == len(v)          # only the face is new: the cloth stays as it hung before
    if os.path.exists(keep): print("FALL", tag, "from", keep, flush=True); return np.load(keep).astype(float)
    t0 = time.time(); n = len(v); rg = np.random.default_rng(seed); s = h.k / .1; b = h.b; fr = move + rest; ease = lambda x: x * x * (3 - 2 * x); T = [ease(min(1, i / move)) for i in range(fr)]; full = h.mats(1.); A = [h.mats(t) if t < 1 else full for t in T]; sk = lambda v_, W_, a: (lambda q: np.einsum("nij,nj->ni", q[..., :3], v_) + q[..., 3])(np.einsum("nb,bij->nij", W_, a))
    far = b["W"][:13380][:, [i for m, i in h.I.items() if m in ("head", "foot_l", "foot_r", "ball_l", "ball_r") or m[:5] in ("thumb", "index", "middl", "ring_", "pinky")]].sum(1) > .7; bt = np.array([[f[0], f[i], f[i + 1]] for q in b["body"] for f in [b["F"][q]] if not far[f].all() for i in range(1, len(f) - 1)]); sq = h.squash[:13380]
    E_ = set(); quad = np.array([f for f in F if len(f) == 4])
    for f in F:
        for i in range(len(f)): a, c = f[i], f[(i + 1) % len(f)]; E_.add((min(a, c), max(a, c)))
    E1 = np.array(sorted(E_)); E2 = np.concatenate([quad[:, [0, 2]], quad[:, [1, 3]]]); nb = [set() for _ in range(n)]; fl = [set() for _ in range(n)]
    for a, c in E1.tolist(): nb[a].add(c); nb[c].add(a)
    for f in quad.tolist():
        for x in f: fl[x].update(f)
    go_ = {}                                                           # straight on along the weave: coming from a over x one gets to c
    for x in range(n):
        if len(nb[x]) != 4: continue
        for a in nb[x]:
            c = [y for y in nb[x] if y != a and y not in fl[a]]
            if len(c) == 1: go_[(a, x)] = c[0]
    E3 = np.array([(a, c) for (a, x), c in go_.items() if a < c]); far_ = []
    for a in range(n):                                                 # tethers: eight stitches on, never farther away than the cloth is long
        for x in nb[a]:
            p = [a, x]
            while len(p) < 9 and (p[-2], p[-1]) in go_: p.append(go_[(p[-2], p[-1])])
            if len(p) == 9 and a < p[-1]: far_.append(p)
    far_ = np.array(far_); nz = np.zeros(n)
    for _ in range(7): d = unit(rg.normal(0, 1, 3)); nz += np.sin(v @ d * U_(rg, 40, 110) / s + rg.uniform(0, 6.28)) / 7 ** .5
    gr = 1 + .006 * nz; gx = grow * (1 + .35 * nz); J_ = h.J; I_ = h.I; mirror = np.array([-1., 1, 1]); ab = lambda p, q: unit(J_[I_[q]] - J_[I_[p]]); wl_ = W[:, I_["lowerarm_l"]] + W[:, I_["lowerarm_r"]] + W[:, I_["hand_l"]] + W[:, I_["hand_r"]]; wu_ = np.clip(arm_(W, h) - wl_, 0, 1); dr = wl_[:, None] * ab("lowerarm_l", "hand_l") + wu_[:, None] * ab("upperarm_l", "lowerarm_l"); dr = dr * np.where(v[:, :1] < 0, mirror, 1.) + np.clip(1 - wl_ - wu_, 0, 1)[:, None] * [0, 0, 1.]; dr = unit(dr)          # spare cloth lies along the arm and up the trunk, not round them
    grl = lambda i, j: (gr[i] + gr[j]) / 2 + (gx[i] + gx[j]) / 2 * (.22 + .78 * ((unit(v[j] - v[i]) * dr[i]).sum(1)) ** 2); sets = []
    for E, k, kp in ((E1, 1., press), (E2, .35, .35 * press), (E3, bend * .35, bend)):
        L0 = np.linalg.norm(v[E[:, 0]] - v[E[:, 1]], axis=1) * grl(E[:, 0], E[:, 1])
        for g in colours(E, n): sets.append((E[g, 0], E[g, 1], L0[g], k, kp))
    L4 = sum(np.linalg.norm(v[far_[:, i]] - v[far_[:, i + 1]], axis=1) * grl(far_[:, i], far_[:, i + 1]) for i in range(8)); E4 = far_[:, [0, 8]]
    for g in colours(E4, n): sets.append((E4[g, 0], E4[g, 1], L4[g], 1., 0.))
    fixed = pin > .985; w = np.where(fixed, 0., 1.); soft = np.where(fixed, 0, pin ** 2 * .5)[:, None]; x = sk(v, W, A[0]) + rg.normal(0, .0006, (n, 3)); vel = np.zeros((n, 3)); dt = 1 / 25. / sub; Bp = sk(h.v0[:13380], b["W"][:13380], A[0]); Xp = x.copy(); arm = W[:, [i for m, i in h.I.items() if m.split("_")[0] in ("upperarm", "lowerarm", "hand")]].sum(1); sl = np.flatnonzero((arm > .75) & ~fixed); tq = np.array([[f[0], f[i], f[i + 1]] for f in F if arm[f].max() < .45 for i in range(1, len(f) - 1)])
    def nearest(P_, tri, ids, reach):
        bv = BVHTree.FromPolygons(P_.tolist(), tri.tolist(), all_triangles=True); K = np.full(len(ids), -1); B_ = np.zeros((len(ids), 3))
        for i, p in enumerate(x[ids].tolist()):
            c, m, k, d = bv.find_nearest(p, reach)
            if c is not None: K[i] = k; B_[i] = c
        ok = K >= 0; t3 = tri[np.maximum(K, 0)]; a, e1, e2 = P_[t3[:, 0]], P_[t3[:, 1]] - P_[t3[:, 0]], P_[t3[:, 2]] - P_[t3[:, 0]]; d = B_ - a; d00, d01, d11, d20, d21 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1), (d * e1).sum(1), (d * e2).sum(1); D = np.maximum(d00 * d11 - d01 ** 2, 1e-16); y, z = (d11 * d20 - d01 * d21) / D, (d00 * d21 - d01 * d20) / D; return ids[ok], t3[ok], np.stack([1 - y - z, y, z], 1)[ok]
    import ctypes as ct; lib = compiled(); D_ = lambda a: np.ascontiguousarray(a, np.float64); N_ = lambda a: np.ascontiguousarray(a, np.int32); ptr = lambda a: None if a is None else a.ctypes.data_as(ct.c_void_p); dbl = ct.c_double
    if lib: SI, SJ, SL = N_(np.concatenate([a[0] for a in sets])), N_(np.concatenate([a[1] for a in sets])), D_(np.concatenate([a[2] for a in sets])); SK, SP = D_(np.concatenate([np.full(len(a[0]), a[3]) for a in sets])), D_(np.concatenate([np.full(len(a[0]), a[4]) for a in sets])); w = D_(w)
    def push(x, ids, t3, ba, P_, Nv, gap, mu, base, go=None, deep=-.06):
        if lib:
            a = [N_(ids), N_(t3), D_(ba), D_(P_), D_(Nv), D_(base), None if go is None else D_(go)]; lib.push(ptr(x), ptr(w), len(ids), *[ptr(q) for q in a[:5]], dbl(gap), dbl(mu), ptr(a[5]), ptr(a[6]), dbl(deep)); return
        c = np.einsum("nk,nkd->nd", ba, P_[t3]); m = unit(np.einsum("nk,nkd->nd", ba, Nv[t3])); d = ((x[ids] - c) * m).sum(1); hit = (d < gap) & (d > deep); i = ids[hit]; mv = m[hit] * (gap - d[hit])[:, None] * w[i][:, None]; x[i] += mv; q = x[i] - base[i] - (0 if go is None else np.einsum("nk,nkd->nd", ba[hit], go[t3[hit]])); m = m[hit]; tan = q - m * (q * m).sum(1)[:, None]; x[i] -= np.minimum(1, mu * (gap - d[hit]) / np.maximum(np.linalg.norm(tan, axis=1), 1e-9))[:, None] * tan * w[i][:, None]
    al = np.arange(n)[~fixed]; ba_ = b["W"][:13380][:, [i for m, i in h.I.items() if m.split("_")[0] in ("upperarm", "lowerarm", "hand")]].sum(1)[bt].mean(1) > .5          # sleeves know the arm only, the trunk of the shirt only the trunk
    for f in range(fr):
        Bn = sk(h.v0[:13380], b["W"][:13380], A[f]) + T[f] ** 3 * sq; Xn = sk(v, W, A[f]) + slide * T[f]; con = [nearest(Bn, t_, i_, .07) for t_, i_ in ((bt[ba_], al[arm[al] > .75]), (bt[~ba_], al[arm[al] < .25]), (bt, al[(arm[al] >= .25) & (arm[al] <= .75)]))]; con = [np.concatenate(c) for c in zip(*con)]; Nv = H.normals(Bn, bt); far2 = f > move * .5; dB = Bn - Bp
        if far2 and len(tq): Pq = x.copy(); Nq = H.normals(Pq, tq); co2 = nearest(Pq, tq, sl, .03)
        for k in range(sub):
            u = (k + 1) / sub; old = x.copy(); vel[:, 2] -= grav * dt; x = x + vel * dt * w[:, None]; tgt = Xp + (Xn - Xp) * u; x[fixed] = tgt[fixed]; x += soft * (tgt - x)
            if lib: x = np.ascontiguousarray(x, np.float64); lib.solve(ptr(x), ptr(w), len(SI), ptr(SI), ptr(SJ), ptr(SL), ptr(SK), ptr(SP))
            for i, j, L0, ks, kp in ([] if lib else sets):
                d = x[j] - x[i]; l = np.sqrt((d * d).sum(1)) + 1e-12; wi, wj = w[i], w[j]; c = (l - L0) / l / np.maximum(wi + wj, 1e-9); c = (c * np.where(c > 0, ks, kp))[:, None] * d; x[i] += c * wi[:, None]; x[j] -= c * wj[:, None]
            Bu = Bp + dB * u; push(x, *con, Bu, Nv, thick * s, .5, old, dB / sub)
            if far2 and len(tq): push(x, *co2, Pq, Nq, .0045 * s, .3, old, None, -.018)
            vel = (x - old) / dt * damp; sp = np.linalg.norm(vel, axis=1); vel *= np.minimum(1, 3. / np.maximum(sp, 1e-9))[:, None]
        Bp, Xp = Bn, Xn
        if f % 10 == 9 or f == fr - 1: e = np.linalg.norm(x[E1[:, 0]] - x[E1[:, 1]], axis=1) / np.linalg.norm(v[E1[:, 0]] - v[E1[:, 1]], axis=1); print("FALL", tag, f, "stretch", np.nanpercentile(e, [1, 50, 99, 100]).round(2), "lost", int(np.isnan(x).any(1).sum()), "speed %.0f mm/s" % (np.nanmedian(sp) * 1000), round(time.time() - t0, 1), "s", flush=True)
    e = np.linalg.norm(x[E1[:, 0]] - x[E1[:, 1]], axis=1) / np.linalg.norm(v[E1[:, 0]] - v[E1[:, 1]], axis=1); q = v[E1[e > 2.2]].mean(1); print("FALL", tag, "torn", len(q), "at", [tuple(q[i].round(2)) for i in range(0, len(q), max(1, len(q) // 12))], "arm", h.J[h.I["upperarm_l"]].round(2), h.J[h.I["lowerarm_l"]].round(2), h.J[h.I["hand_l"]].round(2), "waist", h.J[h.I["spine_01"]].round(2))
    print("FALL", tag, n, "points", [len(e) for e in (E1, E2, E3)], round(time.time() - t0, 1), "s, still moving %.1f mm/s" % (np.median(sp) * 1000), flush=True); os.makedirs("tmp/keep", exist_ok=True); np.save(keep, x.astype(np.float32)); return x


def arm_(W, h): return W[:, [i for m, i in h.I.items() if m.split("_")[0] in ("upperarm", "lowerarm", "hand")]].sum(1)


def U_(rg, a, b): return rg.uniform(a, b)


def flannel(h, solids, o, tag):
    """like folk_wear.shirt_trousers, o also: cuffslide, waistslide (metres of spare length), puff -> [(v, F) shirt, (v, F) trousers]"""
    s = h.k / .1; J, I = h.J, h.I; rg = np.random.default_rng(o.get("seed", 1) + 900); U = rg.uniform; wz = J[I["spine_01"]][2] + .015 * s; nk = J[I["neck_01"]]; kz, az = J[I["calf_l"]][2], J[I["foot_l"]][2]; el, wr = J[I["lowerarm_l"]], J[I["hand_l"]]; ax = unit(wr - el); ln = np.linalg.norm(wr - el); sh = J[I["upperarm_l"]]; ua = unit(el - sh); lu = np.linalg.norm(el - sh); lo = o.get("loose", .02)
    roll = o.get("rolled"); cs = o.get("cuffslide", .030) * s * (1. if roll else .6); rolled = min(1.02, (roll or .99) + cs / ln); ws = o.get("waistslide", .035) * s
    mir = lambda v: np.stack([np.abs(v[:, 0]), v[:, 1], v[:, 2]], 1); arm = lambda v: np.clip((np.abs(v[:, 0]) - sh[0] + .01 * s) / (.05 * s), 0, 1)
    def keep(v):                                                       # the bought-in collar goes away as a whole (cut through its stand, what is left of its points is a loose island and dropped); collar() makes the new one
        d = v - nk; an = np.degrees(np.arctan2(np.abs(d[:, 0]), d[:, 1])); zc = np.interp(an, [0, 30, 50, 70, 90, 110, 130, 150, 165, 180], [8, 10, 12, 10, 5, -5, -18, -30, -34, -34]) * .001 * s; rc = np.interp(an, [0, 90, 110, 130, 150], [.070, .072, .077, .086, .098]) * s
        return ~((np.hypot(d[:, 0], d[:, 1]) < rc) & (d[:, 2] > zc)) & (v[:, 2] > wz - .035 * s - ws) & ~(((mir(v) - el) @ ax > ln * rolled) & (np.abs(v[:, 0]) > .28 * s))
    lev = max(float(unit(h.P[I["hand_" + q]] - h.P[I["lowerarm_" + q]])[2]) for q in "lr"); flat = float(np.clip((lev + .20) / .20, 0, 1)); print("FALL", tag, "without slope: forearm %.2f, level %.2f" % (lev, flat), flush=True)          # level forearms: spare cloth would hang down as a bag
    def under(v): d = mir(v) - sh; t = d @ ua; return np.clip(-(d - t[:, None] * ua)[:, 2] / (.03 * s), 0, 1) * np.clip((.62 * lu - t) / (.25 * lu), 0, 1)          # little air in the armpit, else the sleeve hangs like a wing
    def wide(v): z = v[:, 2]; top = np.clip((sh[2] + .03 * s - z) / (.16 * s), 0, 1); body = lo * (.16 + .84 * top) * (1 - arm(v)); al = np.clip(((mir(v) - el) @ ax) / ln, -1, 1); return body + arm(v) * lo * (1 - .45 * flat) * np.interp(al, [-1, -.62, -.2, .15, .6], [.16, .55, 1.1, 1.1, .8]) * (1 - .65 * under(v))
    sw = DR.Wear("elvs_male_shirt_untucked_bd1", h, 0, o.get("fine", 2), keep, 14, wide); v = sw.v
    cw = .6 * np.clip((v[:, 2] - nk[2] + .085 * s) / (.03 * s), 0, 1) * np.clip((nk[1] - .025 * s - v[:, 1]) / (.03 * s), 0, 1) * np.clip((.075 * s - np.abs(v[:, 0])) / (.03 * s), 0, 1); v[:, 0] *= 1 - cw; z = v[:, 2]; nd = np.hypot(v[:, 0], (v[:, 1] - nk[1]) * .9); col = np.clip((z - (nk[2] - .062 * s)) / (.012 * s), 0, 1) * np.clip((.105 * s - nd) / (.012 * s), 0, 1); FW.snug(h, v, col, o["collar"]) if "collar" in o else None
    al = (mir(v) - el) @ ax; far = np.abs(v[:, 0]) > .28 * s; cuff = np.clip((al - (ln * rolled - .030 * s)) / (.012 * s), 0, 1) * far; pin = np.maximum(col, cuff); wl = wz - ws; low = np.clip((wl + .050 * s - z) / (.02 * s), 0, 1) * (~far); sw.v = v - H.normals(v, sw.F) * (low * (lo * .9 + .002) + cuff * lo * .45)[:, None]; pin = np.maximum(pin, np.clip((wl + .042 * s - z) / (.010 * s), 0, 1) * (~far))
    slide = np.zeros_like(v)                                           # posed: cuffs go up the forearm, the waist goes up the trunk
    for q, sg in (("l", 1), ("r", -1)): e_ = unit(h.P[I["lowerarm_" + q]] - h.P[I["hand_" + q]]); slide += (cuff * (np.sign(v[:, 0]) == sg))[:, None] * e_ * cs * U(.75, 1.25)
    up = unit(h.P[I["spine_02"]] - h.P[I["pelvis"]]); slide += (np.clip((wl + .06 * s - z) / (.02 * s), 0, 1) * (~far))[:, None] * up * ws
    hem = o.get("hem", 0.); end = kz + hem * s if hem < 0 else az + hem * s; bag = o.get("bag", .010); wide2 = lambda v: .004 + bag * np.clip((wz - .06 * s - v[:, 2]) / (.10 * s), 0, 1) + o.get("flare", 0) * np.exp(-((v[:, 2] - kz - .22 * s) / (.14 * s)) ** 2) * np.clip((np.abs(v[:, 0]) - .10 * s) / (.07 * s), 0, 1); pa = DR.Wear("toigo_wool_pants", h, 0, o.get("fine2", 1), lambda v: (v[:, 2] < wz + .012 * s) & (v[:, 2] > end), 8, wide2); zp = pa.v[:, 2]; p2 = np.maximum(np.clip((zp - (wz - .014 * s)) / (.012 * s), 0, 1), np.clip((end + .022 * s - zp) / (.018 * s), 0, 1) if hem < 0 else 0)
    r0 = DR.drape(tag, [dict(v=pa.v, F=pa.F, W=pa.W, pin=p2, grow=o.get("grow2", .02), bend=o.get("bend2", 1.), mass=.38, stiff=28)], h, solids)          # breeches as before, shirt on its own
    gm = np.clip(np.interp(al / ln, [-1.0, -.55, -.15, .3, .9], [0, .35, 1., 1., .5]) * arm(v) + (1 - arm(v)) * np.interp(z, [wl, wl + .10 * s, sh[2] - .16 * s, sh[2] - .04 * s], [.7, .55, .25, 0]), 0, 1); pk = pocket_mask(h, v); gm *= (1 - pk) * (1 - .72 * flat * arm(v)); g = o.get("grow", .06)
    sq = getattr(h, "squash", None); h.squash = (0 if sq is None else sq) + slim(h); rs = [fall(h, sw.v, sw.F, sw.W, pin, slide, g * gm, bend=o.get("bend", .12), press=o.get("press", .9), grav=o.get("grav", 9.8), rest=o.get("rest", 24), seed=o.get("seed", 1), tag=tag)]; h.squash = sq
    new = laplace(rs[0], sw.F, 14, pk * .9); new = laplace(new, sw.F, 1, 1 - pin, .35); fo = o.get("folds", 0)
    if fo: new = new + FW.creases(sw.v, sw.F, sw.W, new, h, "shirt", o.get("seed", 1) + 50, fo) * ((1 - pin) * (1 - pk))[:, None]
    if flat > 0:                                                       # what hangs far below a level arm is drawn up towards the bone
        for q, sg in (("l", 1), ("r", -1)):
            A_, B_, C_ = h.P[I["upperarm_" + q]], h.P[I["lowerarm_" + q]], h.P[I["hand_" + q]]; sd = np.sign(v[:, 0]) == sg; pr = lambda a, b: a + np.clip(((new - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)[:, None] * (b - a); p1, p2 = pr(A_, B_), pr(B_, C_); d1, d2 = np.linalg.norm(new - p1, axis=1), np.linalg.norm(new - p2, axis=1); near_ = np.where((d2 < d1)[:, None], p2, p1); d_ = np.minimum(d1, d2); up_ = ((new - A_) @ unit(B_ - A_)) / np.linalg.norm(B_ - A_); dm = .057 * s; tgt = dm + .18 * np.maximum(d_ - dm, 0); m = min(1., 3 * flat) * np.clip(arm_(sw.W, h) * 2.5 - 1.2, 0, 1) * sd * np.clip((up_ - .35) / .25, 0, 1); new = new + (near_ - new) * (np.where(d_ > dm, 1 - tgt / np.maximum(d_, 1e-6), 0) * m)[:, None]
    if o.get("deep"):
        q_ = al / ln; ea = arm(v); elb = ea * np.exp(-((q_ - .02) / .30) ** 2); pit = np.exp(-(np.hypot((np.abs(v[:, 0]) - sh[0] + .015 * s) / 1.0, (v[:, 2] - sh[2] + .10 * s) / 1.3) / (.075 * s)) ** 2); m = np.clip(elb + .9 * pit + .35 * ea, 0, 1) * (1 - pin) * (1 - pk); d = new - laplace(new, sw.F, 12, np.ones(len(new)), .5); d *= np.minimum(1, .010 * s / np.maximum(np.linalg.norm(d, axis=1), 1e-9))[:, None]; c_ = FW.creases(sw.v, sw.F, sw.W, new, h, "shirt", o.get("seed", 1) + 50, 1.); new = new + o["deep"] * (1.1 * d + .85 * c_) * m[:, None]; new = laplace(new, sw.F, 1, m, .3)
    if o.get("band"):                                                  # a long sleeve is gathered into its wristband
        h.wrist = {}
        for q, sg in (("l", 1), ("r", -1)):
            h.wrist[q] = wristband(h, q, o.get("seed", 1)); lim_ = h.wrist[q][1]; b_, e_, wx, tx, L_ = cone(h, q); m = far & (np.sign(v[:, 0]) == sg) & (al > -.15 * s); d = new - b_; u = d @ e_ / L_; oo = d - (u * L_)[:, None] * e_; r = np.linalg.norm(oo, axis=1); lim = lim_(np.arctan2(oo @ tx, oo @ wx)) - .0045 * s + np.maximum(0, u - BD[1] + .025) * L_ * .85; k = np.where(m & (u < BD[1] + .25) & (r > lim), lim / np.maximum(r, 1e-6), 1.); new = new + oo * (k - 1)[:, None] + (np.maximum(u, BD[0] + .07) - u)[:, None] * L_ * e_ * m[:, None]
            g_ = m * np.exp(-((u - BD[1] - .06) / .07) ** 2) * (~sw.rim); new = laplace(new, sw.F, 3, g_, .5)
    if o.get("gaunt"):                                                 # a sleeve under a gauntlet stays inside it and bunches above
        for q, sg in (("l", 1), ("r", -1)):
            b_, e_, wx, tx, L_ = cone(h, q); m = far & (np.sign(v[:, 0]) == sg) & (al > -.15 * s); d = new - b_; u = d @ e_ / L_; oo = d - (u * L_)[:, None] * e_; r = np.linalg.norm(oo, axis=1); lim = cone_r(np.minimum(u, CU["u1"]), np.arctan2(oo @ tx, oo @ wx), o["gaunt"]) * s - .0100 * s + np.maximum(0, u - CU["u1"] - .015) * L_ * 1.1; k = np.where(m & (u < CU["u1"] + .22) & (r > lim), lim / np.maximum(r, 1e-6), 1.); new = new + oo * (k - 1)[:, None]
    e_ = np.array([(f[i], f[(i + 1) % len(f)]) for f in sw.F for i in range(len(f))]); i_, j_ = np.r_[e_[:, 0], e_[:, 1]], np.r_[e_[:, 1], e_[:, 0]]; nn = len(new); dg = np.maximum(np.bincount(i_, minlength=nn), 1)[:, None]
    for _ in range(6): d = new - np.stack([np.bincount(i_, new[j_, a], nn) for a in range(3)], 1) / dg; r = np.linalg.norm(d, axis=1); new = new - (d * np.clip(1 - .0011 * s / np.maximum(r, 1e-9), 0, 1)[:, None] * .7) * (~sw.rim)[:, None]
    if o.get("bunch"):                                                 # the sleeve is too long: it stands in broken rings between cuff and elbow
        rb_ = np.random.default_rng(o.get("seed", 1) + 321); NN = H.normals(new, sw.F)
        for q, sg in (("l", 1), ("r", -1)):
            b_, e_, wx, tx, L_ = cone(h, q); m = far & (np.sign(v[:, 0]) == sg); d = new - b_; u = d @ e_ / L_; oo = d - (u * L_)[:, None] * e_; a_ = np.arctan2(oo @ tx, oo @ wx); u0 = (CU["u1"] + .02) if o.get("gaunt") else (BD[1] + .03) if o.get("band") else 1 - (roll or .5) + .12; z = np.clip((u - u0) / .06, 0, 1) * np.clip((1.12 - u) / .30, 0, 1); p = rb_.uniform(0, 6.28, 8); wl_ = rb_.uniform(.019, .024) * s; H_ = 0
            for i_n, (k1, am) in enumerate(((1., 1.), (.62, .75))): ph_ = 2 * np.pi * u * L_ / wl_ * k1 + 1.5 * np.sin(a_ + p[i_n]) + .8 * np.sin(2 * a_ + p[2 + i_n]) + 2.3 * np.sin(u * 11 + p[4 + i_n] + .9 * np.sin(a_ + p[6])) + (1.1 if i_n else -.8) * np.cos(a_ - p[7]); H_ = H_ + am * ((.5 + .5 * np.cos(ph_)) ** 1.7 - .38) * (.06 + .94 * (.5 + .5 * np.sin(a_ * (1 + i_n) + 9 * u + p[6 + i_n])) ** 1.4)
            new = new + NN * (o["bunch"] * .0080 * s * H_ * z * m * (1 - pin))[:, None]
    q4 = np.array([f for f in sw.F if len(f) == 4]); ek = np.sort(np.concatenate([q4[:, [a, (a + 1) % 4]] for a in range(4)]), 1); fk = np.tile(np.arange(len(q4)), 4); od = np.lexsort((ek[:, 1], ek[:, 0])); ek, fk = ek[od], fk[od]; tw = np.flatnonzero((ek[1:] == ek[:-1]).all(1))
    for _ in range(3):                                                 # pinches on the trunk (cloth folded over itself within a stitch) are ironed out; sleeves keep their sharp folds
        fn = unit(np.cross(new[q4[:, 2]] - new[q4[:, 0]], new[q4[:, 3]] - new[q4[:, 1]])); bad = tw[(fn[fk[tw]] * fn[fk[tw + 1]]).sum(1) < .05]; mk = np.zeros(nn); mk[ek[bad].ravel()] = 1; mk *= (arm(v) < .3) & (~sw.rim)
        for _ in range(4): mk = np.maximum(mk, .8 * np.maximum(mk, np.bincount(i_, mk[j_] , nn) > .5))
        mk *= (~sw.rim) & (pin < .5); new = laplace(new, sw.F, 8, mk, .5); print("PINCH", tag, len(bad), int((mk > 0).sum()), flush=True)
    new0 = new; pt = r0[0]
    if fo: pt = pt + FW.creases(pa.v, pa.F, pa.W, pt, h, "legs", o.get("seed", 1), 1.7) * (1 - p2)[:, None]
    h.sewn, h.sewn_t, h.shirt, h.trousers = sw, pa, (new0, sw.F), (pt, pa.F); h.wz_ = wz; h.tight = h.skin(sw.v, sw.W) + slide; return [(new0, sw.F), (pt, pa.F)]


PK = dict(w=.099, hh=.138, x=.078, top=-.027, flap=.056)


def pocket_mask(h, v):
    s = h.k / .1; zt = h.J[h.I["upperarm_l"]][2] + PK["top"] * s; g = lambda d: np.clip(1 - d / (.018 * s), 0, 1); a = np.maximum(np.abs(np.abs(v[:, 0]) - PK["x"] * s) - PK["w"] / 2 * s, 0); b = np.maximum(np.maximum(v[:, 2] - zt, zt - PK["hh"] * s - v[:, 2]), 0); c = v[:, 1] < h.J[h.I["spine_02"]][1]; m = g(np.hypot(a, b)) * c; pl = g(np.maximum(np.abs(v[:, 0]) - .016 * s, 0)) * c * (v[:, 2] > zt - .20 * s) * (v[:, 2] < h.J[h.I["neck_01"]][2]); return np.maximum(m, .7 * pl)


CU = dict(u0=-.045, u1=.47)                                             # gauntlet cuff: from the wrist (0) towards the elbow (1), shares of the forearm


def cone(h, q):
    """axis of the cuff: wrist, direction to the elbow, wide axis (across the palm), thin axis, length of the forearm"""
    P, I = h.P, h.I; b = P[I["hand_" + q]]; e = P[I["lowerarm_" + q]] - b; L = np.linalg.norm(e); e = e / L; w = P[I["index_01_" + q]] - P[I["pinky_01_" + q]]; w = unit(w - e * (w @ e)); return b, e, w, np.cross(e, w), L


def cone_r(u, th, big=1.):
    """radius (metres, man of size 1) of the stiff leather cone at share u of the forearm, in direction th from the wide axis: a flattened cone, straight sides"""
    t = np.clip((u + .01) / (CU["u1"] + .01), 0, 1); r = .0335 + (.0300 * big) * t ** 1.08; a, b = r * (1.02 + .13 * t), r * (.98 - .13 * t); return 1 / np.sqrt((np.cos(th) / a) ** 2 + (np.sin(th) / b) ** 2)


def cuff(h, q, body, around, seed=1, big=1.):
    """stiff open cone of leather over the sleeve; body = (v, F) of the bare man, around = [(v, F)] of what it may not go through -> v, F"""
    from folk_tack import tree, cast
    s = h.k / .1; b, e, wx, tx, L = cone(h, q); rg = np.random.default_rng(seed + (7 if q == "l" else 19)); k = 56; th = np.arange(k) * 2 * np.pi / k; D = np.cos(th)[:, None] * wx + np.sin(th)[:, None] * tx; t = np.r_[np.linspace(0, .90, 16), .915, .925, .95, .98, 1.]; rim = np.r_[np.zeros(17), .0014, .0019, .0017, .0004] * s; p0, p1, p2 = rg.uniform(0, 6.28, 3); u1 = CU["u1"] + .022 * np.cos(th - p0); u = CU["u0"] + (u1 - CU["u0"]) * t[:, None]; C = b + e * (u * L)[..., None]; n = len(t); Tb = tree(*body); rb = np.zeros((n, k))
    for i in range(n):
        for j in range(k): c, m = cast(Tb, C[i, j], D[j], .11); rb[i, j] = .045 * s if c is None else np.linalg.norm(c - C[i, j])
    rb = np.minimum(rb, np.median(rb, 1, keepdims=True) * 1.35)
    for _ in range(5): rb = rb * .4 + (np.roll(rb, 1, 1) + np.roll(rb, -1, 1)) * .3; rb[1:-1] = rb[1:-1] * .5 + (rb[:-2] + rb[2:]) * .25
    w = np.clip(t[:, None] / .30, 0, 1); w = w * w * (3 - 2 * w); lo = rb + .0040 * s; con = cone_r(u, th, big) * s; R = lo * (1 - w) + np.maximum(con, lo) * w; R += (.0016 * np.sin(2 * th + p1) + .0010 * np.sin(3 * th + p2)) * s * t[:, None] + .0011 * s * np.sin(u * L / (.0042 * s) + 1.3 * np.cos(th - p1)) * np.exp(-((t[:, None] - .16) / .13) ** 2); R0 = R.copy()
    for v_, F_ in around:                                              # pressed flat where it lies against shirt, breeches or horse
        T_ = tree(v_, F_)
        for i in range(n):
            for j in range(k):
                c, m = cast(T_, C[i, j], D[j], R[i, j] + .006 * s)
                if c is not None: R[i, j] = min(R[i, j], max(np.linalg.norm(c - C[i, j]) - .0055 * s, rb[i, j] + .001 * s))
    cut_ = R0 - R
    for _ in range(4): cut_ = np.maximum(cut_, (np.roll(cut_, 1, 1) + np.roll(cut_, -1, 1) + cut_) / 3); cut_[1:-1] = np.maximum(cut_[1:-1], (cut_[:-2] + cut_[2:] + cut_[1:-1]) / 3)
    R = R0 - cut_ + rim[:, None]; X = C + D[None] * R[..., None]; V, F = DR.sleeve_mesh(X, .0030 * s); return V, F


BD = (-.050, .175)                                                     # wristband of a long sleeve, shares of the forearm


def wristband(h, q, seed=1):
    """double cloth round the wrist, over the hem of the glove, one end buttoned over the other -> (v, F, seam, (place, normal, along) of the button), radius(angle) at its upper edge"""
    from folk_tack import tree, cast
    s = h.k / .1; b, e, wx, tx, L = cone(h, q); rg = np.random.default_rng(seed + (31 if q == "l" else 43)); k = 60; th = np.arange(k) * 2 * np.pi / k; D = np.cos(th)[:, None] * wx + np.sin(th)[:, None] * tx; T = tree(h.body()[:13380], [h.b["F"][i] for i in h.b["body"]]); t = np.array([.22, .05, 0, .012, .04, .10, .13, .16, .30, .45, .60, .75, .85, .88, .91, .965, .99, 1.]); of = np.array([-.0042, -.0040, -.0024, -.0004, .0002, 0, -.0005, 0, .0004, .0006, .0006, .0004, 0, -.0005, 0, .0002, -.0006, -.0034]) * s; u = BD[0] + (BD[1] - BD[0]) * t; n = len(t); rb = np.zeros((n, k))
    for i in range(n):
        for j in range(k): c, m = cast(T, b + e * u[i] * L, D[j], .11); rb[i, j] = .032 * s if c is None else np.linalg.norm(c - b - e * u[i] * L)
    rb = np.minimum(rb, np.median(rb, 1, keepdims=True) * 1.25); o_ = np.argsort(u); lin = np.stack([np.polyval(np.polyfit(u[o_], rb[o_, j], 1), u) for j in range(k)], 1); rb = np.maximum(lin, rb) * .5 + lin * .5
    for _ in range(10): rb = rb * .4 + (np.roll(rb, 1, 1) + np.roll(rb, -1, 1)) * .3
    a0 = (.6 if q == "l" else np.pi - .6) + rg.uniform(-.3, .3); dl = (th - a0 + np.pi) % (2 * np.pi) - np.pi; lap = .0024 * s * np.clip(dl / .10, 0, 1) * np.clip((2.2 - dl) / 2.2, 0, 1); R = rb + .0085 * s + .0012 * s * np.sin(2 * th + rg.uniform(0, 6)) + of[:, None] + lap; X = b + e * (u * L)[:, None, None] + D[None] * R[..., None]; F = [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(n - 1) for j in range(k)]; V = X.reshape(-1, 3); f = F[8 * k]; F = F if np.cross(V[f[1]] - V[f[0]], V[f[3]] - V[f[0]]) @ D[0] > 0 else [g[::-1] for g in F]
    se = np.zeros((n, k)); se[[6, 13]] = .7; se[[2, 3, 15, 16]] = -.45; j = int(np.argmin(np.abs(dl - .30))); top = rb[-4] + .0085 * s; return (V, F, se.ravel(), (X[9, j] + D[j] * .0017 * s, D[j], X[9, (j + 1) % k] - X[9, j - 1])), lambda a: np.interp(a % (2 * np.pi), np.r_[th, 2 * np.pi], np.r_[top, top[0]])


def over_belt(v, c, G, R, half=.022, th=.0045):
    """v (changed in place): points of the shirt at the height of the belt come to lie clearly outside or clearly inside it. c middle, G axes of the pelvis, R radius of the belt's inside at 72 angles"""
    q = (v - c) @ G; r = np.hypot(q[:, 0], q[:, 1]); a = np.arctan2(q[:, 0], -q[:, 1]) % (2 * np.pi); Rb = np.interp(a, np.arange(73) * 2 * np.pi / 72, np.r_[R, R[0]]); m = np.clip((half + .012 - np.abs(q[:, 2])) / .008, 0, 1) * (np.abs(r - Rb) < .05); out = r > Rb + .4 * th; w = np.where(out, np.maximum(r, Rb + th + .0035), np.minimum(r, Rb - .0035)); k = 1 + (w / np.maximum(r, 1e-6) - 1) * m; q[:, :2] *= k[:, None]; v[:] = q @ G.T + c


def grid(xs, zs, f): return np.array([[f(x, z) for x in xs] for z in zs])


def slab(G, N, lift, thick, sink=None):
    """a flat piece: G (nz, nx, 3) points on the cloth, N normals, lift (nz, nx) height of its underside, thick. Closed box with crisp edges -> v, F, which = 0 top 1 rim 2 under"""
    nz, nx = G.shape[:2]; top = G + N * (lift + thick)[..., None]; bot = G + N * lift[..., None]; V = np.concatenate([top.reshape(-1, 3), bot.reshape(-1, 3)]); n = nz * nx; F = []; fl = np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0]) @ N[0, 0] < 0
    for i in range(nz - 1):
        for j in range(nx - 1): f = [i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j]; f = f[::-1] if fl else f; F += [f, [x + n for x in f[::-1]]]
    R_ = [(0, j) for j in range(nx)] + [(i, nx - 1) for i in range(1, nz)] + [(nz - 1, j) for j in range(nx - 2, -1, -1)] + [(i, 0) for i in range(nz - 2, 0, -1)]; R_ = [i * nx + j for i, j in R_]
    for a, b in zip(R_, R_[1:] + R_[:1]): f = [a, b, b + n, a + n]; F.append(f if fl else f[::-1])
    return V, F


def sew(h, shirt, seed=1, puff=1.):
    """pockets, flaps, buttons, strip and shoulder seams on the finished (hanging) shirt -> (v, F); h.seam: > 0 dark stitching, < 0 worn light edge; h.buttons"""
    from folk_tack import tree, cast
    sw = h.sewn; v0, F0 = sw.v, sw.F; new = shirt[0]; s = h.k / .1; rg = np.random.default_rng(seed + 77); U = rg.uniform; J, I = h.J, h.I; T = tree(v0, np.array([[f[0], f[i], f[i + 1]] for f in F0 for i in range(1, len(f) - 1)])); zt = J[I["upperarm_l"]][2] + PK["top"] * s; V, F, SE = [new], [list(f) for f in F0], [np.zeros(len(new))]; BV, BF = [], []
    def on(xz):
        """points of a grid (x, z) at rest -> posed points and normals of the piece, smoothed as a stiff double layer, never under the cloth"""
        sh_ = xz.shape[:2]; P = np.zeros((*sh_, 3)); last = None
        for i in range(sh_[0]):
            for j in range(sh_[1]): p, n = cast(T, (xz[i, j, 0], -.7, xz[i, j, 1]), (0, 1, 0)); last = p if p is not None else last; P[i, j] = last
        q = DR.ride_along(v0, F0, new, P.reshape(-1, 3)).reshape(P.shape); return q
    def normal(G): a = np.gradient(G, axis=1); b = np.gradient(G, axis=0); n = unit(np.cross(a, b)); c = h.P[I["spine_02"]]; return n if (n.mean((0, 1)) @ (G.mean((0, 1)) - c)) > 0 else -n
    Tn = tree(new, np.array([[f[0], f[i], f[i + 1]] for f in F0 for i in range(1, len(f) - 1)]))
    def clear(G, N, lift, gap):
        """lifts the piece where the cloth below comes through"""
        L_ = lift.copy()
        for i in range(G.shape[0]):
            for j in range(G.shape[1]):
                p, n = cast(Tn, G[i, j] + N[i, j] * .03, -N[i, j], .05)
                if p is not None: L_[i, j] = max(L_[i, j], (p - G[i, j]) @ N[i, j] + gap)
        return L_
    def add(v, f, se): o = sum(len(x) for x in V); V.append(v); F.extend([[x + o for x in g] for g in f]); SE.append(se)
    def button(c, N, X, R, hi=.0032):
        X = unit(X - N * (X @ N)); Z = np.cross(N, X); th = np.arange(16) * np.pi / 8; ring = lambda r, z: c + (X * np.cos(th)[:, None] + Z * np.sin(th)[:, None]) * r + N * z; o = sum(len(x) for x in BV); BV.append(np.concatenate([ring(R, 0), ring(R, hi * .75), ring(R * .86, hi), ring(R * .62, hi * .72), [c + N * hi * .66]])); [BF.append([o + k * 16 + a, o + k * 16 + (a + 1) % 16, o + (k + 1) * 16 + (a + 1) % 16, o + (k + 1) * 16 + a]) for k in range(3) for a in range(16)]; [BF.append([o + 48 + a, o + 48 + (a + 1) % 16, o + 64]) for a in range(16)]
    ed = np.array([0, .0022, .0065, .0085, .0105]); w, hh = PK["w"] * s, PK["hh"] * s; ins = lambda L_, k: np.r_[ed * s, np.linspace(.0105 * s, L_ - .0105 * s, k)[1:-1], L_ - ed[::-1] * s]
    for sg in (1, -1):
        rot = np.radians(U(-2.5, 2.5)); cx, cz = sg * PK["x"] * s, zt + U(-.004, .004) * s; tilt = lambda x, z: (cx + x * np.cos(rot) - z * np.sin(rot), cz + x * np.sin(rot) + z * np.cos(rot))
        # bag
        xs, zs = ins(w, 9) - w / 2, -(.012 * s + ins(hh - .012 * s, 11)); a = np.abs(xs / (w / 2)); G = on(np.array([[tilt(x, z + .010 * s * max(0, (abs(x) / (w / 2) - .72) / .28) * (z < -hh * .9)) for x in xs] for z in zs])); N = normal(G); X_, Z_ = np.meshgrid(xs, zs); e = np.minimum(w / 2 - np.abs(X_), np.minimum(Z_ + hh, 1.)); b = -Z_ / hh; bulge = (.0060 * puff * U(.6, 1.3) * np.sin(np.pi * np.clip(b, 0, 1) ** 1.3) + .0045 * puff * U(.4, 1.4) * np.exp(-((b - .42) / .16) ** 2)) * np.clip(e / (.03 * s), 0, 1) * s; lift = clear(G, N, bulge + .0002, .0003); vv, ff = slab(G, N, lift, .0024 * s); se = np.where(np.abs(e - .0075 * s) < .0016 * s, .75, np.where(e < .004 * s, -.55, 0)).ravel(); add(vv, ff, np.r_[se, np.full(len(se), .9)])
        # flap: hangs over the mouth of the pocket, free at its lower edge
        fh = PK["flap"] * s * U(.95, 1.08); wf = w + .008 * s; xs, us = ins(wf, 11) - wf / 2, np.r_[0, .06, .2, .36, .52, .66, .78]; c1, c2 = U(.4, 1.5, 2); rows = []
        def low(x): q = abs(x) / (wf / 2); return fh * (1.0 - .24 * q ** 1.25)
        drop = lambda x: np.r_[us * (low(x) - .0105 * s) / .86 * .98, low(x) - ed[::-1] * s]; Z_ = np.array([drop(x) for x in xs]).T; Z_ = np.sort(Z_, 0); X_ = np.repeat(xs[None], len(Z_), 0); G = on(np.stack(np.vectorize(tilt)(X_, -Z_), -1)); N = normal(G); t = np.clip(Z_ / fh, 0, 1); q = X_ / (wf / 2); hold = np.exp(-(q / .22) ** 2); free = t ** 1.6 * (.0075 + .0065 * (c1 * np.clip(q, 0, 1) ** 2 + c2 * np.clip(-q, 0, 1) ** 2) * (1 - hold)) * s; lift = clear(G, N, .0032 * s + free + .0055 * s * np.clip(t * 4, 0, 1), .0034 * s); vv, ff = slab(G, N, lift, .0026 * s); eb = np.minimum(np.array([[low(x) for x in xs]]) - Z_, wf / 2 - np.abs(X_)); se = np.where(np.abs(eb - .0075 * s) < .0016 * s, .75, np.where(eb < .004 * s, -.75, 0)); se[0] = .7; add(vv, ff, np.r_[se.ravel(), np.full(se.size, .95)])
        i = int(np.argmin(np.abs(Z_[:, len(xs) // 2] - fh * .70))); j = len(xs) // 2; button(G[i, j] + N[i, j] * (lift[i, j] + .0026 * s), N[i, j], G[i, j + 1] - G[i, j - 1], .0088 * s)
    # strip with buttons
    top, bw = J[I["neck_01"]][2] - .044 * s, .037 * s; bot = h.wz_ + .01 * s; ex = np.array([0, .002, .006, .008]) * s; xs = np.r_[ex, bw / 2, bw - ex[::-1]] - bw / 2; zs = np.linspace(top, bot, 46); G = on(np.array([[(x, z) for x in xs] for z in zs])); N = normal(G); e = bw / 2 - np.abs(xs); lift = clear(G, N, np.full(G.shape[:2], .0002), .0003); vv, ff = slab(G, N, lift, .0030 * s); se = np.tile(np.where(np.abs(e - .007 * s) < .002 * s, .7, np.where(e < .003 * s, -.45, 0)), (len(zs), 1)).ravel(); add(vv, ff, np.r_[se, np.full(len(se), .9)])
    for i in range(3, 44, 8): button(G[i, 4] + N[i, 4] * (lift[i, 4] + .003 * s), N[i, 4], G[i, 5] - G[i, 3], .0068 * s)
    cv, cf, cs_ = collar(h, new, F0, rg); add(cv, cf, cs_); button(*h.neckbutton, .0066 * s)
    for q in getattr(h, "wrist", {}): bv, bf_, bs, bb = h.wrist[q][0]; add(bv, bf_, bs); button(*bb, .0058 * s)
    # shoulder seam: a lapped seam round the armhole, two centimetres down the arm
    for q, sg in (("l", 1), ("r", -1)):
        a, b_ = J[I["upperarm_" + q]], J[I["lowerarm_" + q]]; ax = unit(b_ - a); nn = unit(ax * [1, .0, .55] if 0 else ax + np.array([sg * .55, 0, .10])); c0 = a + ax * .030 * s; ph = np.arange(64) * 2 * np.pi / 64; e1 = unit(np.cross(nn, [0, 1., 0])); e2 = np.cross(nn, e1); R_ = []
        for d_ in np.array([-.0055, -.0045, -.001, .0012, .0040]) * s:
            row = []
            for p_ in ph: d = e1 * np.cos(p_) + e2 * np.sin(p_); p, n = cast(T, c0 + nn * d_, d, .3); row.append(p if p is not None else c0 + d * .06 * s)
            R_.append(row)
        P = np.array(R_); Q = DR.ride_along(v0, F0, new, P.reshape(-1, 3)).reshape(P.shape); nr = np.cross(np.roll(Q, -1, 1) - np.roll(Q, 1, 1), np.gradient(Q, axis=0)); nr = unit(nr); cc = Q.mean((0, 1)); nr *= np.sign((nr * (Q - cc)).sum(-1).mean()); hgt = np.array([.0003, .0017, .0016, .0008, .0002]) * s; X = Q + nr * hgt[:, None, None]; n_ = 64; ff = [[i * n_ + j, i * n_ + (j + 1) % n_, (i + 1) * n_ + (j + 1) % n_, (i + 1) * n_ + j] for i in range(4) for j in range(n_)]; f0 = ff[0]; X1 = X.reshape(-1, 3); ff = ff if np.cross(X1[f0[1]] - X1[f0[0]], X1[f0[3]] - X1[f0[0]]) @ nr[0, 0] > 0 else [f[::-1] for f in ff]; add(X1, ff, np.repeat([0, -.25, 0, .8, .2], n_))
    h.seam = np.concatenate(SE); h.buttons = (np.concatenate(BV), BF); return np.concatenate(V), F


def collar(h, new, F0, rg):
    """turned-down collar of its own: inner band, fold and two flat points; hangs on the bones of the neck and lies on the finished shirt -> v, F, seam"""
    from folk_tack import tree, cast
    s = h.k / .1; nk = h.J[h.I["neck_01"]]; Bv = h.v0[:13380]; bf = [h.b["F"][i] for i in h.b["body"]]; T = tree(Bv, bf); m = 91; u = np.linspace(-1, 1, m); a = np.abs(u); K = [0, 30, 60, 90, 120, 150, 176]; ph = a * 176.; zf = np.interp(ph, K, [44, 45, 47, 44, 30, 6, -14]) * .001 * s; k_ = np.exp(-((np.arange(-6, 7)) / 3.) ** 2); k_ /= k_.sum(); sm = lambda q: np.convolve(np.pad(q, 6, mode="edge"), k_, "valid"); zf = sm(zf); sg = np.sign(u); long_ = {1: rg.uniform(.95, 1.06), -1: rg.uniform(.95, 1.06)}
    def skin_r(phi, z):
        d = np.array([np.sin(phi), np.cos(phi), 0]); p, n = cast(T, nk + [0, 0, z], d, .3); return .06 * s if p is None else np.linalg.norm((p - nk)[:2])
    rf = sm(np.array([skin_r(np.radians(x) * g, z) for x, g, z in zip(ph, sg, zf)])); wL = np.array([0, .10, .24, .4, .55, .70, .82]); G = []; se = []
    for dr, dz in ((.0022, -.030), (.0024, -.014), (.0034, -.002), (.0062, .0015)): r_ = rf + dr * s; an = np.radians(ph) * sg; G.append(np.stack([np.sin(an) * r_, np.cos(an) * r_, zf + dz * s], 1)); se.append(np.zeros(m))
    pt_ = rg.uniform(57, 65); L_ = sm(np.interp(ph, K, [46, 48, 51, 54, 57, pt_ - 2, pt_]) * .001 * s * np.array([long_[1 if g >= 0 else -1] for g in u])); ed = np.array([.0105, .0085, .0065, .0022, 0]) * s; out = sm(np.interp(ph, K, [.30, .36, .55, .75, .60, .40, .32])); back = np.interp(ph, [0, 110, 150, 176], [0, 0, 9, rg.uniform(22, 32)])
    for q in range(len(wL) + 5):
        l = wL[q] * (L_ - ed[0]) / .86 if q < len(wL) else L_ - ed[q - len(wL)]; f = l / L_; an = np.radians(ph - back * f) * sg; r_ = rf + .0085 * s + out * l * .8; G.append(np.stack([np.sin(an) * r_, np.cos(an) * r_, zf - l * (1 - .36 * out ** 2)], 1)); e = L_ - l; e = np.minimum(e, (1 - a) * 176 / 180 * np.pi * r_ + (.0 if q else .02)); se.append(np.where(np.abs(e - .0075 * s) < .0016 * s, .6, np.where(e < .004 * s, -.8, 0)))
    G = np.stack(G) + nk; nz = len(G); W = h.b["W"][:13380]; ids = np.flatnonzero(np.linalg.norm(Bv - nk, axis=1) < .20 * s); w = np.zeros((nz, m, W.shape[1]))
    for i in range(nz):
        for j in range(m): d = ((Bv[ids] - G[i, j]) ** 2).sum(1); q = np.argpartition(d, 40)[:40]; c = 1 / (d[q] + (.02 * s) ** 2); w[i, j] = (W[ids[q]] * c[:, None]).sum(0) / c.sum()
    for _ in range(6): w[1:-1] = w[1:-1] * .5 + (w[:-2] + w[2:]) * .25; w[:, 1:-1] = w[:, 1:-1] * .5 + (w[:, :-2] + w[:, 2:]) * .25
    def calm(w, front): w = w.copy(); I_ = h.I; w[..., I_["neck_01"]] += w[..., I_["head"]]; w[..., I_["head"]] = 0; w *= 1 - front[..., None]; w[..., I_["spine_03"]] += front; return w / w.sum(-1, keepdims=True)
    w = calm(w, np.broadcast_to(.75 * np.clip((ph - 95) / 60, 0, 1), w.shape[:2])); X = h.skin(G.reshape(-1, 3), w.reshape(-1, w.shape[-1])).reshape(G.shape); Tb, Ts = tree(h.body()[:13380], bf), tree(new, np.array([[f[0], f[i], f[i + 1]] for f in F0 for i in range(1, len(f) - 1)]))
    from folk_tack import near
    # the band under it, buttoned at the throat: one end over the other
    mb = 41; pb = np.linspace(-46, 46, mb); zb = np.interp(180 - np.abs(pb), K, [44, 45, 47, 44, 30, 6, -14]) * .001 * s; zb = sm(np.pad(zb, 0)); rfb = sm(np.array([skin_r(np.radians(180 + x), z) for x, z in zip(pb, zb)])); db = np.array([-.0015, -.0040, -.010, -.0165, -.024, -.032, -.038, -.041]) * s; an = np.radians(180 + pb); GB = np.stack([np.stack([np.sin(an) * (rfb + .0032 * s), np.cos(an) * (rfb + .0032 * s), zb + z], 1) for z in db]) + nk; wb = np.zeros((len(db), mb, W.shape[1]))
    for i in range(len(db)):
        for j in range(mb): d = ((Bv[ids] - GB[i, j]) ** 2).sum(1); q = np.argpartition(d, 60)[:60]; c = 1 / (d[q] + (.025 * s) ** 2); wb[i, j] = (W[ids[q]] * c[:, None]).sum(0) / c.sum()
    wb = calm(wb, np.broadcast_to(.75 * np.clip((85 - np.abs(pb)) / 60, 0, 1), wb.shape[:2])); XB = h.skin(GB.reshape(-1, 3), wb.reshape(-1, wb.shape[-1])).reshape(GB.shape); fwd = unit(np.cross(XB[2, 24] - XB[2, 16], XB[5, 20] - XB[1, 20])); fwd = fwd * np.sign(fwd @ (XB[3, 20] - h.P[h.I["neck_01"]]))
    for it in range(4):
        for i in range(len(db)):
            for j in range(mb):
                for T_, gap in ((Tb, .0030 * s), (Ts, .0052 * s * min(1, i / 3))):
                    c, n, d = near(T_, XB[i, j]); g = (XB[i, j] - c) @ n
                    if gap > 0 and d < .03 * s and g < gap: XB[i, j] += n * (gap - g)
                    elif T_ is Ts and i > 3 and it < 3 and gap + .0006 * s < g < .03 * s: XB[i, j] -= n * (g - gap - .0006 * s) * min(1, (i - 3) / 3) * .8
        if it < 3: Y = XB.copy(); Y[1:-1, 1:-1] = XB[1:-1, 1:-1] * .3 + (XB[:-2, 1:-1] + XB[2:, 1:-1] + XB[1:-1, :-2] + XB[1:-1, 2:]) * .175; Y[-1, 1:-1] = XB[-1, 1:-1] * .4 + (XB[-1, :-2] + XB[-1, 2:]) * .3; Y[0, 1:-1] = XB[0, 1:-1] * .4 + (XB[0, :-2] + XB[0, 2:]) * .3; XB = Y
    nb_ = np.cross(np.gradient(XB, axis=1), np.gradient(XB, axis=0)); nb_ = unit(nb_); nb_ *= np.sign((nb_ @ fwd).mean()); lap = np.where(pb > -7.5, .0022, 0.) * s; XB = XB + nb_ * lap[None, :, None]; FB = [[i * mb + j, i * mb + j + 1, (i + 1) * mb + j + 1, (i + 1) * mb + j] for i in range(len(db) - 1) for j in range(mb - 1)]; g0 = np.cross(XB[2, 21] - XB[2, 20], XB[3, 20] - XB[2, 20]) @ fwd; FB = FB if g0 > 0 else [f[::-1] for f in FB]; sb = np.where((np.arange(len(db)) == 0) | (np.arange(len(db)) == len(db) - 1), -.6, 0)[:, None] + np.where(np.abs(pb + 6.5) < 1.2, -.5, 0)[None]; h.neckbutton = (XB[3, 21] + nb_[3, 21] * .0019 * s, nb_[3, 21], XB[3, 23] - XB[3, 19]); TB = tree(XB.reshape(-1, 3), FB)
    for it in range(4):
        for i in range(4, nz):
            t = (i - 4) / (nz - 5)
            for j in range(m):
                for T_, gap in ((Tb, .006 * s), (Ts, (.0030 + .0015 * t) * s), (TB, .0032 * s)):
                    c, n, d = near(T_, X[i, j]); g = (X[i, j] - c) @ n
                    if d < (.04 if T_ is not TB else .008) * s and g < gap: X[i, j] += n * (gap - g)
                    elif T_ is Ts and t > .3 and it < 3 and gap + .002 * s < g < .035 * s: X[i, j] -= n * (g - gap - .002 * s) * .45 * min(1, (t - .3) / .3)          # the points lie down on the cloth
        if it < 3: Y = X.copy(); Y[4:-1, 1:-1] = X[4:-1, 1:-1] * .4 + (X[4:-1, :-2] + X[4:-1, 2:]) * .3; Y[-1, 1:-1] = X[-1, 1:-1] * .4 + (X[-1, :-2] + X[-1, 2:]) * .3; X = Y
    F = [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(nz - 1) for j in range(m - 1)]; n = np.cross(X[8, 46] - X[8, 45], X[9, 45] - X[8, 45]); n = 1 if n @ (X[8, 45] - h.P[h.I["neck_01"]]) > 0 else -1; F = F if n > 0 else [f[::-1] for f in F]; F = [f for f in F if f[0] // m >= 3 or max(abs(u[f[0] % m]), abs(u[f[1] % m])) < .80]; XY, FY = yoke(h, new, F0, rf, zf, ph * sg, Tb, calm, w[2]); o1 = nz * m; o2 = o1 + len(db) * mb
    return np.concatenate([X.reshape(-1, 3), XB.reshape(-1, 3), XY]), F + [[x + o1 for x in f] for f in FB] + [[x + o2 for x in f] for f in FY], np.r_[np.concatenate(se), np.clip(sb, -.7, 0).ravel(), np.full(len(XY), .5)]


def yoke(h, new, F0, rf, zf, phi, Tb, calm, w):
    """cloth under the collar, from the neck to a little way under the shirt: no look at the skin through the neck hole -> v, F"""
    from folk_tack import tree, cast, near
    s = h.k / .1; nk = h.J[h.I["neck_01"]]; v0 = h.sewn.v; tri = np.array([[f[0], f[i], f[i + 1]] for f in F0 for i in range(1, len(f) - 1)]); T0 = tree(v0, tri); m = len(phi); an = np.radians(phi); B = np.zeros((m, 3)); ok = np.zeros(m, bool)
    for j in range(m):
        d = np.array([np.sin(an[j]), np.cos(an[j]), 0])
        for r in (.092, .098, .104, .110):
            p, n = cast(T0, nk + d * r * s + [0, 0, .20 * s], (0, 0, -1), .4)
            if p is not None and p[2] - nk[2] > -.075 * s: B[j] = p; ok[j] = True; break
    ok &= np.abs(phi) < 166; j_ = np.flatnonzero(ok); Q = DR.ride_along(v0, F0, new, B[j_]); A = h.skin(nk + np.stack([np.sin(an) * (rf + .0025 * s), np.cos(an) * (rf + .0025 * s), zf - .022 * s], 1), w)[j_]; Tn = tree(new, tri); X = []
    for t in np.linspace(0, 1, 7): X.append(A + (Q - A) * t)
    X = np.stack(X); k = len(j_)
    for i in range(7):
        for j in range(k):
            c, n, d = near(Tn, X[i, j]); g = (X[i, j] - c) @ n
            if d < .02 * s and g > -.0025 * s: X[i, j] -= n * (g + .0025 * s)
            c, n, d = near(Tb, X[i, j]); g = (X[i, j] - c) @ n
            if d < .03 * s and g < .0015 * s: X[i, j] += n * (.0015 * s - g)
    F = [[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(6) for j in range(k - 1) if j_[j + 1] == j_[j] + 1]; c = h.P[h.I["neck_01"]] - unit(h.P[h.I["head"]] - h.P[h.I["neck_01"]]) * .15 * s; up = sum(np.cross(X.reshape(-1, 3)[f[1]] - X.reshape(-1, 3)[f[0]], X.reshape(-1, 3)[f[3]] - X.reshape(-1, 3)[f[0]]) @ (X.reshape(-1, 3)[f[0]] - c) for f in F); return X.reshape(-1, 3), F if up > 0 else [f[::-1] for f in F]


def cut(spec):
    """options of the cloth for one man; every man's shirt is a little different"""
    r = np.random.default_rng(spec.get("seed", 1) + 500); U = r.uniform; return {**dict(loose=float(U(.020, .030)), grow=float(U(.13, .18)), bend=float(U(.005, .009)), folds=0., cuffslide=float(U(.045, .065)), waistslide=float(U(.028, .042)), gaunt=float(U(.94, 1.10)) if spec.get("gloves", 1) > 1 else 0, band=not spec.get("rolled") and spec.get("gloves", 1) == 1, deep=float(U(1.10, 1.45)), bunch=float(U(.85, 1.2)) * (.6 if spec.get("rolled") else 1)), **spec.get("shirtcut", {}), **json.loads(os.environ.get("FOLK_CUT", "{}"))}
