"""Inside Blender: turns a saved array into an EXR picture.   python tools/blend.py tools/toexr.py -- in.npy out.exr"""
import sys, numpy as np, OpenImageIO as I
a, b = sys.argv[sys.argv.index("--") + 1:][:2]; x = np.ascontiguousarray(np.load(a).astype("f4")); s = I.ImageSpec(x.shape[1], x.shape[0], 3, "half"); s.attribute("compression", "zip"); o = I.ImageOutput.create(b); assert o.open(b, s) and o.write_image(x) and o.close(); print("wrote", b, x.shape)
