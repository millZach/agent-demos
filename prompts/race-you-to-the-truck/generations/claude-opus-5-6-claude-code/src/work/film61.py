"""film61.py OUT N0 N1 [K N]: the film without muzzle and grain at 60 pictures a second (raw/OUT/%04d.jpg by 60ths of a second), from the approved pictures v20_h (even steps), the missing steps m48o / m48u (odd ones, u = with truck) and, from film picture 957 on, the 24 a second of the ending.
A picture whose moment exists is copied, all others are made by in61.Mid from the two nearest ones."""
import sys, os, time, shutil, numpy as np, cv2, torch
from concurrent.futures import ThreadPoolExecutor
A = sys.argv[:]; import in61 as I
R = "/root/collie/raw/"; OUT, N0, N1 = A[1], int(A[2]), int(A[3]); KK, NN = (int(A[4]), int(A[5])) if len(A) > 5 else (0, 1); os.makedirs(R + OUT, exist_ok=True); END = 1914; LAST = 2158
def path(k):
    if k % 2 == 0: return R + "v20_h/%04d.jpg" % (k // 2)
    u = R + "m48u/%04d.jpg" % k; return u if os.path.exists(u) else R + "m48o/%04d.jpg" % k
def pair(s):
    if s >= LAST: return LAST, LAST
    if s < END: k = int(np.floor(s + 1e-9)); return k, k + 1
    k = 2 * int(np.floor(s / 2 + 1e-9)); return k, k + 2
if __name__ == "__main__":
    m = I.Mid(os.environ.get("NET", "rife_v4.26"), True); w = ThreadPoolExecutor(6); C_ = {}; J = []; t0 = time.time(); c = 0; per = (N1 - N0 + NN) // NN
    def get(k):
        if k not in C_: x = cv2.imread(path(k)); assert x is not None, path(k); C_[k] = torch.from_numpy(x[..., ::-1].copy()).to("cuda").permute(2, 0, 1)[None].float() / 255
        for z in [z for z in C_ if z < k - 4]: del C_[z]
        return C_[k]
    for n in range(N0 + KK * per, min(N1, N0 + (KK + 1) * per - 1) + 1):
        o = R + OUT + "/%04d.jpg" % n; s = .8 * n; a, b = pair(s)
        if os.path.exists(o): continue
        if a == b or abs(s - a) < 1e-6: J.append(w.submit(shutil.copyfile, path(a), o)); continue
        p, _ = m(get(a), get(b), a, b, s); J.append(w.submit(cv2.imwrite, o, I.im(p), [1, 98])); c += 1
        if len(J) > 60: J.pop(0).result()
    [j.result() for j in J]; print(OUT, "made", c, "in %.0f s" % (time.time() - t0), flush=True)
