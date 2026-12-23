"""Does the switch for 60 pictures a second leave the film at 30 exactly as it was, and does the film at 60 show the same moments?  System Python, on the farm, in the new root:
  python take/fpscheck.py ../takelab9          (a root with the scripts from before)
The numbers that film.py hands to Blender are worked out here by its own lines, taken from the file itself, for every picture."""
import json, math, os, pathlib, re, subprocess, sys
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent
PROBE = r'''
import sys, os, re, math, json, pathlib, types, numpy as np
root = pathlib.Path(sys.argv[1]); fps = int(sys.argv[2]); sys.argv = ["film.py"] + (["--fps", "60"] if fps == 60 else []); sys.path[:0] = [str(root / "src"), str(root / "take")]
import sections, path, plan, bones, mist
s = (root / "take" / "film.py").read_text(encoding="utf-8"); g = dict(np=np, math=math, path=path, plan=plan, sections=sections, FPS=getattr(sections, "FPS", plan.FPS))
F = eval(re.search(r"F = (np\.arange\(-8.*?/ 4);", s)[1], g); keys = np.array([path.matrix(float(np.clip(q / g["FPS"], 0, 25))) for q in F])
last = getattr(sections, "FRAMES", 750); num = re.search(r"if s\.air: s\.show\(s\.mist\((.*)\)\)", s)[1]; lim = re.search(r"mist\.between\(s\.air, (min\(max\(frame, 1\), \d+\))\)", s)[1]; o = []
for n in range(1, last + 1):
    t = (n - 1) / g["FPS"]; f = t * g["FPS"]; m = eval(num, dict(g, f=f, int=int, round=round)); m = eval(lim, dict(frame=m)); a = 1 + mist.EVERY * int((m - 1) // mist.EVERY); o.append((n, t, math.floor(f), f - math.floor(f), m, a, (m - a) / mist.EVERY))
spans = {k: tuple((q - 1) / g["FPS"] for q in v) for k, v in sections.SECTIONS.items()}
np.savez(sys.argv[-1] if False else os.environ["OUT"], F=F, keys=keys, rows=np.array(o), spans=json.dumps(spans), sect=json.dumps(sections.SECTIONS), T=bones.Bones().T, M=bones.Bones().s_M if hasattr(bones.Bones, "s_M") else bones.Bones().M, fps=g["FPS"], lap=sections.LAP)
'''
def probe(root, fps, out):
    e = dict(os.environ, OUT=str(out)); e.pop("SL_FPS", None); q = subprocess.run([sys.executable, "-c", PROBE, str(root), str(fps)], env=e, capture_output=True, text=True)
    if q.returncode: sys.exit(q.stderr[-1500:])
    return dict(np.load(out))
old = pathlib.Path(sys.argv[1]).resolve(); T = pathlib.Path("/tmp") if pathlib.Path("/tmp").exists() else R / "out"
o, n, d = probe(old, 30, T / "fps_o.npz"), probe(R, 30, T / "fps_n.npz"), probe(R, 60, T / "fps_d.npz"); ok = lambda a, b: a.shape == b.shape and np.array_equal(a, b)
print("30 a second, old against new script: pictures", len(o["rows"]), len(n["rows"]), "| time, Blender frame, mist table and its blending equal for every picture:", ok(o["rows"], n["rows"]), "| keys of the eye equal:", ok(o["F"], n["F"]) and ok(o["keys"], n["keys"]), "| sections equal:", str(o["sect"]) == str(n["sect"]), "| shared pictures", int(o["lap"]), int(n["lap"]), "| bones equal:", ok(o["T"], n["T"]) and ok(o["M"], n["M"]))
r, s = n["rows"], d["rows"]; e = s[::2]; m = min(len(e), len(r)); print("60 a second: pictures", len(s), "| picture 2n-1 has the time of picture n of 30, largest difference", np.abs(e[:m, 1] - r[:m, 1]).max(), "s | same mist table and blending, largest difference", np.abs(e[:m, 4:] - r[:m, 4:]).max(), "| mist runs evenly, steps", sorted({round(v, 6) for v in np.diff(s[:, 4])}), "last", s[-1, 4], "| keys of the eye reach picture", d["F"][-1], "of", len(s))
a, b = json.loads(str(n["spans"])), json.loads(str(d["spans"])); print("sections in seconds, 30:", {k: tuple(round(q, 3) for q in v) for k, v in a.items()}, "\n                    60:", {k: tuple(round(q, 3) for q in v) for k, v in b.items()}, "| shared pictures", int(d["lap"])); print("  same to the bit but for the very last picture:", all(a[k][0] == b[k][0] and (a[k][1] == b[k][1] or k == "F") for k in a))
i = np.searchsorted(d["T"], n["T"]); i = np.clip(i, 0, len(d["T"]) - 1); print(f"bones: {len(n['T'])} rows at 30, {len(d['T'])} at 60, same places at the same moments to {np.abs(d['M'][i] - n['M'])[..., 3].max() * 1000:.3f} mm")
mid = .5 * (n["M"][:-1] + n["M"][1:]); j = np.searchsorted(d["T"], .5 * (n["T"][:-1] + n["T"][1:]) - 1e-6); import_ = np.linalg.norm((d["M"][j] - mid)[..., 3], axis=-1); q = np.unravel_index(import_.argmax(), import_.shape); sys.path[:0] = [str(R / "src"), str(R / "take")]; import bones
hand = [k for k, x in enumerate(bones.NAMES) if x.startswith(("hand_R", "f1", "f2", "f3", "t1", "t2")) and x.endswith("_R")]; print(f"straight line between two rows against the true curve: at 60 rows a second at most {import_.max() * 1000:.2f} mm ({bones.NAMES[q[1]]} at {n['T'][q[0]]:.2f} s), right hand {import_[:, hand].max() * 1000:.2f} mm; with 120 rows about a quarter of that")
