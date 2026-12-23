"""Once: takes the inside-of-the-mouth colour off the nape in the maps made before 17:15 (the painter itself is mended)."""
import cv2, numpy as np
for k in range(2, 10):
    for a in ("colour", "relief", "mask"):
        f = f"people/tex/face{k}_{a}.png"; im = cv2.imread(f, cv2.IMREAD_UNCHANGED); n = im.shape[0]; w = int(.034 * n); y0, y1 = int(.572 * n), int(.738 * n)
        im[y0:y1, :w] = im[y0:y1, w:2 * w][:, ::-1]; im[y0:y1, -w:] = im[y0:y1, -2 * w:-w][:, ::-1]; cv2.imwrite(f, im)
a = [cv2.resize(cv2.imread(f"people/tex/face{k}_colour.png"), (310, 310)) for k in range(2, 10)]; cv2.imwrite("look/people/tex_a.jpg", np.hstack(a))
