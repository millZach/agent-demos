"""How far the phone look reaches past the wider render, in pixels of the output, for every 10th frame. python src/edge_check.py [size]"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post, camera as C, terrain
W, H = 1280, 720; w2, h2 = int(round(W * post.OVER / 2)) * 2, int(round(H * post.OVER / 2)) * 2; cam = dict(np.load(C.CACHE + "camera.npz")); worst = []
for f in range(0, 1440, 10):
    X, Y = post.grid(cam, f, W, H, w2, h2); worst.append((max(-X.min(), X.max() - w2 + 1, -Y.min(), Y.max() - h2 + 1), f, X.min(), w2 - 1 - X.max(), Y.min(), h2 - 1 - Y.max()))
worst.sort(reverse=True); print("w2 h2", w2, h2); [print("frame %d: over by %.1f px; margins left %.1f right %.1f top %.1f bottom %.1f" % (f, a, *r)) for a, f, *r in worst[:8]]
print([q for q in worst if q[1] in (60, 70)])
print("ground height at y =", [(y, round(float(terrain.height(-0.3, y)), 2)) for y in (-6, -4, -3, -2, -1, 0, 1, 2, 4)])
