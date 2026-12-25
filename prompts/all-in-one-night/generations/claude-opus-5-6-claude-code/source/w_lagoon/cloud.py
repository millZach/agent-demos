"""tall morning cumulus as one density file: heaps of balls on balls. clouds.vdb, metres. The fine edge comes from noise in the material"""
import sys, time; sys.path.insert(0, "/root/work/christmas/w_lagoon"); from geo import *; import openvdb as vdb
r = np.random.default_rng(41); h = 22.0; X0 = np.array([-5200., 14200., 500.]); N_ = np.array([500, 175, 175]); D = np.full(N_, 400.0, np.float32); ax = [X0[i] + h * np.arange(N_[i]) for i in range(3)]; T0 = time.time()
def put(c, q):
    m = 150; a = np.maximum(((c - q - m - X0) / h).astype(int), 0); b = np.minimum(((c + q + m - X0) / h).astype(int) + 2, N_)
    if (b <= a).any(): return
    s_ = tuple(slice(i, j) for i, j in zip(a, b)); g = np.sqrt((ax[0][s_[0]][:, None, None] - c[0]) ** 2 + (ax[1][s_[1]][None, :, None] - c[1]) ** 2 + (ax[2][s_[2]][None, None] - c[2]) ** 2) - q; k = 22.0; d = D[s_]; u = np.clip(.5 + .5 * (d - g) / k, 0, 1); D[s_] = d * (1 - u) + g * u - k * u * (1 - u)
def heap(cx, cy, base, w, H, n, lean=0.0):
    """n turrets side by side, each a stack of balls with smaller balls and again smaller ones on its skin"""
    for i in range(n):
        u = 0 if i == 0 else r.uniform(.25, 1.0); a = r.uniform(0, 2 * pi); fx, fy = cx + np.cos(a) * u * w, cy + np.sin(a) * u * w * .6; Ht = H * (1 - .72 * u ** 1.1) * r.uniform(.8, 1.05); q0 = w * r.uniform(.30, .42) * (1 - .25 * u); z = 0.0; k = 0
        while z < Ht:
            t = z / Ht; q = q0 * (1.05 - .42 * t) * r.uniform(.85, 1.15); q = max(q, 90); c = np.array([fx + lean * z + r.normal() * q * .28, fy + r.normal() * q * .2, base + z + q * .5]); put(c, q); z += q * .62
            for _ in range(9):
                v = r.normal(size=3); v[1] = -abs(v[1]) if r.random() < .75 else v[1]; v[2] += .35; v /= np.linalg.norm(v); q2 = q * r.uniform(.28, .50); c2 = c + v * q * .95; put(c2, q2)
                for _ in range(4): v2 = r.normal(size=3) + v * .9; v2 /= np.linalg.norm(v2); put(c2 + v2 * q2 * .95, q2 * r.uniform(.30, .48))
heap(-2300, 16000, 880, 900, 2500, 9, .10); heap(-3700, 15800, 850, 900, 1500, 7, .05); heap(-1050, 16400, 900, 620, 1150, 6, .10); heap(-150, 16600, 900, 480, 560, 5, .1); heap(780, 16900, 900, 400, 330, 4); heap(4650, 16500, 920, 760, 1500, 6, -.06); heap(3350, 17100, 900, 430, 480, 4); print("heaps", round(time.time() - T0, 1))
zz = ax[2][None, None]; bn = np.array([[noise(x / 420, y / 420, 3) for y in ax[1]] for x in ax[0]])[..., None] * 90; D = np.maximum(D, (930 + bn - zz) * .9); A = np.clip(.5 - D / 220.0, 0, 1).astype(np.float32); A[A < .02] = 0
g = vdb.FloatGrid(); g.copyFromArray(A); g.name = "density"; t = vdb.createLinearTransform(voxelSize=h); t.postTranslate(tuple(map(float, X0))); g.transform = t; g.gridClass = vdb.GridClass.FOG_VOLUME; vdb.write("clouds_new.vdb", grids=[g]); os.replace("clouds_new.vdb", "/root/work/christmas/w_lagoon/clouds.vdb"); print("voxels", g.activeVoxelCount(), round(time.time() - T0, 1))
