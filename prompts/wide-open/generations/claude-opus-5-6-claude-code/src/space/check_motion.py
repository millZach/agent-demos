"""Speed and turning of the camera frame by frame. A jerk = turning rate that changes a lot from one frame to the next."""
import math, numpy as np, sppath as P
F = np.arange(1680, 2131); M = [P.eye(f / 60)["m"] for f in F]; T = np.array([m[:3, 3] for m in M]); R = [m[:3, :3] for m in M]
def rotv(A, B):
    D = B @ A.T; a = math.acos(max(-1, min(1, (np.trace(D) - 1) / 2))); v = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]); n = np.linalg.norm(v); return v / n * math.degrees(a) * 60 if n > 1e-12 else np.zeros(3)
W = np.array([rotv(R[i], R[i + 1]) for i in range(len(F) - 1)]); A = np.linalg.norm(np.diff(W, axis=0), axis=1); V = np.linalg.norm(np.diff(T, axis=0), axis=1) * 60; J = np.abs(np.diff(V)) / np.maximum(V[1:], 5)
for i in range(0, len(F) - 2, 10): k = slice(i, i + 10); print(f"{F[i]} {F[i] / 60:.2f} s  speed {V[k].mean():7.0f} m/s (step change {J[k].max() * 100:4.0f} %)  turning {np.linalg.norm(W[k], axis=1).max():4.0f} deg/s, change a frame {A[k].max():5.1f}")
b = np.argsort(-A)[:8]; print("worst turns:", [(int(F[i]), round(float(A[i]), 1)) for i in b])
