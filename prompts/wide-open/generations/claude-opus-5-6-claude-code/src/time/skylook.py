"""Laptop only, no Blender: which piece of the shared sky (space/spdome.py) our camera sees, for choosing how it is turned behind each beat.   PYTHONPATH=src python time/skylook.py out.jpg frames [yaw pitch roll of the second sky]"""
import sys, math
sys.path[:0] = ["src", "time", "space"]
import numpy as np
from PIL import Image
import tm_path, tm_turn
import cv2
D = cv2.imread("look/time/space_dome.png", cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32) / 65535
def seen(f, which, w=480):
    h = w * 9 // 16; e = tm_path.path(f / 60); m = np.array(e["m"])[:3, :3]; t = math.tan(math.radians(e["hfov"]) / 2); x, y = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, 1 - (np.arange(h) + .5) / h * 2); d = np.stack([x * t, y * t * h / w, -np.ones_like(x)], -1) @ m.T; d /= np.linalg.norm(d, axis=-1, keepdims=True); d = d @ tm_turn.matrix(which, f / 60).T
    u = (.5 - np.arctan2(d[..., 1], d[..., 0]) / (2 * math.pi) + 0.0) % 1; u = (np.arctan2(d[..., 1], -d[..., 0]) / (2 * math.pi) + .5) % 1; v = .5 - np.arctan2(d[..., 2], np.hypot(d[..., 0], d[..., 1])) / math.pi
    c = cv2.remap(D, (u * D.shape[1]).astype(np.float32), (v * D.shape[0]).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); L = c * c * 4 * .85; return L
if __name__ == "__main__":
    out, fr = sys.argv[1], [int(x) for x in sys.argv[2].split(",")]; rows = []
    for which in ("near", "deep"): rows.append(np.concatenate([np.clip(seen(f, which, 320) * 1.0, 0, 1) ** (1 / 2.2) for f in fr], 1))
    Image.fromarray((np.concatenate(rows) * 255).astype(np.uint8)).save(out, quality=90)
