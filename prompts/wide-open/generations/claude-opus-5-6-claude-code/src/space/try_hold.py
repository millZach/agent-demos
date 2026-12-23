"""lead/shutter.py with another hold() than the one in scene.py, without touching scene.py (the film may be rendering):  blender -b --factory-startup -t 3 -P space/try_hold.py -- NEW_HOLD.py|- space 2173 2284 4 film"""
import sys, os, runpy
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import parts
w = sys.argv[sys.argv.index("--") + 1:]; g = vars(parts.get("space", "scene")._m)
if w[0] != "-":
    exec(compile(open(w[0]).read(), w[0], "exec"), g)
print("hold from", g["hold"].__code__.co_filename, flush=True); sys.argv = sys.argv[:sys.argv.index("--") + 1] + w[1:]; runpy.run_path("/root/work/wideopen/lead/shutter.py", run_name="__main__")
