"""Puts the four pictures on one sheet, look/design/C.jpg. No sculpting, runs anywhere in a second."""
import cv2, numpy as np, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "look" / "design"; ims = []
for n, t in (("side", "C  the strider: side view"), ("quarter", "from the ledge"), ("head", "head"), ("feed", "feeding from a 12 m sail")):
    im = cv2.imread(str(D / f"c_{n}.jpg")); [cv2.putText(im, t, (22, 46), cv2.FONT_HERSHEY_SIMPLEX, 1.1, c, w, cv2.LINE_AA) for c, w in (((235, 235, 235), 6), ((25, 25, 25), 2))]; ims.append(cv2.copyMakeBorder(im, 0, 8, 0, 8, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
cv2.imwrite(str(D / "C.jpg"), np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:])]), [cv2.IMWRITE_JPEG_QUALITY, 92])
