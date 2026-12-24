"""Packs the clump of suds, ready made with its materials, into out/cabin/suds.blend.   tools/b cpu cabin/cap_blend.py      (cabin/cap.sh calls it)"""
import bpy, sys, os, time
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path[:0] = [os.environ["PLANCK"] + "/lead", os.environ["PLANCK"] + "/cabin"]
from world import ROOT
import water
f = f"{ROOT}/out/cabin/suds.blend"
if os.path.exists(f): os.remove(f)
a, b = water.clump(); bpy.data.libraries.write(f + "_", {a, b}, compress=True); os.replace(f + "_", f); print("suds: %d + %d points, %.0f MB" % (len(a.data.vertices), len(b.data.vertices), os.path.getsize(f) / 1e6))
