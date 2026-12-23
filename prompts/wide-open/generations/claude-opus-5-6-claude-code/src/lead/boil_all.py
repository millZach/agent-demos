"""boil_all.py FOLDER A B [JOBS]     Where does a surface boil: a pattern that is a different one in every picture instead of moving on? The picture in 16 x 9 fields (at 1280 wide); of every field the middle is searched in the next picture, up to 60 points away. The same field is also searched in the picture 9 later, where a boiling pattern is just as strange as in the next one: that is the luck of small fields. Boiling = there is a pattern (strength above 1.0 of 255), the next picture fits it badly (under .75) and hardly better than the one 9 later (less than .15 better), in 6 pictures running. Writes logs/boil_A_B.npz and prints the stretches."""
import sys, os, cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
cv2.setNumThreads(1); D, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); J = int(sys.argv[4]) if len(sys.argv) > 4 else 12; W, H, C, T, R = 1280, 720, 80, 56, 60


def get(f):
    p = f"{D}/{f:04d}.png"; p = p if os.path.exists(p) else p[:-3] + "jpg"
    if not os.path.exists(p): return None
    m = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
    if m is None: return None
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32); return cv2.GaussianBlur(m, (0, 0), 1.3) - cv2.GaussianBlur(m, (0, 0), 12)


def part(r):
    out = []; K = {}
    def pic(f):
        if f not in K: K[f] = get(f)
        return K[f]
    for f in r[:-1]:
        for k in [k for k in K if k < f]: del K[k]
        p, q, z = pic(f), pic(f + 1), pic(f + 9) if f + 9 <= r[-1] + 9 else None; S, V, M = (np.full((9, 16), np.nan, np.float32) for _ in range(3))
        if p is not None and q is not None and z is not None:
            Q, Z = (cv2.copyMakeBorder(i, R, R, R, R, cv2.BORDER_CONSTANT, value=0) for i in (q, z))
            for y in range(9):
                for x in range(16):
                    x0, y0 = x * C + (C - T) // 2, y * C + (C - T) // 2; t = p[y0:y0 + T, x0:x0 + T]; S[y, x] = s = t.std()
                    if s < .8: continue
                    v = cv2.minMaxLoc(cv2.matchTemplate(Q[y0:y0 + T + 2 * R, x0:x0 + T + 2 * R], t, cv2.TM_CCOEFF_NORMED))[1]; V[y, x] = v
                    if v < .75: M[y, x] = cv2.minMaxLoc(cv2.matchTemplate(Z[y0:y0 + T + 2 * R, x0:x0 + T + 2 * R], t, cv2.TM_CCOEFF_NORMED))[1]
        out.append((f, S, V, M))
    return out


if __name__ == "__main__":
    n = 40; L = [list(range(a, min(a + n, B) + 1)) for a in range(A, B, n)]
    with ProcessPoolExecutor(J) as ex: Z = [z for o in ex.map(part, L) for z in o]
    F = np.array([z[0] for z in Z]); S, V, M = (np.stack([z[i] for z in Z]) for i in (1, 2, 3)); np.savez_compressed(f"logs/boil_{A}_{B}.npz", F=F, S=S, V=V, M=M); bad = (S > 1.0) & (V < .75) & (V - M < .15); run = np.zeros_like(bad)
    for i in range(len(F) - 5):
        k = bad[i:i + 6].all(0)
        if k.any(): run[i:i + 6] |= k
    n = run.sum((1, 2)); i = 0; print(f"{int(np.isfinite(S[:, 0, 0]).sum())} steps looked at, {int((n > 0).sum())} with boiling fields")
    while i < len(F):
        if n[i] == 0: i += 1; continue
        j = i
        while j + 1 < len(F) and n[j + 1:j + 4].any(): j += 1
        c = run[i:j + 1].sum(0); y, x = np.unravel_index(c.argmax(), c.shape); q = run[i:j + 1]; print(f"{F[i]:5d} to {F[j] + 1:5d} = {F[i] / 60:6.2f} s: up to {n[i:j + 1].max():3d} of 144 fields, most at {(x + .5) / 16:.2f}, {(y + .5) / 9:.2f} ({c.max()} steps), strength {np.median(S[i:j + 1][q]):.1f}, fit {np.median(V[i:j + 1][q]):.2f}, 9 later {np.median(M[i:j + 1][q]):.2f}"); i = j + 1
