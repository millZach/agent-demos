"""real dog movement for the film (recordings: AI4Animation SIGGRAPH 2018, CC BY-NC 4.0): one clean gallop stride as a loop and one leap, in the dog's own frame
(x right, y forward, z up, metres, ground = 0, origin under the hips).   python gait.py -> work/gait.npz"""
import numpy as np, bvh
def frame(P, a, b):
    d = P[b, 0] - P[a, 0]; d[1] = 0; d /= np.linalg.norm(d); r = np.array([-d[2], 0, d[0]]); g = np.percentile(P[max(0, a - 40):b + 40, :, 1].min(1), 8); return d, r, g
def local(P, d, r, g, c):
    """joints as (right, forward, up); c = forward position of the origin for every picture"""
    return np.stack([P @ r, P @ d - c[:, None], P[..., 1] - g], -1)
# ---- gallop: two strides of 24 pictures, laid over each other so that the loop closes
J, par, P, R, dt = bvh.fk("D1_010_KAN01_004.bvh"); T = 24; a = 17; d, r, g = frame(P, 14, 66); I = np.arange(len(P)); s = P[:, 0] @ d; w = I[8:74]; c = np.polyval(np.polyfit(w, s[w], 2), I); v = np.polyval(np.polyder(np.polyfit(w, s[w], 2)), 40) / dt
Q = local(P, d, r, g, c); side = np.polyval(np.polyfit(w, Q[w, 0, 0], 2), I); Q[..., 0] -= side[:, None]; K = 96
def at(p): i = np.clip(int(np.floor(p)), 0, len(Q) - 2); f = p - i; return Q[i] * (1 - f) + Q[i + 1] * f
cyc = np.stack([(q / K) * at(a + T * q / K) + (1 - q / K) * at(a + T + T * q / K) for q in range(K)])
F = np.fft.rfft(cyc, axis=0); F[9:] = 0; cyc = np.fft.irfft(F, K, axis=0); j = {n: i for i, n in enumerate(J)}
for k in range(cyc.shape[1]): pass
mid = cyc[:, [j["Hips"], j["Spine1"], j["Neck"]], 0].mean(); cyc[..., 0] -= mid
# ---- leap
JJ, pp, P2, R2, d2 = bvh.fk("D1_057_KAN01_001.bvh"); A, B = 976, 1044; d, r, g = frame(P2, 984, 1036); I2 = np.arange(A, B + 1); s2 = P2[:, 0] @ d; c2 = np.interp(np.arange(len(P2)), [A - 1, B + 1], [s2[A - 1], s2[B + 1]]); L = local(P2, d, r, g, 0 * c2)[A:B + 1]; hip0 = s2[A]; L[..., 1] -= hip0; L[..., 0] -= np.polyval(np.polyfit(I2, L[:, 0, 0], 1), I2)[:, None]
np.savez("gait.npz", J=np.array(J), par=np.array(par), gal=cyc, leap=L, leap0=A, dt=dt, v=v)
if __name__ == "__main__":
    np.set_printoptions(precision=2, suppress=True, linewidth=200); print("speed %.2f m/s, stride %.2f m" % (v, v * T * dt), J)
    f = cyc[:, j["Head_end"]] - cyc[:, j["Head"]]; f /= np.linalg.norm(f, axis=1, keepdims=True); eye = cyc[:, j["Head"]] + .45 * (cyc[:, j["Head_end"]] - cyc[:, j["Head"]]) + [0, 0, .045]; hp = np.degrees(np.arcsin(f[:, 2]))
    print("eye fwd ", eye[::6, 1]); print("eye up  ", eye[::6, 2]); print("eye side", eye[::6, 0]); print("head pit", hp[::6]); print("hips up ", cyc[::6, 0, 2])
    for n in ("LeftHand_end", "RightHand_end", "LeftFoot_end", "RightFoot_end", "LeftFoot", "RightFoot"): print("%-14s up " % n, cyc[::6, j[n], 2]); print("%-14s fwd" % "", cyc[::6, j[n], 1])
    print("leap", L.shape); 
    for k in range(0, len(L), 6):
        q = L[k]; f = q[j["Head_end"]] - q[j["Head"]]; f /= np.linalg.norm(f); print(A + k, "hips %.2f %.2f neck %.2f %.2f head %.2f %.2f pitch %+.0f | front paws fwd/up from the neck %+.2f/%+.2f %+.2f/%+.2f | hind from the hips %+.2f/%+.2f %+.2f/%+.2f" % (q[0, 1], q[0, 2], q[j["Neck"], 1], q[j["Neck"], 2], q[j["Head"], 1], q[j["Head"], 2], np.degrees(np.arcsin(f[2])), *[x for n in ("LeftHand_end", "RightHand_end") for x in (q[j[n]] - q[j["Neck"]])[1:]], *[x for n in ("LeftFoot_end", "RightFoot_end") for x in (q[j[n]] - q[0])[1:]]), "lowest foot %.2f" % min(q[j[n], 2] for n in ("LeftHand_end", "RightHand_end", "LeftFoot_end", "RightFoot_end")))
