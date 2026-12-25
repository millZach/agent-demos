"""camp flames without a grid solver: hot gas as many particles that rise through a rolling curl field, are pulled to the middle, cool and thin out; splatted into one vdb per picture. real metres, box -.75.. in x and y, -.05.. in z"""
import numpy as np, openvdb, sys, os
OUT, NF = sys.argv[-2], int(sys.argv[-1]); os.makedirs(OUT, exist_ok=True); H = .020; NX, NY, NZ = 76, 76, 100; O = np.array([-.76, -.76, -.04]); r = np.random.default_rng(6)
G = r.normal(0, 1, (3, 32, 32, 32)).astype(np.float32)
def tri(g, p):
    i = np.floor(p).astype(int); f = p-i; f = f*f*(3-2*f); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + g[(i[:, 0]+a) % 32, (i[:, 1]+b) % 32, (i[:, 2]+c) % 32]*((f[:, 0] if a else 1-f[:, 0])*(f[:, 1] if b else 1-f[:, 1])*(f[:, 2] if c else 1-f[:, 2]))
    return o
def curl(p, e=.05):
    d = []
    for ax in range(3): q = np.zeros(3); q[ax] = e; d.append([(tri(G[k], p+q)-tri(G[k], p-q))/(2*e) for k in range(3)])
    return np.stack([d[1][2]-d[2][1], d[2][0]-d[0][2], d[0][1]-d[1][0]], 1)
src = np.array([[.21*np.sqrt((i+.5)/9)*np.cos(i*2.4), .21*np.sqrt((i+.5)/9)*np.sin(i*2.4), .10 + .03*(i % 3)] for i in range(9)]); ph = r.uniform(0, 6.28, (9, 2)); P = np.zeros((0, 3)); A = np.zeros(0); L = np.zeros(0); SUB = 3; dt = 1/60/SUB; t = 0.0
for f in range(1, NF+1):
    for _ in range(SUB):
        t += dt; wake = np.clip((t-.02)/.30, 0, 1); wake = wake*wake*(3-2*wake)*(1 + .55*np.exp(-((t-.42)/.13)**2)); fuel = np.clip(.55 + .55*np.sin(t*2*np.pi*(1.3+.25*np.arange(9)) + ph[:, 0]) + .35*np.sin(t*2*np.pi*3.1 + ph[:, 1]), .05, 1.5)*wake; n = r.poisson(fuel*22)
        for k in range(9):
            if n[k]: m = n[k]; P = np.concatenate([P, src[k] + r.normal(0, 1, (m, 3))*[.045, .045, .014]]); A = np.concatenate([A, np.zeros(m)]); L = np.concatenate([L, r.gamma(6, .076, m)*(.65 + .45*fuel[k])])
        h = np.maximum(P[:, 2], 0); age = A/L; sc = lambda s, sp: P*s - np.array([0, 0, t*sp*s]) + 7; v = curl(sc(3.2, 1.3))*.105*(.35 + 1.4*h)[:, None]*3.2/3 + curl(sc(8.0, 1.7))*.030*(.5 + h)[:, None]; up = .50 + 1.75*np.clip(A/.35, 0, 1)**.7; gust = .25 + .35*np.exp(-((t-.15)/.3)**2) + .18*np.sin(t*2.3) + .10*np.sin(t*5.1)
        v[:, 2] += up; v[:, :2] -= P[:, :2]*(1.9*np.exp(-h/.45))[:, None]; v[:, 0] += gust*np.clip(h/.5, 0, 1.3); P = P + v*dt; A = A + dt; ok = (A < L) & (P[:, 2] < 1.85) & (np.abs(P[:, :2]) < .70).all(1); P, A, L = P[ok], A[ok], L[ok]
    D = np.zeros((NX, NY, NZ), np.float32); T = np.zeros_like(D); c = 1-(A/L); w = (np.clip(c, 0, 1)**.8)*np.clip(A/.03, 0, 1); q = (P-O)/H; i = np.floor(q).astype(int); fr = q-i
    for a in (0, 1):
        for b in (0, 1):
            for d in (0, 1): k = (np.clip(i[:, 0]+a, 0, NX-1), np.clip(i[:, 1]+b, 0, NY-1), np.clip(i[:, 2]+d, 0, NZ-1)); ww = w*(fr[:, 0] if a else 1-fr[:, 0])*(fr[:, 1] if b else 1-fr[:, 1])*(fr[:, 2] if d else 1-fr[:, 2]); np.add.at(D, k, ww); np.add.at(T, k, ww*c)
    for ax, n_ in ((0, 1), (1, 1), (2, 3)):
        for _ in range(n_): D = .5*D + .25*(np.roll(D, 1, ax)+np.roll(D, -1, ax)); T = .5*T + .25*(np.roll(T, 1, ax)+np.roll(T, -1, ax))
    heat = T/(D+1e-4); D = 1-np.exp(-D*1.0); D[D < .02] = 0
    gr = []
    for nm, X in (("flame", D), ("temperature", np.where(D > 0, heat, 0))): g = openvdb.FloatGrid(); g.copyFromArray(X, tolerance=.004); g.name = nm; tr = openvdb.createLinearTransform(H); tr.postTranslate(tuple(O + H/2)); g.transform = tr; g.gridClass = openvdb.GridClass.FOG_VOLUME; gr.append(g)
    openvdb.write(f"{OUT}/f_{f:04d}.vdb", grids=gr)
    if f in (8, 16, 25, 40, 67, 100, 150): np.save(f"{OUT}/p_{f:04d}.npy", np.concatenate([D.sum(1).T[::-1]/8, D[:, NY//2].T[::-1]], 0)); print("==", f, len(P), "height", round((np.where((D > .15).any((0, 1)))[0].max())*H + O[2], 2), flush=True)
