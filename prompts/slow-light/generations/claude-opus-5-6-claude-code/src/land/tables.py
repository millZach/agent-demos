"""Light tables as little pictures the shader can read: tex/sl_sun.exr (sunlight, sky light by height of the sun), tex/sl_haze.exr, tex/sl_trans.exr (by distance and direction)."""
import os; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2, numpy as np, pathlib
T = pathlib.Path(__file__).resolve().parent.parent / "tex"; L = np.load(T / "light.npz"); w = lambda n, a: print(n, a.shape, cv2.imwrite(str(T / n), a[::-1, :, ::-1].astype("f4")))      # first row of a = bottom of the picture = v 0
w("sl_sun.exr", np.repeat(np.stack([L["sun"], L["amb"]]), 4, 0)); w("sl_haze.exr", L["haze"].transpose(1, 0, 2)); w("sl_trans.exr", np.repeat(L["trans"][None], 4, 0))
