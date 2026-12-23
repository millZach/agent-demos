"""A raw film frame as a picture for looking (AgX-like curve is only close to the real one).   py/bin/python time/exr2jpg.py in.exr out.jpg"""
import os, sys
os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import numpy as np
try:
    import cv2; a = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED)[..., 2::-1].astype(float)
except Exception:
    import OpenEXR; a = OpenEXR.File(sys.argv[1]).channels(); a = (a.get("RGB") or a.get("RGBA")).pixels[..., :3].astype(float)
from PIL import Image
a = np.clip(a, 0, None); a = a * (1 + a / 16) / (1 + a) * 1.15; Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(sys.argv[2], quality=92)
