"""names of the materials in the shared libraries"""
import bpy, glob, os
for p in ("green_forest_lib", "green_giants", "green_fork", "green_ember", "green_crown_today"):
    q = f"/root/work/holdstill/share/{p}.blend"
    if os.path.exists(q):
        with bpy.data.libraries.load(q) as (a, b): print("MATS", p, a.materials)
