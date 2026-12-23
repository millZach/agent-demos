"""Is the way of our eyes from the vine to the petal one calm movement? Laptop, no Blender: python worlds/smooth_eyes.py [first last]. In the flower's axes and in the pace of the film: speed (m/s of `worlds`), turning (degrees/s), and how hard both change."""
import math, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/src", H + "/worlds", H + "/time"]
import cuts; cuts.stub()
import numpy as np, bloom as B, tm_path, film, drawcam
lo, hi = (int(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (2376, 2626)
F0 = [F for F in range(2400, 3400) if lo <= film.old(F) - 140 <= hi]; own = np.array([film.old(F) - 140 for F in F0]); P, V, U, bud = [], [], [], []
for f in own:
    t = f / 60; g, hf = drawcam.cam(t); P.append(g[:3, 3]); V.append(g[:3, 1]); U.append(hf); q = np.array([0, -.72 * (1 if f < 2434 else 1), 0]) - g[:3, 3]; q = q @ g[:3, :3]; bud.append((q[0] / q[1] / math.tan(math.radians(hf / 2)), q[2] / q[1] / math.tan(math.radians(hf / 2)) * 16 / 9))
P, V = np.array(P), np.array(V); v = np.gradient(P, axis=0) * 60; sp = np.linalg.norm(v, axis=1); ac = np.linalg.norm(np.gradient(v, axis=0) * 60, axis=1); w = np.gradient(V, axis=0) * 60; tu = np.degrees(np.linalg.norm(w, axis=1)); ta = np.degrees(np.linalg.norm(np.gradient(w, axis=0) * 60, axis=1))
print("film s   own    speed  change  turning  change   bud's middle in the picture (-1..1)")
for i in range(0, len(own), 12): print(f"{F0[i] / 60:6.2f} {own[i]:7.1f} {sp[i]:6.2f} {ac[i]:6.1f} {tu[i]:7.1f} {ta[i]:7.0f}   {bud[i][0]:5.2f} {bud[i][1]:5.2f}")
print(f"hardest: speed {sp.max():.2f} at {own[sp.argmax()]:.0f}, change {ac[2:-2].max():.1f} at {own[2 + ac[2:-2].argmax()]:.0f}, turning {tu.max():.1f} at {own[tu.argmax()]:.0f}, change {ta[2:-2].max():.0f} at {own[2 + ta[2:-2].argmax()]:.0f}")
