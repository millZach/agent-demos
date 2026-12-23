"""Numbers only: our eyes against the room's (src/eyes.py) before the join, and against an older sppath.py after it.   python space/check_join.py [OLD_SPPATH.py]"""
import sys, math, importlib.util, numpy as np
sys.path[:0] = ["src", "space"]
import eyes, sppath as P
deg = lambda a, b: math.degrees(2 * math.asin(min(1, np.linalg.norm(a - b) / math.sqrt(8))))
for t in (28.6, 28.8, 28.9, 28.95, 29.0, 29.05, 29.1, 29.2):
    a, b = eyes.eye(t), P.eye(t); d = np.array(a["m"], float); m = b["m"].copy(); m[:3, 3] += P.O; print(f"{t} room: {np.abs(d[:3, 3] - m[:3, 3]).max():.5f} m, {deg(d[:3, :3], m[:3, :3]):.4f} degrees, lens {a['hfov'] - b['hfov']:.4f}, focus {a['focus']:.1f} {b['focus']:.1f}")
F = np.arange(1700, 1935); A = [P.eye(f / 60)["m"][:3, :3] for f in F]; w = np.array([deg(A[i], A[i + 1]) * 60 for i in range(len(A) - 1)]); acc = np.abs(np.diff(w)) * 60; k = np.convolve(acc, np.ones(6) / 6, "same"); print(f"gaze: fastest {w.max():.1f} degrees a second at {F[w.argmax()]}, hardest {k.max():.0f} at {F[k.argmax()]}, {P.DOWN_RATE:.2f}")
if len(sys.argv) > 1:
    s = importlib.util.spec_from_file_location("oldpath", sys.argv[1]); Q = importlib.util.module_from_spec(s); s.loader.exec_module(Q)
    for f in (1860, 1880, 1900, 1905, 1910, 1915, 1920, 1930, 2000, 2100, 2241): a, b = P.eye(f / 60), Q.eye(f / 60); print(f, f"old: {np.abs(a['pos'] - b['pos']).max():.6f} m, {deg(a['m'][:3, :3], b['m'][:3, :3]):.6f} degrees")
