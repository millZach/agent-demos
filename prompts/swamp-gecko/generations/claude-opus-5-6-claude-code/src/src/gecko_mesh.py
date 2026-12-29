"""Builds the game mesh: a structured quad cage fitted to the distance field in gecko_sdf.
python3 gecko_mesh.py  ->  ../work/mesh.npz"""
import numpy as np
from collections import defaultdict
import gecko_sdf as S
V = S.V
verts, part, tval, pin, smooth_w = [], [], [], [], []
faces, fpart = [], []
seams = set()
nset = {}                                    # vertex -> explicit normal
def add(P, p, t=0.0, pinned=False, sw=0.0):
    P = np.atleast_2d(np.asarray(P, float)); i0 = len(verts)
    for q in P: verts.append(q); part.append(p); tval.append(t); pin.append(pinned); smooth_w.append(sw)
    return np.arange(i0, i0 + len(P))
def face(p, *v):
    v = [int(x) for x in v]; w = []
    for x in v:
        if x not in w: w.append(x)
    if len(w) >= 3: faces.append(w); fpart.append(p)
def seam(loop, closed=False):
    loop = [int(x) for x in loop]
    for a, b in zip(loop, loop[1:] + (loop[:1] if closed else [])): seams.add((min(a, b), max(a, b)))
def strip(p, A, B, closed=True, flip=False):
    n = len(A)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; q = (A[i], A[j], B[j], B[i])
        face(p, *(q[::-1] if flip else q))

def ray_out(f, C, D, rmax=.5, n=160):
    """first exit of f (negative inside) along rays C + r D"""
    C = np.broadcast_to(np.asarray(C, float), D.shape); r = np.zeros(len(D)); lo = np.zeros(len(D)); hi = np.full(len(D), np.nan)
    rs = np.linspace(0, rmax, n); prev = f(C + D * 0); done = np.zeros(len(D), bool)
    for a, b in zip(rs, rs[1:]):
        v = f(C + D * b); h = (~done) & (v > 0) & (prev <= 0); lo[h] = a; hi[h] = b; done |= h; prev = np.where(done, prev, v)
        if done.all(): break
    assert done.all(), f'ray missed {np.where(~done)}'
    for _ in range(22):
        m = (lo + hi) / 2; v = f(C + D * m[:, None]); lo = np.where(v <= 0, m, lo); hi = np.where(v > 0, m, hi)
    return C + D * lo[:, None]

torso = lambda P: S.shape(P, legs=False, groove=False)
full = lambda P: S.shape(P)

# ================= mouth curves (left corner +X  ->  front  ->  right corner)
def mouth_curve(dz0, yend, n):
    piv = V(0, -.300); th = np.linspace(0, np.radians(125), 420); pts = []
    rs = np.linspace(.05, .32, 150)
    T, R = np.meshgrid(th, rs, indexing='ij'); X = piv[0] + R * np.sin(T); Y = piv[1] - R * np.cos(T)
    taper = 1 - S.smoothstep(yend - .070, yend, Y)
    P = np.stack([X, Y, S.mouth_z(X, Y) + dz0 * taper], -1); d = S.shape(P.reshape(-1, 3), legs=False).reshape(T.shape)
    for i in range(len(th)):
        k = np.where((d[i, 1:] > 0) & (d[i, :-1] <= 0))[0]
        if len(k) == 0: break
        k = k[-1]; a = d[i, k] / (d[i, k] - d[i, k + 1]); pts.append(P[i, k] * (1 - a) + P[i, k + 1] * a)
    pts = np.array(pts); e = np.where(pts[:, 1] >= yend)[0][0]
    a = (yend - pts[e - 1, 1]) / (pts[e, 1] - pts[e - 1, 1]); pts = np.vstack([pts[:e], pts[e - 1] * (1 - a) + pts[e] * a])
    full_ = np.vstack([pts[::-1], pts[1:] * V(-1, 1, 1)])       # +X side first
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(full_, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n + 1); return np.stack([np.interp(q, s, full_[:, i]) for i in range(3)], 1)

NU, NL, M = 16, 12, 8                         # columns over the top, columns under, rows in front of the mouth corner
N = NU + NL
KU, KL = NU + 2 * M, NL + 2 * M
crestU = mouth_curve(+.0115, S.MOUTH_CORNER_Y + .016, KU); crestL = mouth_curve(-.0115, S.MOUTH_CORNER_Y + .016, KL)
lipU = mouth_curve(+.0012, S.MOUTH_CORNER_Y, KU); lipL = mouth_curve(-.0012, S.MOUTH_CORNER_Y, KL)
crestL[0], crestL[-1] = crestU[0], crestU[-1]
cc = crestU[0]                                # crest corner, left

# ================= torso rings (tail base -> mouth corner)
ys = [.198, .163, .130, .095, .060, .025, -.010, -.045, -.080, -.115, -.150, -.184, -.216, S.MOUTH_CORNER_Y + .016]
top, bot = [], []
for i, y in enumerate(ys):
    zc = np.interp(-y, [-.2, -.05, .11, .18, .246], [.158, .178, .190, .230, .272]); C = V(0, y, zc)
    al_end = np.arctan2(cc[2] - .272, cc[0]); w = S.smoothstep(.10, .235, -y); al = np.radians(-12.5) * (1 - w) + al_end * w
    au = np.linspace(al, np.pi - al, NU + 1); ab = np.linspace(np.pi - al, 2 * np.pi + al, NL + 1)
    D = lambda a: np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    pu, pb = ray_out(torso, C, D(au)), ray_out(torso, C, D(ab))
    last = i == len(ys) - 1
    if last: pu[0], pu[-1] = crestU[0], crestU[-1]
    sw = float(np.interp(-y, [.12, .20], [.0, .5]))
    iu = add(pu, 'head' if i >= 11 else 'torso', i, False, sw); ib = add(pb[1:-1], 'head' if i >= 11 else 'torso', i, False, sw)
    if last: pin[iu[0]] = pin[iu[-1]] = True
    top.append(iu); bot.append(np.r_[iu[-1], ib, iu[0]])
RC = len(ys) - 1

# ================= head patches in front of the mouth corner
def head_patch(back, crest, ncol, sign, p):
    """rows RC+1..RC+M; boundary = crest curve; interior lifted from a plan-view Coons patch"""
    L = crest[:M + 1]; F = crest[M:M + ncol + 1]; R = crest[M + ncol:][::-1]; Bk = np.array([verts[i] for i in back])
    rows = [back]
    for j in range(1, M + 1):
        t = j / M; ids = []
        for c in range(ncol + 1):
            s = c / ncol
            if c == 0: ids.append(add(L[j], p, RC + j, True)[0]); continue
            if c == ncol: ids.append(add(R[j], p, RC + j, True)[0]); continue
            if j == M: ids.append(add(F[c], p, RC + j, True)[0]); continue
            q = (1 - s) * L[j] + s * R[j] + (1 - t) * Bk[c] + t * F[c] - ((1 - s) * (1 - t) * L[0] + s * (1 - t) * R[0] + (1 - s) * t * L[M] + s * t * R[M])
            o = V(0, -.33, .265); d = V(q[0] * .9, (q[1] - o[1]) * .9, sign * (.10 * np.sin(np.pi * s) * (1 - t**3) + .012)); d /= np.linalg.norm(d)
            ids.append(add(ray_out(torso, o, d[None])[0], p, RC + j, False, .5)[0])
        rows.append(np.array(ids))
    return rows
up = head_patch(top[RC], crestU, NU, +1, 'head')
lo = head_patch(bot[RC], crestL[::-1], NL, -1, 'jaw')     # bot runs right -> left
top += up[1:]; bot += lo[1:]
RT = len(top)

# ---- eye loops replace a 4x4 block on each side
EB = (RC, RC + 4, 2, 6)                    # row0,row1,col0,col1
dead_top = set()
eye_loops = {}
def eye_block(side):
    r0, r1, c0, c1 = EB; g = (lambda r, c: top[r][c]) if side > 0 else (lambda r, c: top[r][NU - c])
    for r in range(r0, r1):
        for c in range(c0, c1): dead_top.add((r, c if side > 0 else NU - 1 - c))
    for r in range(r0 + 1, r1):
        for c in range(c0 + 1, c1): dead_v.add(int(g(r, c)))
    ring = np.array([g(r0, c) for c in range(c0, c1)] + [g(r, c1) for r in range(r0, r1)] + [g(r1, c) for c in range(c1, c0, -1)] + [g(r, c0) for r in range(r1, r0, -1)])
    if side > 0:
        E = S.EYE_C; R = S.frame(S.EYE_AX); T = E - S.EYE_AX * .012; eye_loops['L'] = []
        a = np.radians(-45 + 22.5 * np.arange(16))         # (r0,c0) = back-outer corner, then up, forward, down
        for rad, deg, base in ((S.EYE_R * 1.145, 112, T), (S.EYE_R * 1.145, 91, T), (S.EYE_R * 1.145, 73, T), (S.EYE_R * 1.12, 64, T), (S.EYE_R * .965, 75, E)):
            th = np.radians(deg); eye_loops['L'].append(base + np.stack([np.sin(th) * np.cos(a), np.full(16, np.cos(th)), np.sin(th) * np.sin(a)], 1) @ R.T * rad)
    if side > 0:                                       # seed the block boundary round the eye, on the skin
        th = np.radians(126); Q = T + np.stack([np.sin(th) * np.cos(a), np.full(16, np.cos(th)), np.sin(th) * np.sin(a)], 1) @ R.T * S.EYE_R * 1.18
        for _ in range(4): Q = Q - np.clip(torso(Q), -.03, .03)[:, None] * S.grad(torso, Q)
        eye_loops['ring'] = Q
    for i, q in zip(ring, eye_loops['ring'] * V(side, 1, 1)):
        if not pin[i]: verts[i] = q
    loops = [ring]
    for k, Q in enumerate(eye_loops['L']): loops.append(add(Q * V(side, 1, 1), 'head', RC, k >= 3, (.35, .15, .08, 0, 0)[k]))
    for A, B in zip(loops, loops[1:]): strip('head', A, B, True)
    eye_rims.append(loops)
dead_v, eye_rims = set(), []
eye_block(+1); eye_block(-1)

# ================= legs
def frames_back(C, t_end, up_end):
    """parallel transport of the foot frame back up the leg"""
    n = len(C); T = np.zeros((n, 3)); T[:-1] = np.diff(C, axis=0); T[-1] = t_end; T[1:-1] = (C[2:] - C[:-2]); T /= np.linalg.norm(T, axis=1, keepdims=True); T[-1] = t_end
    U = np.zeros((n, 3)); U[-1] = up_end
    for i in range(n - 2, -1, -1): u = U[i + 1] - T[i] * (U[i + 1] @ T[i]); U[i] = u / np.linalg.norm(u)
    return T, U
#  opening ring: 5 across the top, side, 5 along the bottom, side
KANG = np.radians([148, 118, 90, 62, 32, 0, -32, -62, -90, -118, -148, 180])
def leg(side, C, f, foot, dirv, T_toes, scale, hole_rows, hole_cols, p, open_at):
    m = V(side, 1, 1); fa = lambda P: f(P * m)          # f lives on the +X side
    C = np.array(C) * m; dv = dirv * m; T, U = frames_back(C, dv, V(0, 0, 1)); rings = []
    for i in range(len(C)):
        W = np.cross(T[i], U[i])                         # sideways
        D = np.cos(KANG)[:, None] * W + np.sin(KANG)[:, None] * U[i]
        rings.append(add(ray_out(fa, C[i], D, .2), p, i, False, .4 if i < 4 else .25 if i < len(C) - 1 else 0.0))
    # hole boundary on the torso grid
    r0, r1 = hole_rows; c = hole_cols; col = lambda r, k: (top[r][k] if 0 <= k <= NU else bot[r][k - NU] if k > NU else bot[r][NL + k])
    H = [col(r0, k) for k in range(c[0], c[1])] + [col(r, c[1]) for r in range(r0, r1)] + [col(r1, k) for k in range(c[1], c[0], -1)] + [col(r, c[0]) for r in range(r1, r0, -1)]
    H = np.array(H); Pv = np.array(verts); W0 = np.cross(T[0], U[0])
    an = lambda ids: np.unwrap(np.arctan2((Pv[ids] - Pv[ids].mean(0)) @ U[0], (Pv[ids] - Pv[ids].mean(0)) @ W0)); a1 = an(rings[0]); aH = an(H)
    if np.sign(aH[-1] - aH[0]) != np.sign(a1[-1] - a1[0]): H = H[::-1]
    best = min(((np.abs(np.angle(np.exp(1j * (an(np.roll(H, s)) - a1)))).sum(), s) for s in range(12))); print(p, side, 'hole/ring angle error (deg)', round(np.degrees(best[0]) / 12, 1)); H = np.roll(H, best[1])
    loops = [H] + rings
    for r in range(r0, r1):
        for k in range(c[0], c[1]): (dead_top if 0 <= k < NU else dead_bot).add((r, k if 0 <= k < NU else (k - NU if k >= NU else NL + k)))
    fl = side < 0
    fl = not fl
    for A, B in zip(loops, loops[1:]): strip(p, A, B, True, flip=fl)
    seam(H, True); heel = len(loops) - 3
    seam([L[8] for L in loops[:heel + 1]])               # back of the leg down to the heel
    seam([loops[heel][k] for k in (8, 7, 6, 5)]); seam([loops[heel][k] for k in (8, 9, 10, 11)])
    seam([L[5] for L in loops[heel:]]); seam([L[11] for L in loops[heel:]])
    # toes: 4 columns x 2 rows on the opening
    O = rings[-1]; PO = np.array([verts[i] for i in O]); mid = [O[11]]
    for k in (1, 2, 3): mid.append(add((PO[k] + PO[10 - k]) / 2 + dv * .004, p, len(C), False)[0])
    mid.append(O[5]); topv = [O[k] for k in range(5)]; botv = [O[k] for k in (10, 9, 8, 7, 6)]
    toes = S.toes(foot, dirv, scale)
    order = range(4)
    # column 0 of the opening is at KANG 148 = -W side; find which toe that is
    toeinfo = [(s * m, e * m, d * m) for s, e, d in toes]
    side0 = PO[0] - PO[4]; toeinfo.sort(key=lambda q: -(q[1] @ side0))
    tf = lambda P: S.toe_sdf(P * m, [toes_cur], scale)
    for q in order:
        base = np.array([botv[q], mid[q], topv[q], topv[q + 1], mid[q + 1], botv[q + 1]])
        s, e, d = toeinfo[q]; toes_cur = (s * m, e * m, d * m)
        W = np.array(verts[base[4]]) - np.array(verts[base[1]]); W[2] = 0; W -= d * (W @ d); W /= np.linalg.norm(W)
        A6 = np.radians([-142, 172, 118, 62, 8, -38]); cl = np.cos(A6)[:, None] * W + np.sin(A6)[:, None] * V(0, 0, 1)
        LL = np.linalg.norm(e - s); PR = S.PAD_R * scale; prev = base; tl = []
        for ds, zz in ((.40 * LL, 0), (.64 * LL, 0), (LL - .52 * PR, 0), (LL + .02 * PR, 0), (LL + .56 * PR, 0), (LL + .90 * PR, -.001)):
            c0 = s + d * ds; c0[2] = np.interp(ds, [0, LL], [s[2], e[2]]) + zz
            ring = add(ray_out(tf, c0, cl, .06), p + '_toe', ds / LL, True); strip(p + '_toe', prev, ring, True, flip=fl); prev = ring; tl.append(ring)
        a = prev; q1, q2 = (a[0], a[1], a[4], a[5]), (a[1], a[2], a[3], a[4])
        for qq in (q1, q2): face(p + '_toe', *(qq[::-1] if fl else qq))
        seam([base[1]] + [r[1] for r in tl] + [tl[-1][4]] + [r[4] for r in tl[::-1]] + [base[4]])
    leg_loops.append((p, side, loops))
dead_bot, leg_loops = set(), []
lerp = lambda a, b, t: a * (1 - t) + b * t
CF = [lerp(S.F_SH, S.F_EL, .62), lerp(S.F_SH, S.F_EL, .95) + V(-.004, -.006, .002), lerp(S.F_EL, S.F_WR, .30), lerp(S.F_EL, S.F_WR, .66), S.F_WR + V(.003, -.002, .006), S.F_FOOT + V(-.004, .012, .007), S.F_FOOT + S.F_DIR * .021 + V(0, 0, .001)]
CH = [lerp(S.H_HIP, S.H_KN, .80) + V(0, .006, -.006), lerp(S.H_HIP, S.H_KN, .96) + V(-.004, .006, -.010), lerp(S.H_KN, S.H_AN, .30) + V(.003, .002, 0), lerp(S.H_KN, S.H_AN, .50), lerp(S.H_KN, S.H_AN, .78), S.H_AN + V(.004, -.006, .004), S.H_FOOT + V(-.005, .012, .007), S.H_FOOT + S.H_DIR * .023 + V(0, 0, .001)]
for sd in (+1, -1):
    cols = (-1, 2) if sd > 0 else (NU - 2, NU + 1)
    leg(sd, CF, S.leg_f, S.F_FOOT, S.F_DIR, S.F_TOES, 1.0, (7, 10), cols, 'legf', None)
    leg(sd, CH, S.leg_h, S.H_FOOT, S.H_DIR, S.H_TOES, 1.12, (2, 5), cols, 'legh', None)

# ================= torso / head faces
for r in range(RT - 1):
    for c in range(NU):
        if (r, c) not in dead_top: face('head' if r >= 11 else 'torso', top[r][c], top[r + 1][c], top[r + 1][c + 1], top[r][c + 1])
    for c in range(NL):
        if (r, c) not in dead_bot: face(('jaw' if r >= RC else 'head') if r >= 11 else 'torso', bot[r][c], bot[r + 1][c], bot[r + 1][c + 1], bot[r][c + 1])
seam([bot[r][NL // 2] for r in range(RT)])
seam(list(top[11]) + list(bot[11][1:-1]), True)

# ================= tail: 28 -> 14 at the pinch, then rings to the tip
TN = 14; base = np.r_[top[0], bot[0][1:-1]]            # CCW seen from behind? order: left, over top, right, under
Cb = V(0, .0, 0); prev = None; tl_t = np.array([.95, 1.45, 1.95, 2.45, 2.95, 3.45, 3.95, 4.45, 4.95, 5.45, 5.95, 6.4, 6.78])
idx = tl_t / 7 * (len(S.TAIL_PTS) - 1); tailf = lambda P: S.shape(P, legs=False, groove=False); tail_rings = []
for k, ii in enumerate(idx):
    j = int(ii); C = lerp(S.TAIL_PTS[j], S.TAIL_PTS[min(j + 1, 49)], ii - j); T = S.unit(S.TAIL_PTS[min(j + 2, 49)] - S.TAIL_PTS[max(j - 1, 0)]); U = S.unit(np.cross(V(1, 0, 0), T)) * -1
    if U[2] < 0: U = -U
    a0 = np.radians(-12.5); a = np.concatenate([np.linspace(a0, np.pi - a0, 9), np.linspace(np.pi - a0, 2 * np.pi + a0, 7)[1:-1]])
    ring = add(ray_out(tailf, C, np.stack([np.cos(a), 0 * a, 0 * a], 1) + np.sin(a)[:, None] * U, .25), 'tail', tl_t[k]); tail_rings.append(ring)
r0 = tail_rings[0]                                      # 28 verts -> 14 verts: each coarse edge takes two fine edges
for i in range(TN):
    a, b, c = base[2 * i], base[(2 * i + 1) % N], base[(2 * i + 2) % N]; p, q = r0[i], r0[(i + 1) % TN]
    face('tail', p, a, b); face('tail', p, b, q); face('tail', q, b, c)
for A, B in zip(tail_rings, tail_rings[1:]): strip('tail', A, B, True, flip=True)
tip = add(S.TAIL_PTS[-1] + S.unit(S.TAIL_PTS[-1] - S.TAIL_PTS[-3]) * .013, 'tail', 7.0, True)[0]
for i in range(TN): face('tail', tail_rings[-1][(i + 1) % TN], tail_rings[-1][i], tip)
seam(list(base), True); seam([bot[0][NL // 2]] + [r[11] for r in tail_rings] + [tip])

# ================= lips and mouth interior
crest = np.r_[[top[RC + j][0] for j in range(0, M + 1)], top[RT - 1][1:NU], [top[RC + j][NU] for j in range(M, -1, -1)],   # upper: left corner -> right corner
              [bot[RC + j][0] for j in range(1, M + 1)], bot[RT - 1][1:NL], [bot[RC + j][NL] for j in range(M, 0, -1)]].astype(int)  # lower: right -> left
KT = len(crest); PL = np.vstack([lipU, lipL[::-1][1:-1]]); assert len(PL) == KT == KU + KL
upper = np.arange(KT) <= KU; s_up = np.where(upper, 1.0, -1.0); s_up[0] = s_up[KU] = 0
Cm = V(0, -.300, 0)
def bag(k, dz, y0=0.0):
    Q = PL.copy(); Q[:, 0] *= k; Q[:, 1] = Cm[1] + (Q[:, 1] - Cm[1]) * k + y0; Q[:, 2] += s_up * dz; return Q
def open_amt():                                       # interior height fades out at the corners
    a = np.minimum(np.arange(KT), np.abs(np.arange(KT) - KU)); a = np.where(upper, a, np.minimum(np.arange(KT) - KU, KT - np.arange(KT))); return np.clip(a / 5.0, 0, 1)
oa = open_amt()
L0 = add(PL, 'lip', 0, True)
def ins(k, dz, y0, tag): Q = PL.copy(); B = bag(k, 0, y0); B[:, 2] = Q[:, 2] + s_up * dz * oa; return add(B, tag, 0, True)
L1 = ins(.955, .0012, 0, 'mouth'); L2 = ins(.80, .024, .008, 'mouth')
strip('lip', crest, L0, True); strip('mouth', L0, L1, True); strip('mouth', L1, L2, True)
P2 = np.array([verts[i] for i in L2]); C3 = V(0, -.285, .262); half = KT // 2
L3 = add(C3 + (P2[::2] - C3) * V(.50, .50, 1.05), 'mouth', 1, True)
for i in range(half):
    a, b, c = L2[2 * i], L2[2 * i + 1], L2[(2 * i + 2) % KT]; p, q = L3[i], L3[(i + 1) % half]
    face('mouth', a, b, p); face('mouth', b, q, p); face('mouth', b, c, q)
thr = add(V(0, -.245, .270), 'mouth', 2, True)[0]
for i in range(half): face('mouth', L3[i], L3[(i + 1) % half], thr)
seam(crest, True); seam(L0, True)

# ================= tongue: fat, 8 round, along y
tg = []; TY = np.array([-.262, -.304, -.350, -.392, -.424, -.446, -.459]); TW = np.array([.044, .062, .071, .070, .062, .046, .024]); TH = np.array([.008, .010, .0110, .0108, .0100, .0085, .0055])
TZ = np.array([.244, .238, .2335, .2315, .2308, .2303, .2300])
for k in range(len(TY)):
    a = np.radians([-24, 24, 58, 90, 122, 156, 204, 270]); g = np.where(np.abs(np.degrees(a) - 90) < 1, .74, 1.0)   # centre groove
    tg.append(add(np.stack([TW[k] * np.cos(a) / np.cos(a[0]), np.full(8, TY[k]), TZ[k] + TH[k] * np.sin(a) * g], 1), 'tongue', k, True))
for A, B in zip(tg, tg[1:]): strip('tongue', A, B, True)
a = tg[-1]; face('tongue', a[0], a[1], a[2], a[3]); face('tongue', a[0], a[3], a[6], a[7]); face('tongue', a[3], a[4], a[5], a[6])
seam([r[0] for r in tg]); seam([r[6] for r in tg]); seam([a[0], a[7], a[6]])

# ================= eyeballs and lids
def patch(p, G, flip, normals):
    ids = [add(g, p, i, True) for i, g in enumerate(G)]
    for i, n in zip(ids, normals):
        for a, b in zip(i, n): nset[int(a)] = b
    for A, B in zip(ids, ids[1:]): strip(p, A, B, False, flip)
    return ids
for sd in (+1, -1):
    m = V(sd, 1, 1); E = S.EYE_C * m; g = S.GAZE; sfx = '.L' if sd > 0 else '.R'
    R = S.frame(g); a = np.linspace(0, 2 * np.pi, 19)[:-1] + np.pi / 18; pr = None
    pole = add(E + g * S.EYE_R * m, 'eye' + sfx, 0, True)[0]; nset[pole] = g * m
    for deg in (17, 34, 50, 66, 84, 108):
        th = np.radians(deg); n = (np.stack([np.sin(th) * np.cos(a), np.full(18, np.cos(th)), np.sin(th) * np.sin(a)], 1) @ R.T) * m
        ring = add(E + n * S.EYE_R, 'eye' + sfx, deg, True)
        for i, q in zip(ring, n): nset[int(i)] = q
        if pr is None:
            for i in range(18): face('eye' + sfx, *((pole, ring[i], ring[(i + 1) % 18]) if sd > 0 else (pole, ring[(i + 1) % 18], ring[i])))
        else: strip('eye' + sfx, pr, ring, True, flip=(sd > 0))
        pr = ring
    F = S.eye_frame(); lam = np.radians(np.linspace(-84, 84, 11))
    def arc(phi, r, off=0.0): return np.stack([np.sin(lam), np.cos(lam) * np.cos(phi), np.cos(lam) * np.sin(phi)], 1) * (r * (1 - .055 * S.smoothstep(.95, 1.47, np.abs(lam))))[:, None]
    for nm, ph in (('lidU', (33, 53, 76, 100, 124)), ('lidL', (-46, -66, -87, -108))):
        G, Nn = [], []; sgn = 1 if nm == 'lidU' else -1; ro = S.EYE_R * 1.036; ri = S.EYE_R * 1.004
        e = np.radians(ph[0]); inn = arc(e + sgn * .03, ri); G.append(inn); Nn.append(-sgn * arc(e + np.pi / 2, 1))
        c = arc(e - sgn * .035, (ro + ri) / 2 + .0012); G.append(c); nn = arc(e, 1) * .7 - sgn * arc(e + np.pi / 2, 1) * .7; Nn.append(nn)
        for q in ph: G.append(arc(np.radians(q) + (sgn * .05 if q == ph[0] else 0), ro)); Nn.append(arc(np.radians(q), 1))
        G = [E + (x @ F.T) * m for x in G]; Nn = [(x @ F.T) * m for x in Nn]; Nn = [x / np.linalg.norm(x, axis=1, keepdims=True) for x in Nn]
        patch(nm + sfx, G, (sgn > 0) != (sd > 0), Nn)

# ================= compact, relax on the surface, normals
P = np.array(verts); part = np.array(part); tval = np.array(tval, float); pin = np.array(pin); sw = np.array(smooth_w)
nb = defaultdict(set)
for f in faces:
    for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a)
used = np.array(sorted(nb)); assert not (set(used) & dead_v), 'dead verts used'
for L in leg_loops:                                    # soften the leg roots: hole boundary and two rings round it
    core = set(int(x) for x in L[2][0]); r1 = set().union(*[nb[x] for x in core]); 
    r2 = set().union(*[nb[x] for x in r1])
    for x in core | r1 | r2: sw[x] = np.where(pin[x], 0, max(sw[x], .4))
exterior = np.isin(part, ['torso', 'head', 'jaw', 'tail', 'legf', 'legh'])
mv = np.array([i for i in used if sw[i] > 0 and not pin[i] and exterior[i]]); mx = max(len(nb[i]) for i in mv)
I = np.zeros((len(mv), mx), int); Wt = np.zeros((len(mv), mx))
for k, i in enumerate(mv): q = sorted(nb[i]); I[k, :len(q)] = q; Wt[k, :len(q)] = 1 / len(q)
def project(P, ids, f, it=2):
    for _ in range(it):
        q = P[ids]; d = f(q); g = S.grad(f, q); P[ids] = q - np.clip(d, -.02, .02)[:, None] * g
for it in range(130):
    avg = (P[I] * Wt[..., None]).sum(1); lamb = sw[mv] * (1.0 if it < 40 else 1.0); hl = np.isin(part[mv], ['head', 'jaw'])
    lamb = np.where(hl | (it < 40), lamb, 0); P[mv] += lamb[:, None] * (avg - P[mv]); project(P, mv, full, 1)
ext = np.array([i for i in used if exterior[i] and not pin[i]]); project(P, ext, full, 4)
for L in eye_rims:                                     # rim vertices buried under the cheek come up to the skin
    for _ in range(4): q = P[L[4]]; dd = full(q); P[L[4]] = q - np.minimum(dd - .0008, 0)[:, None] * S.grad(full, q)
# mirror symmetry
from scipy.spatial import cKDTree
tree = cKDTree(P[used]); d, j = tree.query(P[used] * V(-1, 1, 1)); print('symmetry error max %.5f' % d.max(), {q: round(float(d[part[used] == q].max()), 4) for q in np.unique(part[used])})
assert d.max() < .012, 'not symmetric'
P[used] = (P[used] + P[used][j] * V(-1, 1, 1)) / 2
# consistent winding per connected piece, then outward by reference
ext_parts = ['torso', 'head', 'jaw', 'tail', 'legf', 'legh', 'legf_toe', 'legh_toe', 'lip']
def fnormal(f):
    q = P[f]; return np.cross(q, np.roll(q, -1, 0)).sum(0)
e2f = defaultdict(list)
for i, f in enumerate(faces):
    for a, b in zip(f, f[1:] + f[:1]): e2f[(min(a, b), max(a, b))].append(i)
assert max(len(v) for v in e2f.values()) <= 2, 'non-manifold edge'
seen = np.zeros(len(faces), bool); nflip = 0
for s0 in range(len(faces)):
    if seen[s0]: continue
    comp = [s0]; seen[s0] = True; st = [s0]
    while st:
        i = st.pop(); f = faces[i]
        for a, b in zip(f, f[1:] + f[:1]):
            for j in e2f[(min(a, b), max(a, b))]:
                if seen[j]: continue
                h = faces[j]
                if any((x, y) == (a, b) for x, y in zip(h, h[1:] + h[:1])): faces[j] = h[::-1]; nflip += 1
                seen[j] = True; comp.append(j); st.append(j)
    cen = np.array([P[faces[i]].mean(0) for i in comp]); nn = np.array([fnormal(faces[i]) for i in comp]); pp = np.array([fpart[i] for i in comp])
    m = np.isin(pp, ext_parts)
    if m.any(): sc = (S.grad(full, cen[m]) * nn[m]).sum()
    elif faces[s0][0] in nset: sc = sum(fnormal(faces[i]) @ sum(nset[x] for x in faces[i]) for i in comp)
    else: sc = ((cen - cen.mean(0)) * nn).sum()
    if sc < 0:
        for i in comp: faces[i] = faces[i][::-1]
print('pieces oriented, flips', nflip)
Nrm = np.zeros_like(P); fn = np.zeros_like(P)
for f in faces:
    q = P[f]; n = np.zeros(3)
    for a, b in zip(q, np.roll(q, -1, 0)): n += np.cross(a, b)
    for x in f: fn[x] += n
fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12); Nrm[:] = fn
g = S.grad(full, P[used]); sd_ = np.isin(part[used], ['torso', 'head', 'jaw', 'tail', 'legf', 'legh', 'legf_toe', 'legh_toe', 'lip'])
flipd = (g * fn[used]).sum(1); print('exterior normals disagreeing with surface:', int(((flipd < 0) & sd_).sum()), 'of', int(sd_.sum()))
for q in np.unique(part[used]):
    m_ = part[used] == q; print('  %-10s verts %4d  bad normals %d' % (q, m_.sum(), ((flipd < 0) & m_).sum() if sd_[m_].any() else -1))
gs = S.grad(lambda q: S.shape(q, groove=False), P[used]); lipv = part[used] == 'lip'; g = np.where(lipv[:, None], g, gs); flipd = (g * fn[used]).sum(1)   # skin shading ignores the lip groove, so the cheek stays smooth
use = sd_ & (flipd > .35); Nrm[used[use]] = g[use]
bad = 0
for i, n in nset.items():
    if (fn[i] @ n) < 0: bad += 1
    Nrm[i] = n
print('sphere parts with flipped winding:', bad)
re = np.full(len(P), -1); re[used] = np.arange(len(used))
F4 = [[int(re[x]) for x in f] for f in faces]; tris = sum(len(f) - 2 for f in F4)
FA = np.array([f + [-1] * (4 - len(f)) for f in F4]); SE = np.array([[re[a], re[b]] for a, b in seams if re[a] >= 0 and re[b] >= 0])
# tags for skinning: crest index for lip and mouth loops, hole boundaries
aux = np.full(len(P), -1); 
for L in (L0, L1, L2): aux[L] = np.arange(KT)
aux[L3] = np.arange(half) * 2
hole = {f'hole_{p}_{"L" if sd > 0 else "R"}': re[np.array(L[0], int)] for p, sd, L in leg_loops}
row = np.full(len(P), -1.0); low = np.zeros(len(P), bool)
for r_ in range(RT):
    row[bot[r_]] = r_; low[bot[r_][1:-1] if r_ <= RC else bot[r_]] = True; row[top[r_]] = r_
np.savez('../work/mesh.npz', crest=re[crest], KU=KU, aux=aux[used], row=row[used], low=low[used], RC=RC, **hole, P=P[used], N=Nrm[used], part=part[used], t=tval[used], F=FA, fpart=np.array(fpart), seams=SE)
cnt = defaultdict(int)
for f, p in zip(F4, fpart): cnt[p] += len(f) - 2
print('verts', len(used), 'faces', len(F4), 'tris', tris, dict(cnt))
