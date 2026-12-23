"""src/render.py with another length of the motion blur, to compare. Changes nothing in src/.   tools/b worlds2/shutter.py -- worlds 2868 --res 2560x1440 --spp 64 --blur --q final --out look/worlds2/sh25 --shutter .25"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import runpy, look
i = sys.argv.index("--shutter"); k = float(sys.argv[i + 1]); del sys.argv[i:i + 2]; was = look.setup


def setup(*a, **kw):
    s = was(*a, **kw); s.render.motion_blur_shutter = k; return s


look.setup = setup; runpy.run_path("/root/work/wideopen/src/render.py", run_name="__main__")
