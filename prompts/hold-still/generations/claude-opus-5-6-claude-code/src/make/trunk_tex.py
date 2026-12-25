"""Trunk: turns the photographed cedar barks (Poly Haven, CC0) into pure detail maps: colour and height relative to their surroundings, so that only the fine fibre stays and no large repeat."""
import cv2, numpy as np, sys
T = "/root/work/holdstill/tex/"
def one(name, size, px, out, crop=None):
    d = cv2.imread(T + name + "_diff_4k.jpg").astype(np.float32) / 255.; h = cv2.imread(T + name + "_disp_4k.jpg", 0).astype(np.float32) / 255.
    d = cv2.resize(d, px, interpolation=cv2.INTER_AREA); h = cv2.resize(h, px, interpolation=cv2.INTER_AREA)
    d = np.where(d <= .04045, d / 12.92, ((d + .055) / 1.055) ** 2.4); s = .09 / size * px[0]                     # blur of 9 cm
    b = lambda a: cv2.GaussianBlur(np.pad(a, ((px[1] // 8,) * 2, (px[0] // 8,) * 2) + ((0, 0),) * (a.ndim - 2), "wrap"), (0, 0), s)[px[1] // 8:-(px[1] // 8), px[0] // 8:-(px[0] // 8)]
    r = np.clip(d / np.maximum(b(d), .004), .25, 1.95); r = r / r.mean((0, 1)); cv2.imwrite(T + f"trunk_{out}_col.png", np.clip(r * .5 * 255 + .5, 0, 255).astype(np.uint8))
    q = h - b(h); q = np.clip(q / (4 * q.std()), -1, 1); cv2.imwrite(T + f"trunk_{out}_h.png", np.clip(q * 32000 + 32768, 0, 65535).astype(np.uint16)); print(out, r.std((0, 1)), q.std())
(one("chinese_cedar_bark", 2.27, (4096, 4096), "fine_a") if sys.argv[1] == "a" else one("japanese_cedar_bark", 1.0, (2048, 4096), "fine_b"))
