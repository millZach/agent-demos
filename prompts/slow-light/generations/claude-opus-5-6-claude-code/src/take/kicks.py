"""How hard does the ground knock at our eye?  Movement on the picture (2560 wide) of a stone that stands still 3 m ahead on the ground, picture by picture at 60 and 30 a second, for several shapes of the runner's footfalls.
  python take/kicks.py [picture.png]"""
import importlib.util as U, math, pathlib, sys
import numpy as np
H = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "src")]; SRC = (H / "path.py").read_text(encoding="utf-8"); OLD = "ring(t0, 7.5 + 1.5 * math.sin(i * 1.7), .30, .008)"
def load(new=None):
    import types; m = types.ModuleType("path_try"); m.__file__ = str(H / "path.py"); s = SRC if new is None else SRC.replace(NOW, new); s = s[:s.index("# ------------------------------------------------------------------ the body under the eyes")]; exec(compile(s, "path_try", "exec"), m.__dict__); return m
NOW = SRC[SRC.index("JOLT += "):].split(" * ", 3)[-1].split("          #")[0]; NOW = NOW[NOW.index("2.0 * ring(") if "2.0 * ring(" in NOW else NOW.index("ring("):]
def shift(m, fps, a=12.4, b=15.9, P=None):
    t = np.arange(a, b, 1 / fps); e = np.stack([np.interp(t, m.T, q) for q in (m.X, m.Y, m.Z)], 1); y, d, r = (np.radians(np.interp(t, m.T, q)) for q in (m.yaw, m.tilt, m.roll)); f = np.stack([np.sin(y) * np.cos(d), np.cos(y) * np.cos(d), -np.sin(d)], 1); s = np.stack([np.cos(y), -np.sin(y), 0 * y], 1); u = np.cross(s, f); s, u = s * np.cos(r)[:, None] - u * np.sin(r)[:, None], u * np.cos(r)[:, None] + s * np.sin(r)[:, None]
    P = np.array([.1, 21.3, -6.0]) if P is None else P; v = P - e; z = (v * f).sum(1); return t, np.stack([(v * s).sum(1) / z, -(v * u).sum(1) / z], 1) * 1280
def kick(p): return np.linalg.norm(p[2:] - 2 * p[1:-1] + p[:-2], axis=1)
if __name__ == "__main__":
    tries = {"now": None, "soft": "ring(t0, 3.6 + .7 * math.sin(i * 1.7), .55, .09)", "soft, 1.7 times": "1.7 * ring(t0, 3.6 + .7 * math.sin(i * 1.7), .55, .09)", "softer, 2 times": "2.0 * ring(t0, 3.0 + .5 * math.sin(i * 1.7), .60, .13)", "none": "0 * ring(t0, 3.6, .55, .09)"}; C = {}
    for n, q in tries.items():
        m = load(q); C[n] = {fps: shift(m, fps) for fps in (60, 30)}; j = np.interp(C[n][60][0], m.T, m.JOLT); k, k3 = kick(C[n][60][1]), kick(C[n][30][1]); w = np.argsort(-k)[:1]; l = np.linalg.norm(np.diff(C[n][60][1], 3, axis=0), axis=1); print(f"{n:16s} teeth at 60 (third difference): most {l.max():.2f}, 95 of 100 under {np.percentile(l, 95):.2f}; jolt {j.min():5.2f} to {j.max():4.2f}; kick at 60: most {k.max():.2f} points at {C[n][60][0][w[0] + 1]:.2f} s, 95 of 100 under {np.percentile(k, 95):.2f}; at 30: most {k3.max():.2f}")
    if len(sys.argv) > 1:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        f, x = plt.subplots(len(C), 1, figsize=(17, 3.0 * len(C)), sharex=True); base = C["none"][60][1]
        for a, (n, q) in zip(x, C.items()): t, p = q[60]; a.plot(t, (p - base)[:, 1], ".-", lw=1, ms=4); a.set_ylabel("points down, 2560 wide"); a.set_title(n, loc="left"); a.set_ylim(-9, 13); a.grid(alpha=.3)
        plt.tight_layout(); plt.savefig(sys.argv[1], dpi=80); print(sys.argv[1])
