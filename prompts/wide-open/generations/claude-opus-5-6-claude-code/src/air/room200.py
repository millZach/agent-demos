"""The lead's src/render.py, same arguments, but every frame twice from one load: with the scene's transparent bounces, and with 200 into <out>200. air/black.py compares: a difference means thin
layers stand deeper than the limit there and turn black."""
import sys, os, runpy
sys.path[:0] = ["/root/work/wideopen/src"]
import bpy
move = os.replace
def replace(a, b, **k):
    move(a, b, **k)
    if "/out/air/" in str(b) and str(b).endswith(".jpg"):
        s = bpy.context.scene; keep = s.cycles.transparent_max_bounces, s.render.filepath; d, f = os.path.split(b); os.makedirs(d + "200", exist_ok=True); s.cycles.transparent_max_bounces = 200; s.render.filepath = f"{d}200/.{f[:-4]}.{os.getpid()}.jpg"; bpy.ops.render.render(write_still=True); move(s.render.filepath, f"{d}200/{f}"); s.cycles.transparent_max_bounces, s.render.filepath = keep
os.replace = replace
runpy.run_path("/root/work/wideopen/src/render.py", run_name="__main__")
