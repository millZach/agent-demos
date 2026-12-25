"""seconds and card memory of one picture: --blend --at --w --samples --out"""
import sys, time, subprocess, threading; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
a = args(blend="world.blend", at="21.9", w="1920", samples="128", out="first"); s = clean(); f = round(float(a["at"]) * FPS); film_camera(s, int(a["w"]), int(a["w"]) * 9 // 16, [f - 1, f, f + 1]); moonlight(s); place_world(5, os.path.abspath(a["blend"]), s.collection); cycles(s, int(a["samples"]), True)
pk = [""]; bpy.app.handlers.render_stats.append(lambda t, *k: pk.__setitem__(0, str(t) if "Mem" in str(t) else pk[0])); q = "nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader"; mem = []; go = [1]
def watch():
    while go: mem.append([l for l in subprocess.run(q.split(), capture_output=True, text=True).stdout.splitlines() if l.startswith(str(os.getpid()))]); time.sleep(.3)
threading.Thread(target=watch, daemon=True).start(); s.frame_set(f)
for i in range(2): t = time.time(); s.render.filepath = os.path.abspath(a["out"] + ".png"); bpy.ops.render.render(write_still=True); print("TIME", i, round(time.time() - t, 1), "s", pk[0][-160:], max((str(m) for m in mem if m), default="?"), flush=True)
go.clear()
