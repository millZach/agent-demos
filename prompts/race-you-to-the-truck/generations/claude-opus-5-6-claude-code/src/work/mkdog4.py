"""the friend's border collie as a furry 3D body on the recorded skeleton.   PYTHONPATH=../dl/py python mkdog4.py -> dog4.npz (skin, fur, bandana, weights, colours, bone movement of the leap and of the gallop)
modelled in the standing pose D1_001_KAN01_001 picture 915; x right, y forward, z up, metres"""
import numpy as np, torch, bvh, sys
from skimage.measure import marching_cubes
torch.set_num_threads(24); rng = np.random.default_rng(4)
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
J, par, P, R, dt = bvh.fk("D1_001_KAN01_001.bvh"); k0 = 915; j = {n: i for i, n in enumerate(J)}; p = P[k0]; g = np.percentile(P[k0 - 60:k0 + 60, :, 1].min(1), 10); d = p[j["Spine1"]] - p[0]; d[1] = 0; d /= np.linalg.norm(d); r = np.array([-d[2], 0, d[0]]); B0 = np.stack([r, d, [0, 1, 0]]); o0 = np.array([p[0] @ r, p[0] @ d, g])
Q = p @ B0.T - o0; R0 = np.einsum("ab,jbc->jac", B0, R[k0]); V = lambda n: Q[j[n]].copy(); A = lambda *x: np.array(x, float)
# ---------------------------------------------------------------- the body as overlapping shapes, each tied to a bone
E = []                                                      # (kind, a, b, ra, rb or radii, bone, axes)
def cap(a, b, ra, rb, bone): E.append(("c", A(*a), A(*b), ra, rb, bone, None))
def ell(c, rad, bone, ax=None): E.append(("e", A(*c), None, A(*rad), None, bone, np.eye(3) if ax is None else ax))
H, HE = V("Head"), V("Head_end"); f = (HE - H) / np.linalg.norm(HE - H); f = A(0, f[1], f[2]); f /= np.linalg.norm(f); f = A(0, np.cos(-.10), np.sin(-.10)) if False else f; s = A(1, 0, 0); u = np.cross(s, f); HX = np.stack([s, f, u], 1); hh = lambda a, b, c: H + HX @ A(a, b, c)
ell((0, .325, .372), (.086, .140, .122), "Spine1"); ell((0, .210, .388), (.084, .150, .108), "Spine1"); ell((0, .095, .408), (.076, .150, .088), "Spine"); ell((0, -.020, .420), (.078, .110, .086), "Hips"); ell((0, .385, .452), (.054, .100, .056), "Spine1"); ell((0, .450, .352), (.060, .056, .082), "Spine1")
cap((0, .395, .425), H + u * -.002, .072, .057, "Neck"); ell((0, .468, .408), (.064, .066, .078), "Neck")
for sd, x in (("Left", -1), ("Right", 1)):
    a, e, w, t = V(sd + "Arm"), V(sd + "ForeArm"), V(sd + "Hand"), V(sd + "Hand_end"); ell((x * .064, .400, .385), (.034, .062, .084), sd + "Shoulder"); cap(a - A(x * .012, 0, 0), e, .043, .033, sd + "Arm"); cap(e, w, .0275, .0165, sd + "ForeArm"); cap(w, t + A(0, -.012, .022), .0165, .0170, sd + "Hand"); ell(t + A(0, .008, .0155), (.0212, .030, .0150), sd + "Hand")
    for q in (-.0178, -.0062, .0062, .0178): ell(t + A(q, .031 - abs(q) * .45, .0115), (.0068, .0125, .0098), sd + "Hand")
    h, k, a, t = V(sd + "UpLeg"), V(sd + "Leg"), V(sd + "Foot"), V(sd + "Foot_end"); cap(h + A(x * .010, .0, .0), k, .070, .044, sd + "UpLeg"); ell(h * .55 + k * .45 + A(x * .006, -.022, 0), (.044, .070, .085), sd + "UpLeg"); cap(k, a, .036, .0165, sd + "Leg"); cap(a, t + A(0, 0, .02), .0165, .0160, sd + "Foot"); ell(t + A(0, .018, .0145), (.0185, .030, .0140), sd + "Foot")
    for q in (-.0155, -.0055, .0055, .0155): ell(t + A(q, .042 - abs(q) * .45, .0105), (.0062, .0120, .0090), sd + "Foot")
T, T1, T2 = V("Tail"), V("Tail1"), V("Tail1_end"); td = (T2 - T1) / np.linalg.norm(T2 - T1); T3 = T2 + td * .13; cap(T + A(0, .03, 0), T1, .030, .030, "Tail"); cap(T1, T3, .030, .016, "Tail1")
# head: narrow skull, clear stop, slim muzzle, lower jaw a little open (he pants)
ell(hh(0, .050, .010), (.050, .062, .047), "Head", HX); ell(hh(0, .046, -.018), (.047, .052, .038), "Head", HX); cap(hh(0, .092, .002), hh(0, .165, -.008), .0275, .0200, "Head"); cap(hh(0, .110, -.014), hh(0, .166, -.017), .0235, .0170, "Head"); cap(hh(0, .070, -.036), hh(0, .146, -.050), .0190, .0115, "Head")
for x in (-1, 1): ell(hh(x * .0245, .083, .022), (.0125, .014, .0100), "Head", HX)                       # brows
EL = E
def field(X, E, k=.0075):
    """smooth union and the share of each bone (torch)"""
    X = torch.as_tensor(X, dtype=torch.float32); D = []
    for kd, a, b, ra, rb, bone, ax in E:
        a_ = torch.tensor(a, dtype=torch.float32)
        if kd == "c": b_ = torch.tensor(b, dtype=torch.float32); ab = b_ - a_; h = (((X - a_) @ ab) / (ab @ ab)).clamp(0, 1); D.append((X - a_ - h[..., None] * ab).norm(dim=-1) - (ra + (rb - ra) * h))
        else: y = (X - a_) @ torch.tensor(ax, dtype=torch.float32); rr = torch.tensor(ra, dtype=torch.float32); k0_ = (y / rr).norm(dim=-1); k1 = (y / rr ** 2).norm(dim=-1); D.append(k0_ * (k0_ - 1) / (k1 + 1e-6))
    D = torch.stack(D, -1); return -k * torch.logsumexp(-D / k, -1), D
bones = sorted(set(e[5] for e in E), key=lambda b: j[b]); BI = {b: i for i, b in enumerate(bones)}; col_of = np.array([BI[e[5]] for e in E])
def weights(X):
    out = []
    for q in np.array_split(X, max(1, len(X) // 60000)):
        D = field(q, E)[1]; w = torch.exp(-(D - D.min(-1, keepdim=True).values) / .014); W = torch.zeros(len(q), len(bones)); W.index_add_(1, torch.as_tensor(col_of), w); out.append((W / W.sum(1, keepdim=True)).numpy())
    return np.concatenate(out)
res = .0040; lo, hi = Q.min(0) - A(.13, .25, .04), Q.max(0) + A(.13, .12, .12); G = [np.arange(lo[i], hi[i], res, dtype=np.float32) for i in range(3)]; S = np.empty([len(x) for x in G], np.float32)
for i in range(0, len(G[0]), 8): S[i:i + 8] = field(np.stack(np.meshgrid(G[0][i:i + 8], G[1], G[2], indexing="ij"), -1), E)[0].numpy()
v, F, n, _ = marching_cubes(S, 0.0, spacing=(res,) * 3); v = v + lo; F = F[:, ::-1].copy(); print("skin", v.shape, F.shape, flush=True)
def normal(X, e=.002): X = np.asarray(X, np.float32); g_ = np.stack([(field(X + e * np.eye(3, dtype=np.float32)[i], E)[0] - field(X - e * np.eye(3, dtype=np.float32)[i], E)[0]).numpy() for i in range(3)], 1); return g_ / (np.linalg.norm(g_, axis=1, keepdims=True) + 1e-9)
def noise(p, k, seed):
    r_ = np.random.default_rng(seed); o = np.zeros(len(p))
    for _ in range(9): w_ = r_.normal(0, 1, 3); w_ *= k * r_.uniform(.6, 1.5) / np.linalg.norm(w_); o += np.sin(p @ w_ + r_.uniform(0, 6.28))
    return o / 2.1
# ---------------------------------------------------------------- his markings (photos): black coat, thin blaze, white muzzle, speckled neck and chest, left foreleg white to the elbow, right one black with a white foot, white hind feet, white tail tip
BLACK, WHITE, SPOT = A(.0105, .0100, .0100), A(.62, .61, .58), A(.10, .10, .105)
def coat(X, W):
    n1, n2, n3 = noise(X, 95, 1), noise(X, 330, 2), noise(X, 640, 3); dom = np.array(bones)[W.argmax(1)]; h = (X - H) @ HX; head = np.isin(dom, ["Head"]); w = np.zeros(len(X)); sp = np.zeros(len(X))          # w: white share, sp: speckled share
    bl = .0048 + .0050 * smooth((h[:, 1] - .045) / .05) + .034 * smooth((h[:, 1] - .112) / .030); w = np.where(head, smooth((bl + .0016 * n2 - np.abs(h[:, 0])) / .003 + .5) * smooth((h[:, 1] - .028) / .012) * (h[:, 2] > -.03), w); w = np.where(head & (h[:, 1] > .100) & (h[:, 2] < -.010 + .3 * (h[:, 1] - .10)), 1, w); w = np.where(head & (h[:, 2] < -.036) & (h[:, 1] > .02), .75, w); sp = np.where(head & (w > .5), .12, sp)
    nk = np.isin(dom, ["Neck"]); q = smooth((.440 - X[:, 2] + .35 * (X[:, 1] - .47) + .010 * n1) / .030); w = np.where(nk, .80 * q, w); sp = np.where(nk, .62, sp)
    ch = np.isin(dom, ["Spine1", "LeftShoulder", "RightShoulder"]); q = smooth((X[:, 1] - .405 + .5 * (.36 - X[:, 2]) + .012 * n1) / .035) * smooth((.415 - X[:, 2]) / .04); w = np.where(ch, .85 * q, w); sp = np.where(ch, .50, sp)
    la = np.isin(dom, ["LeftForeArm", "LeftHand"]); w = np.where(la, 1, w); sp = np.where(la, .24, sp); lu = dom == "LeftArm"; w = np.where(lu, smooth((V("LeftForeArm")[2] + .020 + .010 * n1 - X[:, 2]) / .02), w); sp = np.where(lu, .35, sp)
    rf = dom == "RightForeArm"; w = np.where(rf, smooth((V("RightHand")[2] + .030 + .010 * n1 - X[:, 2]) / .016), w); w = np.where(dom == "RightHand", 1, w); sp = np.where(rf | (dom == "RightHand"), .14, sp)
    for sd in ("Left", "Right"): m = dom == sd + "Foot"; w = np.where(m, smooth((V(sd + "Foot_end")[2] + .062 + .010 * n1 - X[:, 2]) / .016), w); sp = np.where(m, .10, sp)
    tl = np.isin(dom, ["Tail1"]); q = ((X - T1) @ td) / np.linalg.norm(T3 - T1); w = np.where(tl, smooth((q - .40 + .06 * n1) / .10), w); sp = np.where(tl, .03, sp)
    for sd in ("Left", "Right"):
        for lm, y0, dq in (("Hand", .010, .0120), ("Foot", .018, .0105)):
            m = dom == sd + lm; t_ = V(sd + lm + "_end"); lx, ly = X[:, 0] - t_[0], X[:, 1] - t_[1]; ln = np.min(np.abs(lx[:, None] - A(-dq, 0, dq)), 1); gro = np.where(m, smooth((.0026 - ln) / .0018) * smooth((ly - y0) / .008), 0);
            toes = gro if lm == "Hand" and sd == "Left" else np.maximum(toes, gro)
    leg = np.isin(dom, ["LeftForeArm", "RightForeArm", "LeftHand", "RightHand", "LeftFoot", "RightFoot"]); n3 = np.where(leg, noise(X, 1050, 13), n3)
    spot = smooth((n3 * .75 + n2 * .35 - (1.25 - 2.1 * sp)) / .30) * (sp > .02); c = BLACK * (1 + .35 * n1 + .25 * n2)[:, None].clip(.4, 2); wc = WHITE * (1 + .06 * n2)[:, None]; wc = wc * (1 - spot)[:, None] + SPOT * (.5 + .5 * rng.random(len(X)))[:, None] * spot[:, None]; return np.clip((c * (1 - w)[:, None] + wc * w[:, None]) * (1 - .88 * toes)[:, None], .003, 1), w
W = weights(v); C, _ = coat(v, W); N0 = normal(v)
def band(X, dom, grow=0.0):
    ax = H - A(0, .395, .425); ln = ((X - A(0, .395, .425)) @ ax) / (ax @ ax); ring = (ln > .20 - grow * 8 + .05 * np.sin(X[:, 0] * 60)) & (ln < .46 + grow * 8) & (X[:, 1] > .38 - grow) & (X[:, 2] > .33 - grow); cloth = (X[:, 1] > .44 - grow) & (ln < .30) & (X[:, 2] > .315 - grow + .95 * np.abs(X[:, 0])); return (cloth | ring) & np.isin(dom, ["Spine1", "Neck", "LeftShoulder", "RightShoulder"])
# ---------------------------------------------------------------- fur: length and lie by body part
def fur(n):
    a = np.linalg.norm(np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]), axis=1); k = rng.choice(len(F), n, p=a / a.sum()); q = rng.random((n, 2)); q = np.where(q.sum(1, keepdims=True) > 1, 1 - q, q); X = v[F[k, 0]] + (v[F[k, 1]] - v[F[k, 0]]) * q[:, :1] + (v[F[k, 2]] - v[F[k, 0]]) * q[:, 1:]; w = weights(X); N = normal(X); c, wh = coat(X, w); dom = np.array(bones)[w.argmax(1)]; h = (X - H) @ HX
    L = np.full(n, .030); lie = np.tile(A(0, -1, -.30), (n, 1)); lift = np.full(n, .34)
    def setp(m, l, d, up): L[m] = l if np.ndim(l) == 0 else l[m]; lie[m] = d; lift[m] = up
    setp(np.isin(dom, ["Hips", "Spine"]), .036 + .012 * smooth((.40 - X[:, 2]) / .05), A(0, -1, -.45), .32); setp(dom == "Spine1", .034 + .024 * smooth((.36 - X[:, 2]) / .06) + .014 * smooth((X[:, 1] - .38) / .05), A(0, -.9, -.55), .36); setp(np.isin(dom, ["LeftShoulder", "RightShoulder"]), .030, A(0, -.7, -.8), .30)
    setp(dom == "Neck", .046 + .016 * smooth((.44 - X[:, 2]) / .05), A(0, -.85, -.65), .42)
    for sd in ("Left", "Right"):
        setp(dom == sd + "Arm", .024, A(0, -.6, -.9), .28); m = dom == sd + "ForeArm"; back = smooth((-(N[:, 1]) - .15) / .5); setp(m, .008 + .030 * back, A(0, -.25, -1), .24); setp(dom == sd + "Hand", .0055, A(0, .2, -1), .20); setp(dom == sd + "UpLeg", .034 + .030 * smooth((-N[:, 1] - .1) / .5), A(0, -.75, -.75), .34); m = dom == sd + "Leg"; setp(m, .012 + .026 * smooth((-N[:, 1] - .1) / .5), A(0, -.4, -1), .26); setp(dom == sd + "Foot", .007, A(0, -.1, -1), .20)
    m = np.isin(dom, ["Tail", "Tail1"]); q = np.clip(((X - T1) @ td) / np.linalg.norm(T3 - T1), 0, 1); setp(m, .045 + .050 * np.sin(np.pi * np.clip(q * .8 + .15, 0, 1)), 0, .42); lie[m] = td + A(0, 0, -.25)
    m = dom == "Head"; lh = np.interp(h[:, 1], [-.02, .03, .08, .11, .17], [.030, .017, .008, .0055, .0032]) + .012 * smooth((np.abs(h[:, 0]) - .036) / .012) * smooth((.045 - h[:, 1]) / .03); setp(m, lh, 0, .22); lie[m] = -f + A(0, 0, -.10)
    L = np.where(band(X, dom, .004), .007, L); lie /= np.linalg.norm(lie, axis=1, keepdims=True); L *= rng.uniform(.65, 1.15, n); t = lie - N * (lie * N).sum(1, keepdims=True); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; cl = np.stack([noise(X, 70, 40 + i) for i in range(3)], 1) * .16 + rng.normal(0, .10, (n, 3)); d0 = t + N * lift[:, None] * 1.5 + cl; d0 /= np.linalg.norm(d0, axis=1, keepdims=True); d1 = t + N * lift[:, None] * .45 + cl + A(0, 0, -.18); d1 /= np.linalg.norm(d1, axis=1, keepdims=True)
    sd = np.cross(d0, N); sd /= np.linalg.norm(sd, axis=1, keepdims=True) + 1e-9; wd = (.00022 + .00034 * np.clip(L / .04, 0, 1.3))[:, None]; mid = X + d0 * (L * .5)[:, None]; tip = mid + d1 * (L * .5)[:, None]; b = np.stack([X - sd * wd, X + sd * wd, mid - sd * wd * .85, mid + sd * wd * .85, tip], 1).reshape(-1, 3)
    keep = ~((h[:, 1] > .168) & (dom == "Head")); c = c * rng.uniform(.70, 1.30, n)[:, None]; fr = (np.arange(n)[:, None, None] * 5 + np.array([[0, 1, 3], [0, 3, 2], [2, 3, 4]])[None])[keep].reshape(-1, 3); return b, fr, np.repeat(c, 5, 0), np.repeat(w, 5, 0)
FB, FF, FC, FW = fur(int(sys.argv[1]) if len(sys.argv) > 1 else 240000); print("fur", FF.shape, flush=True)
# ---------------------------------------------------------------- bandana: a ring round the neck and a cloth over nape and shoulders, 7 mm above the coat
Sb = S - .013; vb, Fb, _, _ = marching_cubes(Sb, 0.0, spacing=(res,) * 3); vb = vb + lo; Fb = Fb[:, ::-1]; wb = weights(vb); domb = np.array(bones)[wb.argmax(1)]; ok = band(vb, domb); fk_ = Fb[ok[Fb].all(1)]; us, inv = np.unique(fk_, return_inverse=True); vb, Fb, wb = vb[us], inv.reshape(-1, 3), wb[us]; nb = normal(vb); vb = vb + nb * (.0035 * noise(vb * A(1, .35, 1), 62, 7) + .0015 * noise(vb, 190, 8))[:, None]; print("bandana", vb.shape, flush=True)
ax_ = H - A(0, .395, .425); top = np.where((np.abs(vb[:, 0]) < .008) & (((vb - A(0, .395, .425)) @ ax_) / (ax_ @ ax_) > .26) & (((vb - A(0, .395, .425)) @ ax_) / (ax_ @ ax_) < .40))[0]; kc = vb[top[vb[top, 2].argmax()]] + A(0, 0, .004); print("knot at", kc)
def patch(P):          # strip of cloth (rows x columns) as faces, seen from both sides
    r_, c_ = P.shape[:2]; return P.reshape(-1, 3), np.array([[i * c_ + k, i * c_ + k + 1, (i + 1) * c_ + k + 1] for i in range(r_ - 1) for k in range(c_ - 1)] + [[i * c_ + k, (i + 1) * c_ + k + 1, (i + 1) * c_ + k] for i in range(r_ - 1) for k in range(c_ - 1)])
PV, PF, o_ = [vb], [Fb], len(vb); an = np.linspace(0, 2 * np.pi, 15); bn_ = np.linspace(-np.pi / 2, np.pi / 2, 9); kn = kc + np.stack([.0185 * np.cos(bn_)[:, None] * np.cos(an) * (1 + .10 * np.sin(3 * an)), .0120 * np.cos(bn_)[:, None] * np.sin(an), .0110 * np.sin(bn_)[:, None] * np.ones(15)], -1); a_, b_ = patch(kn); PV.append(a_); PF.append(b_ + o_); o_ += len(a_)
for sg, le, up in ((-1, .050, .016), (1, .042, .024)):          # two ends that flutter backwards
    q_ = np.linspace(0, 1, 12); cen_ = kc + np.stack([sg * (.010 + .034 * q_ + .006 * np.sin(5 * q_)), -.010 * q_ - le * q_, .004 + up * np.sin(2.6 * q_) - .012 * q_ ** 2], 1); wd_ = (.006 + .013 * np.sin(np.pi * np.clip(q_ * .72 + .04, 0, 1))) * (1 - .75 * q_ ** 3); c2 = np.linspace(-1, 1, 7); P_ = cen_[:, None] + wd_[:, None, None] * c2[None, :, None] * A(.80, -.25 * sg, -.35 * sg) + (.0035 * np.sin(c2[None] * 4 + q_[:, None] * 6))[..., None] * A(0, 0, 1); a_, b_ = patch(P_); PV.append(a_); PF.append(b_ + o_); o_ += len(a_)
n_ = o_ - len(vb); wk = np.zeros((n_, wb.shape[1])); wk[:, BI["Neck"]] = 1; vb, Fb, wb = np.concatenate(PV), np.concatenate(PF), np.concatenate([wb, wk])
# ---------------------------------------------------------------- bone movement in the dog's own frame, relative to the modelling pose
def move(name, a, b, d, r, g, org):
    J_, par_, P_, R_, dt_ = bvh.fk(name); B = np.stack([r, d, [0, 1, 0]]); I = np.arange(a, b + 1); q = P_[I] @ B.T; q[..., 2] -= g; q[..., :2] -= org(I)[:, None]; M = np.einsum("ab,njbc->njac", B, R_[I]); M = np.einsum("njab,jcb->njac", M, R0); return q, M
import gait
def frame(P_, a, b): return gait.frame(P_, a, b)
P1 = bvh.fk("D1_057_KAN01_001.bvh")[2]; d, r, g = frame(P1, 984, 1036); h0 = P1[976, 0]; lat = np.polyfit(np.arange(976, 1045), P1[976:1045, 0] @ r, 1); LQ, LM = move("D1_057_KAN01_001.bvh", 976, 1044, d, r, g, lambda I: np.stack([np.polyval(lat, I), np.full(len(I), h0 @ d)], 1))
P2 = bvh.fk("D1_010_KAN01_004.bvh")[2]; d, r, g = frame(P2, 14, 66); I_ = np.arange(8, 74); fw = np.polyfit(I_, P2[I_, 0] @ d, 2); sdw = np.polyfit(I_, P2[I_, 0] @ r, 2); GQ, GM = move("D1_010_KAN01_004.bvh", 17, 65, d, r, g, lambda I: np.stack([np.polyval(sdw, I), np.polyval(fw, I)], 1))
bi = np.array([j[b] for b in bones]); np.savez("dog4.npz", v=v.astype(np.float32), F=F.astype(np.int32), C=C.astype(np.float32), W=W.astype(np.float32), fv=FB.astype(np.float32), fF=FF.astype(np.int32), fC=FC.astype(np.float32), fW=FW.astype(np.float32), bv=vb.astype(np.float32), bF=Fb.astype(np.int32), bW=wb.astype(np.float32), rest=Q[bi], restall=Q, LQ=LQ[:, bi], LM=LM[:, bi], LQa=LQ, GQ=GQ[:, bi], GM=GM[:, bi], bones=np.array(bones), HX=HX, H=H, J=np.array(J)); print("saved", len(bones), "bones; leap", LQ.shape, "gallop", GQ.shape)
