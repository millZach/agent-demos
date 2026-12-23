"""Where the image's eyes look, seen from our own eyes: degrees between the axis of each eye in the water and the way to us."""
import pathlib, sys; import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "take"), str(R / "alien"), str(R)]
import path, plan, pose, acting; from head import E_AX, EYE; from body import EYES
for t in (21.5, 22, 22.5, 23, 23.5, 23.8, 24, 24.2, 24.5, 25):
    b = path.body(t); v = dict(b["values"]); row = []
    for face in (0, 1):
        w = {**v, **(acting.face(t) if face else {})}; M = pose.pose(**{k: x for k, x in w.items() if k in pose.STAND}); h = np.radians(b["heading"]); Rz = np.array([[np.cos(h), np.sin(h), 0], [-np.sin(h), np.cos(h), 0], [0, 0, 1]]); E = path.eye(t)[0]
        for sd, n in ((1, "R"), (-1, "L")):
            m = np.asarray(M["eye_" + n]); ax = (E_AX * (np.array([-1, 1, 1]) if sd < 0 else 1))[1]; c = EYE * np.array([sd, 1, 1]) + EYES; p = Rz @ (m[:3, :3] @ c + m[:3, 3]) * .01 + np.array(b["at"]); d = Rz @ m[:3, :3] @ ax; p2, d2 = p * [1, 1, -1] + [0, 0, 2 * plan.WATER], d * [1, 1, -1]; to = E - p2; to /= np.linalg.norm(to); side = Rz @ m[:3, :3] @ np.array([1, 0, 0]) * [1, 1, -1]; upv = np.cross(side, d2) * (1 if np.cross(side, d2)[1] > 0 else -1); row.append(f"{n}: {np.degrees(np.arccos(np.clip(d2 @ to, -1, 1))):5.1f} off (side {np.degrees(np.arcsin(np.clip(to @ side, -1, 1)) - np.arcsin(np.clip(d2 @ side, -1, 1))):6.1f}, up {np.degrees(np.arcsin(np.clip(to @ upv, -1, 1))):6.1f})")
    print(f"{t:5.1f} tilt {path.eye(t)[2]:5.1f} height {E[2] - plan.WATER:.2f} m |", " ".join(row[:2]), "| acting", " ".join(row[2:]), flush=True)
