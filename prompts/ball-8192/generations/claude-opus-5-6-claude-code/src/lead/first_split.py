"""first_split.py <data set> ... : the very first doubling (3.50 to 3.76 s) without the hop. In the simulation both halves of the first ball jumped 23 mm up between spike and finger; the camera is 6 cm away, so the ball left the picture and came back as two (found by Astra 6.3, 2026-12-23).
Now the lower half stays on the glass, the upper one grows out of it straight up and then rolls down in front, onto the simulated way (picture 226 on is untouched). Changes only the balls of pictures 211 to 225; originals stay as balls/<n>_hop.npy. Prints distances and the largest steps."""
import sys, os, numpy as np
C = '/root/work/ball/cache/'; A, B = 211, 225; R = .006
sm = lambda x: (lambda y: y * y * (3 - 2 * y))(min(1., max(0., x)))
def slerp(a, b, w):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); c = float(a @ b); b, c = (-b, -c) if c < 0 else (b, c); t = np.arccos(min(1., c))
    return a if t < 1e-6 else (np.sin((1 - w) * t) * a + np.sin(w * t) * b) / np.sin(t)
for run in sys.argv[1:]:
    D = C + run + '/balls/'; src = lambda f: D + (f'{f:05d}_hop.npy' if os.path.exists(D + f'{f:05d}_hop.npy') else f'{f:05d}.npy'); S = {f: np.load(src(f)) for f in range(A - 2, B + 3)}
    P = lambda t, i: S[int(t)][i, int(round((t % 1) * 4)) * 8:][:3].astype(float); Q = lambda t, i: S[int(t)][i, int(round((t % 1) * 4)) * 8 + 3:][:4].astype(float)
    b0, e0 = P(212.0, 0), P(225.5, 0); b0[2] = e0[2]; q0a, q0b, q1a, q1b = Q(212.0, 0), Q(225.5, 0), Q(210.0, 1), Q(225.5, 1); dend = P(221.5, 1) - P(221.5, 0); dend /= np.linalg.norm(dend); new = {}
    def place(t):
        p0 = P(t, 0) if t < 212 else b0 + (e0 - b0) * sm((t - 212) / 13.5); L = np.linalg.norm(P(t, 1) - P(t, 0)); u = sm((t - 218) / 3.5); d = np.array([0, 0, 1.]) * (1 - u) + dend * u
        return p0, p0 + d / np.linalg.norm(d) * min(L, 2 * R)
    off = place(221.5)[1] - P(221.5, 1)
    for f in range(A, B + 1):
        d = S[f].copy()
        for k in range(3):
            t = f + k * .25; p0, p1 = place(t)
            if t > 221.5:
                p1 = P(t, 1) + off * (1 - sm((t - 221.5) / 4.)); g = p1 - p0; l = np.linalg.norm(g); p1 = p0 + g / l * max(l, 2 * R)
            w = sm((t - 218.) / 7.5); d[0, k * 8:k * 8 + 3] = p0; d[1, k * 8:k * 8 + 3] = p1; d[0, k * 8 + 3:k * 8 + 7] = slerp(q0a, q0b, w) if t >= 212 else Q(t, 0); d[1, k * 8 + 3:k * 8 + 7] = slerp(q1a, q1b, w)
        new[f] = d
    for f, d in new.items():
        q = D + f'{f:05d}.npy'
        if not os.path.exists(D + f'{f:05d}_hop.npy'): os.link(q, D + f'{f:05d}_hop.npy')
        np.save(D + 'tmp_split.npy', d); os.replace(D + 'tmp_split.npy', q)                     # never write into the old file: other data sets share it
    T = [f + k * .25 for f in range(A - 1, B + 2) for k in range(3)]; N = {f: np.load(D + f'{f:05d}.npy') for f in range(A - 1, B + 2)}; g = lambda t, i: N[int(t)][i, int(round((t % 1) * 4)) * 8:][:3].astype(float) * 1000
    print(run, 'pictures', A, 'to', B, '| least distance of the two when closed %.2f mm' % min(np.linalg.norm(g(t, 0) - g(t, 1)) for t in T if t > 221.5), '| highest %.1f mm above the glass' % (max(g(t, 1)[2] for t in T) - e0[2] * 1000))
    for i in (0, 1): print('  ball', i, ' '.join('%d(%.1f %.1f %.1f)' % (t, *g(t, i)) for t in T if t % 1 == 0), '| largest step in a quarter picture %.2f mm' % max(np.linalg.norm(g(b, i) - g(a, i)) for a, b in zip(T, T[1:]) if b - a < .3))
