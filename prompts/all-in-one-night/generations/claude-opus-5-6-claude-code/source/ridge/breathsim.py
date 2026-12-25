"""three breaths as real smoke: particles leave the mouth as a warm jet, slow down, rise, are carried to the right by a light wind and stirred by small eddies; written as one density file per picture.
python3 breathsim.py simulate -> tmp/breath.npz ; blender -b -P breathsim.py -- vdb -> smoke/b_####.vdb   (coordinates: figure, origin HIP)"""
import sys, os, numpy as np
H = "/root/work/christmas/ridge/"; F0, F1 = 2700, 3036; VOX = .011
MOUTH = np.array([.012, .372, .835]); BR = [(45.2, 1.15, 1.0, 0), (47.4, 1.25, 1.1, 1), (49.0, 1.30, 1.45, 2)]                 # start, length of breathing out, amount
LO = np.array([-.22, .25, .50]); N3 = np.array([216, 146, 128])
def sim():
    import torch; D = "cuda"; g = torch.Generator(D).manual_seed(3); T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32, device=D)
    def vec(n, k):                                                   # smooth random vector potential, periodic
        r = torch.randn(3, n, n, n, device=D, generator=g); f = torch.fft.fftn(r, dim=(1, 2, 3)); q = torch.fft.fftfreq(n, 1 / n, device=D); K = (q[:, None, None] ** 2 + q[None, :, None] ** 2 + q[None, None, :] ** 2).sqrt(); r = torch.fft.ifftn(f * torch.exp(-((K - k) / (k * .45)) ** 2), dim=(1, 2, 3)).real; r = r / r.std()
        d = lambda a, ax: (torch.roll(a, -1, ax) - torch.roll(a, 1, ax)) / 2 * n / (2 * np.pi); c = torch.stack([d(r[2], 1) - d(r[1], 2), d(r[0], 2) - d(r[2], 0), d(r[1], 0) - d(r[0], 1)]); return c / c.std()
    E = [(vec(64, 4), .80, .190), (vec(64, 5), .34, .215), (vec(64, 6), .14, .115)]      # field, size of the box in metres, speed
    def field(V, p, L): q = ((p / L) % 1) * 2 - 1; n = V.shape[1]; Vp = torch.nn.functional.pad(V[None], (0, 1, 0, 1, 0, 1), mode="circular"); return torch.nn.functional.grid_sample(Vp, q[None, None, None][..., [2, 1, 0]], align_corners=True)[0, :, 0, 0].T
    dt = 1 / 120; out = {}; P = []; 
    M = 1700000; X = torch.zeros(0, 3, device=D); V = X.clone(); A = torch.zeros(0, device=D); W = A.clone(); wind = T([.50, .13, .0]); d0 = T([.22, 1.0, -.06]); d0 = d0 / d0.norm()
    t = F0 / 60
    for f in range(F0, F1):
        for h in range(2):
            t = f / 60 + h * dt
            for s0, L, am, k in BR:
                u = (t - s0) / L
                if 0 <= u < 1:
                    r = np.sin(np.pi * u ** .75) ** .8; n = int(M / 120 * r); am_ = am * 620000 / M; e = torch.randn(n, 3, device=D, generator=g); a = torch.rand(n, device=D, generator=g) * 2 * np.pi; q = torch.rand(n, device=D, generator=g).sqrt() * .013; p = T(MOUTH) + torch.stack([q * a.cos() * 1.5, 0 * a, q * a.sin()], 1); sp = 1.40 * r * (.75 + .35 * torch.rand(n, device=D, generator=g)); ph_ = t * 6.3 + k * 2; dj = d0 + T([.16 * np.sin(ph_), 0, .20 * np.sin(ph_ * 1.37 + 1)]); sp = sp * (1 + .28 * np.sin(ph_ * 1.9)); v = dj * sp[:, None] + e * .125 * sp[:, None]
                    X = torch.cat([X, p]); V = torch.cat([V, v]); A = torch.cat([A, torch.zeros(n, device=D)]); W = torch.cat([W, torch.full((n,), am_, device=D)])
            if len(X):
                sl = torch.exp(-A * 3.6)[:, None]; rise = .060 + .190 * torch.exp(-A * .9); air = wind + torch.stack([0 * A, 0 * A, rise], 1); drift = T([.02, .0, .03]) * t; grow = (1 - torch.exp(-A * 6.0))[:, None]
                for V_, L, s in E: air = air + field(V_, X + drift * (1 + .3 / L) + 7 * L, L) * s * grow
                V = V + (air - V) * (1 - torch.exp(torch.tensor(-dt * 4.2, device=D))); X = X + V * dt; A = A + dt
        if len(X):
            m = A < 3.4; X, V, A, W = X[m], V[m], A[m], W[m]
        w = W * (1 - .93 * torch.exp(-(A / .34) ** 2)) * torch.exp(-A / 1.5) * torch.clamp((3.4 - A) / .8, 0, 1); q = (X - T(LO)) / VOX; i = q.floor().long(); fr = q - i; G = torch.zeros(int(N3.prod()), device=D); n3 = torch.tensor(N3, device=D)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1): j = i + torch.tensor([dx, dy, dz], device=D); ok = ((j >= 0) & (j < n3)).all(1); c = (fr[:, 0] if dx else 1 - fr[:, 0]) * (fr[:, 1] if dy else 1 - fr[:, 1]) * (fr[:, 2] if dz else 1 - fr[:, 2]) * w; G.index_add_(0, ((j[:, 0] * n3[1] + j[:, 1]) * n3[2] + j[:, 2])[ok], c[ok])
        G = G.reshape(1, 1, *N3.tolist()); k = torch.exp(-.5 * (torch.arange(-3, 4, device=D).float() / 1.25) ** 2); k = k / k.sum()
        for ax in range(3): sh = [1, 1, 1, 1, 1]; sh[2 + ax] = 7; pd = [0, 0, 0]; pd[ax] = 3; G = torch.nn.functional.conv3d(G, k.reshape(sh), padding=pd)
        out[f] = (G[0, 0] * 1.0).half().cpu().numpy()
    os.makedirs(H + "tmp/bd", exist_ok=True); mx = max(float(v.max()) for v in out.values()); np.save(H + "tmp/bd_end.npy", X.cpu().numpy()); G_ = lambda f: [round(float(np.percentile((out[f].astype(np.float32).sum(1) * VOX)[out[f].astype(np.float32).sum(1) > 1], p)), 2) for p in (50, 90, 99)]; [print("depth through the cloud (50, 90, 99 %)", f / 60, G_(f)) for f in (2736, 2766, 2862, 2880, 2910, 2958, 2982, 3000, 3024)]; print("frames", len(out), "highest density", mx, "at 47.9 s", float(out[2874].max()), "at 50.4", float(out[3024].max()))
    for f, v in out.items(): np.save(H + f"tmp/bd/{f}.npy", v)
def vdb():
    import openvdb; os.makedirs(H + "smoke_next", exist_ok=True); tot = 0
    for f in range(F0, F1):
        v = np.load(H + f"tmp/bd/{f}.npy").astype(np.float32); v[v < .012] = 0; g = openvdb.FloatGrid(0.0); g.copyFromArray(v, tolerance=0.0); g.name = "density"; g.gridClass = openvdb.GridClass.FOG_VOLUME; g.saveFloatAsHalf = True; tr = openvdb.createLinearTransform(VOX); tr.postTranslate(tuple(map(float, LO))); g.transform = tr; p = H + f"smoke_next/b_{f:04d}.vdb"; openvdb.write(p, g); tot += os.path.getsize(p)
    print("files", F1 - F0, round(tot / 1e6), "MB")
if __name__ == "__main__": (vdb if "vdb" in sys.argv else sim)()
