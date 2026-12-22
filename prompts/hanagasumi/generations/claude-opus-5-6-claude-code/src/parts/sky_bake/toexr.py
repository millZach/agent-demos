"""raw strip -> half float EXR. toexr.py in.raw width out.exr"""
import sys, os, numpy as np, OpenImageIO as oiio
a = np.ascontiguousarray(np.fromfile(sys.argv[1], 'f4').reshape(-1, int(sys.argv[2]), 3)[::-1]); sp = oiio.ImageSpec(a.shape[1], a.shape[0], 3, 'half'); sp.attribute('compression', 'zip')
t = sys.argv[3][:-4] + '.tmp.exr'; o = oiio.ImageOutput.create(t); assert o.open(t, sp) and o.write_image(a), o.geterror(); o.close(); os.replace(t, sys.argv[3]); print(a.shape, a.max())
