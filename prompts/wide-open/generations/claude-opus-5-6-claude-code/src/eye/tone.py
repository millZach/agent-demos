"""py/bin/python eye/tone.py out/eye_m look/eye/m [2560]: every exr of a folder (this part's own frame numbers) to a finished jpg, on the farm, no Blender"""
import glob, os, sys
sys.path[:0] = ["src"]
import cv2, numpy as np
import finish as F
os.makedirs(sys.argv[2], exist_ok=True)
for p in sorted(glob.glob(sys.argv[1] + "/*.exr")):
    n = os.path.basename(p)[:-4]; y = F.finish(F.read(p), 55.0, bars=False); cv2.imwrite(f"{sys.argv[2]}/{n}.jpg", (np.clip(y, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93]); print(n, y.shape)
