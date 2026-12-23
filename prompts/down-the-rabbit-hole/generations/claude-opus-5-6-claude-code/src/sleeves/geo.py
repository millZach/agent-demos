"""One finished sleeve (cloth, cuff, button, arm inside) as a mesh whose vertex count never changes."""
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shape as S
C = os.environ.get('SLV_C', '/root/work/alice/cache/sleeves/')
AS = np.linspace(.140, S.LF + S.LU + .02, 15); NA = 24
CAP = [(.004, .0446, 1.), (.011, .0452, .8), (.020, .0450, .5), (.030, .0425, .25), (.039, .0370, .1), (.046, .0270, 0), (.0495, .0140, 0), (.0505, .0020, 0)]      # beyond the armhole: distance, radius, how much of the gathers is left


class Sleeve:
    def __init__(self, act, side, raw=None):
        m = np.load((raw[:-4] if raw else C + '%s_%s' % (act, side)) + '_meta.npz'); self.m = {k: m[k] for k in m.files}; m = self.m; self.side = side; nv = int(m['NV']); self.nc = nv * S.NU; self.N = int(m['N']); self.skip = int(m['skip'])
        s0 = m['arm'][:, 0]; k = np.clip(np.searchsorted(s0, m['rs'], 'right') - 1, 0, len(s0) - 2); u = np.clip((m['rs'] - s0[k]) / (s0[k + 1] - s0[k]), 0, 1); self.rk = k; self.ru = u[:, None]; self.rw = (1 - S.sm(m['rs'], .045, .10))[:, None, None]
        self.x = np.memmap(raw or C + '%s_%s.f32' % (act, side), 'f4', 'r'); self.x = self.x[:len(self.x) // (self.nc * 3) * self.nc * 3].reshape(-1, self.nc, 3)
        cv, cq, cu, cm = S.cuffmesh(1 if side == 'R' else 2, m['pb']); bv, bq, bu = S.button(); self.cv = np.vstack([cv, bv])
        if act == 'take_jar':                                  # the wrists bend hardest here: the edge of the cuff opens by 1.1 mm so that 2 mm stay free all round
            r = np.hypot(cv[:, 0] - S.CX, cv[:, 2]); k = 1 + .0011 * (1 - S.sm(-cv[:, 1], .007, .020)) / r; cv = cv.copy(); cv[:, 0] = S.CX + (cv[:, 0] - S.CX) * k; cv[:, 2] *= k; self.cv = np.vstack([cv, bv])
        fs = S.grid_faces(nv); i = np.tile(np.arange(S.NU), nv - 1); j = np.repeat(np.arange(nv - 1), S.NU); sl = np.r_[0, np.cumsum(m['hv'])]
        def uv(a, b): return np.stack([(a / S.NU - .5) * m['cu'][b], sl[b]], -1)
        def st(a, b): return np.stack([np.minimum(a, S.NU - a) / S.NU * m['cu'][b], sl[b]], -1)
        quad = lambda g: np.stack([g(i, j), g(i, j + 1), g(i + 1, j + 1), g(i + 1, j)], 1); us, ss = quad(uv), quad(st)
        g = np.arange(len(AS) * NA).reshape(-1, NA); q = np.roll(g, -1, 1); fa = np.stack([g[:-1], g[1:], q[1:], q[:-1]], -1).reshape(-1, 4)
        o1 = self.nc; o2 = o1 + len(cv); o3 = o2 + len(bv); o4 = o3 + len(AS) * NA; gc = np.vstack([np.arange(self.nc - S.NU, self.nc), o4 + np.arange(len(CAP) * S.NU).reshape(-1, S.NU)]); jc = np.roll(gc, -1, 1); fc = np.stack([gc[:-1], gc[1:], jc[1:], jc[:-1]], -1).reshape(-1, 4); ci = np.tile(np.arange(S.NU), len(CAP)); cj = np.repeat(np.arange(len(CAP)), S.NU); cs = np.r_[0, [c[0] for c in CAP]] + sl[-1]
        uc = np.stack([np.stack([((ci + p) / S.NU - .5) * m['cu'][-1], cs[cj + r]], -1) for p, r in ((0, 0), (0, 1), (1, 1), (1, 0))], 1)
        self.F = np.vstack([fs, cq + o1, bq + o2, fa + o3, fc]); self.uv = np.concatenate([us, cu, bu, np.zeros((len(fa), 4, 2)), uc]); self.st = np.concatenate([ss, cu, bu + 1, np.zeros((len(fa), 4, 2)), np.abs(uc) + .02])
        self.mi = np.r_[np.zeros(len(fs), int), np.where(cm == 1, 2, 1), np.ones(len(bq), int), np.full(len(fa), 3), np.where(cj < 4, 0, 4)]; self.nv = o4 + len(CAP) * S.NU
        if side == 'L': self.F = self.F[:, ::-1]; self.uv = self.uv[:, ::-1]; self.st = self.st[:, ::-1]
        t = np.arange(NA) / NA * 2 * np.pi; self.e = np.stack([np.sin(t), np.cos(t)], -1)

    def cloth(self, f):
        """f = 1..N, in the time of the clip; a loop is closed by melting the last frames into those that led up to frame 1"""
        # smoothed over a few frames as seen from the arm (near the wrist as seen from the cuff), so that the cloth never lags behind a fast arm
        a = self.skip + f - 1; k = np.exp(-.5 * (np.arange(-4, 5) / 1.6) ** 2); k /= k.sum(); n = len(self.x) - 1; cen = lambda b: self.m['st'][b, self.rk, 0] * (1 - self.ru) + self.m['st'][b, self.rk + 1, 0] * self.ru
        def g(b):
            A = B = 0.; i = min(max(b, 0), n)
            for d, w in zip(range(-4, 5), k): j = min(max(b + d, 0), n); q = self.x[j].reshape(-1, S.NU, 3) - cen(j)[:, None]; A = A + w * q; B = B + w * (q @ self.m['cuff'][j, :3, :3])
            return (cen(i)[:, None] + A * (1 - self.rw) + (B @ self.m['cuff'][i, :3, :3].T) * self.rw).reshape(-1, 3)
        x = g(a)
        if self.m['loop']:
            KB = 60; w = float(S.sm((f - (self.N - KB)) / KB)); x = x if w == 0 else x * (1 - w) + g(a - self.N) * w
        y = x.reshape(-1, S.NU, 3).copy(); a = S.PB; b = -S.PT; q = y.copy()          # one light smoothing takes the grid out of sharp folds
        y[a:b] = .52 * q[a:b] + .12 * (q[a - 1:b - 1] + (q[a + 1:b + 1] if b + 1 < 0 else q[a + 1:]) + np.roll(q, 1, 1)[a:b] + np.roll(q, -1, 1)[a:b]); return y.reshape(-1, 3)

    def verts(self, f):
        a = min(self.skip + f - 1, int(self.m['F']) - 1); M = self.m['cuff'][a]; c = self.cv @ M[:3, :3].T + M[:3, 3]; st = self.m['st'][a]; s0 = self.m['arm'][:, 0]; R = []
        for s in AS:
            k = min(max(np.searchsorted(s0, s, 'right') - 1, 0), len(s0) - 2); u = (s - s0[k]) / (s0[k + 1] - s0[k]); q = st[k] * (1 - u) + st[k + 1] * u; r = (self.m['arm'][k, 1:3] * (1 - u) + self.m['arm'][k + 1, 1:3] * u) * (.80 - .22 * np.exp(-((s - S.LF) / .045) ** 2))
            R.append(q[0] + self.e[:, :1] * r[0] * q[1] + self.e[:, 1:] * r[1] * q[3])
        Q = self.m['top'][a]; T = S.TH; go = S.SHOUL['in'] - Q[:3, 3]          # always reaches the armhole of the dress, also when she stretches and the shoulder comes forward
        for y, r, g in CAP: q = r + g * self.m['pt']; R.append(np.stack([q * np.sin(T), np.zeros(S.NU), q * np.cos(T)], -1) @ Q[:3, :3].T + Q[:3, 3] + go * (y / .0505))
        v = np.vstack([self.cloth(f), c, *R]); return v if self.side == 'R' else v * [-1, 1, 1]
