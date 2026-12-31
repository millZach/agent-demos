"""Speed of the camera and how near it comes to houses, trees and the silk (no card).  python src/v_cam.py [film]"""
import sys, numpy as np
from scipy.spatial import cKDTree
from layout import *
q = np.load(f'{DATA}/village_meshes.npz'); V = np.concatenate([q[k][q[k.replace('_v', '_f')]].mean(1) for k in q.files if k.endswith('_v')]); H = cKDTree(V); T = np.load(f'{DATA}/trees.npz')['T']; T = T[(np.abs(T[:, 0] - 230) < 600) & (T[:, 1] > 1500) & (T[:, 1] < 3300)]; top = T[:, :3] + np.c_[T[:, 3] * 0, T[:, 3] * 0, T[:, 3]]; TT = cKDTree(top)
B = f'{DATA}/film_{sys.argv[1]}' if len(sys.argv) > 1 else None; last = None
for k in range(0, 112, 3):
    t = 13.2 + k / 30; c, d = flight(t), flight(t + 1 / 30); p = np.array(c['pos']); v = (np.array(d['pos']) - p) * 30; a, i = H.query(p); b, j = TT.query(p); s = ''
    if B: Y = np.load(f'{B}/f_{k + 1:04d}.npy')[::2, ::2].reshape(-1, 3); e = np.linalg.norm(Y - p, axis=1); s = f'silk {e.min():6.1f} m'
    print(f'{t:.2f} s at {p.round(0).astype(int).tolist()} speed {np.linalg.norm(v):4.0f} m/s, turn {(d["yaw"] - c["yaw"]) * 30:5.1f} {(d["pitch"] - c["pitch"]) * 30:5.1f} deg/s, lens {c["lens"]:.1f} | house {a:5.1f} m, treetop {b:5.1f} m {s}')
