"""At the pool: which side of the upper arms faces the sun, which side the water sees, where the outline is. Angles as in coat.arm_place: 0 outer, 90 back, -90 front, 180 inner."""
import pathlib, sys; import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R / "take"), str(R / "alien"), str(R / "src"), str(R)]
import path, plan, pose, acting; from body import D1, Y_H, FR
import world
S = np.asarray(world.to_sun(), float); S = S / np.linalg.norm(S); print("to the sun", S.round(3))
for t in (22, 22.5, 23, 23.5, 23.8, 24, 24.5):
    b = path.body(t); M = pose.pose(**{k: x for k, x in b["values"].items() if k in pose.STAND}); h = np.radians(b["heading"]); Rz = np.array([[np.cos(h), np.sin(h), 0], [-np.sin(h), np.cos(h), 0], [0, 0, 1]]); row = []
    for sd, n in ((1, "R"), (-1, "L")):
        m = np.asarray(M["arm1_" + n])[:3, :3]; f = np.array([sd, 1, 1]); d, y, fr = (Rz @ m @ (v * f) for v in (D1, Y_H, FR)); ang = lambda v: np.degrees(np.arctan2(-(v @ fr), v @ y)); down = np.array([0, 0, -1.]); row.append(f"{n}: arm points {d.round(2)} sun side {ang(S):6.0f} (sun {np.degrees(np.arccos(np.clip(abs(S @ d), 0, 1))):3.0f} deg from the arm's line), water sees {ang(down):6.0f}")
    print(f"{t:5.1f}", " | ".join(row), flush=True)
