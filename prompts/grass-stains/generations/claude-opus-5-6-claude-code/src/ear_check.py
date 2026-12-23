import sys, os, numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import robot, skeleton as S
R = robot.Robot(density=5, ears=30)
for o, cs, k in R.ears:
    for c in cs:
        q = np.empty(len(c.data.points) * 3, "f4"); c.data.attributes["position"].data.foreach_get("vector", q); q = q.reshape(-1, 5, 3); print(c.obj.name, c.n, "root spread", q[:, 0].min(0).round(3), q[:, 0].max(0).round(3), "hair length", np.linalg.norm(q[:, 4] - q[:, 0], axis=1).mean().round(5), "loc normal", c.loc[:, 4].mean(0).round(5), "world", [round(x, 3) for x in c.obj.matrix_world.translation], len(c.data.materials))
c = R.coats["head"]; q = np.empty(len(c.data.points) * 3, "f4"); c.data.attributes["position"].data.foreach_get("vector", q); q = q.reshape(-1, 5, 3); print("head", np.linalg.norm(q[:, 4] - q[:, 0], axis=1).mean())
