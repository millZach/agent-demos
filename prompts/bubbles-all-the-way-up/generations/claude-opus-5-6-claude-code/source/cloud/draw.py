"""Draws any piece of the cloud, like src/render.py, but with our own program instead of Blender.

  cloud/g cloud/draw.py <from s> <to s> [fps=60] [size=2560x1440] [spp=16] [every=1] [piece=1/4] [out=folder] [view=jpg] [layer=all|front|back|film] [blur=.5] [bits=8] [N=256] [at=38.4,39,40]
view=jpg writes finished-looking pictures to look/cloud, otherwise half-float EXR to out/cloud/<frame>.exr, see-through where nothing is. Frames that are there already are skipped.
layer=film: until 40.6 s, while the star of the last place lies in our middle, front and back go to <out>_front and <out>_back; after that one picture"""
import sys, os, time; import numpy as np, cupy as cp, cv2
import gas, exr, place, path
a = sys.argv[1:]; kw = dict(x.split("=", 1) for x in a if "=" in x); pos = [float(x) for x in a if "=" not in x]; pop = lambda k, d: kw.pop(k, d); fps, (W, H), every, view, layer = int(pop("fps", 60)), map(int, pop("size", "2560x1440").split("x")), int(pop("every", 1)), pop("view", ""), pop("layer", "all"); piece = pop("piece", "1/1").split("/"); blur, spp, at, out = float(pop("blur", .5)), int(pop("spp", 16)), pop("at", ""), pop("out", None); name = pop("name", "cloud"); bits = int(pop("bits", 8)); mem = int(pop("mem", 0))
out = f"{gas.ROOT}/" + (out or ("look/cloud" if view else "out/cloud/f")); PARTS = lambda t: (("back", "front") if t < 40.6 - 1e-6 else ("all",)) if layer == "film" else (layer,); tag = lambda la: "" if la == "all" or view else "_" + la
file = lambda f, la: f"{out}/{name}_{f:05d}.{view}" if view else f"{out}{tag(la)}/{f:05d}.exr"
for la in ("all", "front", "back"): (la in PARTS(0) + PARTS(99)) and os.makedirs(os.path.dirname(file(0, la)), exist_ok=True)
fr = [round(float(x) * fps) for x in at.split(",")] if at else [f for f in range(round(pos[0] * fps), max(round(pos[1] * fps), round(pos[0] * fps) + 1)) if f % every == 0]; i, n = int(piece[0]) - 1, int(piece[1]); fr = [f for f in fr[i::n] if f / fps < place.END - 1e-6]; todo = [(f, la) for f in fr for la in PARTS(f / fps) if view or not os.path.exists(file(f, la))]
if not todo: print("nothing left to draw"); sys.exit(0)
hollow = [(f, la) for f, la in todo if la == "front" and not view and f / fps < place.FRONT - 1e-6]
for f, la in hollow: t_ = time.time(); exr.write(file(f, la), np.zeros((H, W, 4), np.float32), bits); print(f"FRAME {f} {la} t {f / fps:.2f} {time.time() - t_:.2f} s", flush=True)
todo = [x for x in todo if x not in hollow]
if not todo: print(f"{len(hollow)} pictures, all empty: no dust in front of the sun yet"); sys.exit(0)
g = gas.Gas(N=int(pop("N", 256)), **kw); begun = time.time()
for f, la in todo:
    t = f / fps; t_ = time.time(); im = place.frame(g, t, W, H, spp, la, fps, blur)
    if view: cv2.imwrite(file(f, la), g.view(im), [cv2.IMWRITE_JPEG_QUALITY, 93])
    else: exr.write(file(f, la), im.get(), bits)
    print(f"FRAME {f} {la} t {t:.2f} {time.time() - t_:.2f} s", flush=True)
if mem: free, total = cp.cuda.runtime.memGetInfo(); import subprocess; print("memory of this program:", [l.split(", ")[1] for l in subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader"], capture_output=True, text=True).stdout.splitlines() if l.split(", ")[0] == str(os.getpid())] or "not told by the card", f"| arrays {cp.get_default_memory_pool().total_bytes() / 1e9:.2f} GB, textures {6 * (3 * 8 + 2) * g.N ** 3 / 1e9:.2f} GB", flush=True)
print(f"{len(todo)} pictures, {(time.time() - begun) / len(todo):.2f} s each")
