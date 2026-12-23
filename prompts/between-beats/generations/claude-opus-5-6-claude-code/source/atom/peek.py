"""Quick looks without a card:  py/bin/python atom/peek.py b1 480x270 4 core:2300,2440 atom:1960   -> look/<place>/peek/b1_<frame>.jpg and a sheet look/atom/peek/b1.jpg"""
import os, subprocess, sys, time
sys.path[:0] = ["/root/work/beats/src", "/root/work/beats/core"]
import cv2, numpy as np
import film, zoom
H = "/root/work/beats"; a = sys.argv[1:]; name = a[0]; W, Q = (int(x) for x in a[1].split("x")); spp = a[2]; UNIT = dict(atom=1e-12, core=1e-15); sheet = []; CROP = os.environ.get('CROP', '').split(',') if os.environ.get('CROP') else []; KEEP = {}; os.makedirs(f"{H}/look/atom/peek", exist_ok=True); os.makedirs(f"{H}/out/atom", exist_ok=True)
def consts():
    import importlib.util, types
    sys.modules.setdefault("kit", types.ModuleType("kit")); s = importlib.util.spec_from_file_location("cs", f"{H}/core/scene.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m.consts()
for job in a[3:]:
    n, fr = job.split(":"); d = f"{H}/out/atom/peek_{n}_{name}"; os.makedirs(d, exist_ok=True); src = open(f"{H}/{n}/common.osl").read() + "\n" + (consts() if n == "core" else "") + open(f"{H}/{n}/field.osl").read(); open(f"{d}/peek_field.inc", "w").write(src)
    r = subprocess.run(["g++", "-DSTYLE=" + os.environ.get("STYLE", "0"), "-O3", "-march=native", "-ffast-math", "-fsingle-precision-constant", "-w", "-fpermissive", f"-I{d}", f"{H}/atom/peek.cpp", "-o", f"{d}/peek", "-lpthread"], capture_output=True, text=True); print("\n".join([l[:300] for l in r.stderr.split("\n") if "error" in l][:12])); r.check_returncode()
    for f in map(int, fr.split(",")):
        t = f / 60; v = zoom.view(t, UNIT[n]); t0 = time.time(); subprocess.run([f"{d}/peek", str(W), str(Q), spp, "10", f"{d}/x.raw", str(t), repr(v["distance"]), str(v["lens"]), repr(zoom.OPEN * (.7 if n == 'core' and 2390 < f < 2540 else 1) * v["distance"]), *(repr(float(x)) for x in np.asarray(v["m"]).ravel()), *CROP], check=True)
        x = np.fromfile(f"{d}/x.raw", np.float32).reshape(Q, W, 4)
        if n == 'core': KEEP[f] = x.copy()
        elif f in KEEP: x = x + KEEP[f] * (1 - x[..., 3:4])                # atom laid over core
        y = film.finish(x[..., :3].copy(), f); y = (np.clip(y, 0, 1) * 255).astype(np.uint8)[..., ::-1]; p = f"{H}/look/{n}/peek/{name}_{f}.jpg"; os.makedirs(os.path.dirname(p), exist_ok=True); cv2.imwrite(p, y, [1, 92])
        y = y.copy(); cv2.putText(y, f"{n} {f}", (8, 18), 0, .5, (90, 200, 255), 1, cv2.LINE_AA); sheet.append(y); print(n, f, f"{time.time() - t0:.1f} s, mean {y.mean() / 255:.2f}, alpha {x[..., 3].min():.2f}", flush=True)
c = min(3 if W < 700 else 2, len(sheet)); sheet += [np.zeros_like(sheet[0])] * (-len(sheet) % c); cv2.imwrite(f"{H}/look/atom/peek/{name}.jpg", np.vstack([np.hstack(sheet[i:i + c]) for i in range(0, len(sheet), c)]), [1, 92])
