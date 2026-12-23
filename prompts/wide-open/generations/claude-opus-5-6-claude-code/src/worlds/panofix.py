"""Some windows of the outer rings were aimed anew after the panoramas were taken (the place they are taken from stays the same, only the turn differs): tools/b light worlds/panofix.py
pano0.json = as panorama.py wrote it, pano.json = with scene.LIFT and flower.FIX put in. After a new run of panorama.py this is not needed (delete pano0.json)."""
import sys, os, json, math, shutil
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds"]
import bpy, flower, scene, wkit
from mathutils import Euler, Matrix
D = "/root/work/wideopen/tex/worlds/"
if not os.path.exists(D + "pano0.json"): shutil.copy(D + "pano.json", D + "pano0.json")
J = json.load(open(D + "pano0.json")); new = {(p["ring"], p["i"]): p for p in flower.petal_list()}; fix = dict(flower.FIX); flower.FIX.clear(); old = {(p["ring"], p["i"]): p for p in flower.petal_list()}
for q in sorted(set(fix) | set(scene.LIFT)):
    k = f"{q[0]}_{q[1]}"; c0, _, _, P0 = scene.aim_of(old[q]); c1, eye, half, P1 = scene.aim_of(new[q]); R = Euler(J[k]["w_e"]).to_matrix().to_4x4(); up = Matrix.Rotation(math.radians(scene.LIFT.get(q, 0)), 4, "X"); r3 = lambda m: m.to_3x3().to_4x4()
    J[k]["w_e"] = list((R @ r3(P0) @ up @ r3(P1).inverted()).to_euler("XYZ")); J[k]["w_r"] = list(eye); J[k]["w_k"] = [scene.lens(half), 1.0, 0.0]; print("FIXED", k, [round(v, 3) for v in J[k]["w_e"]], "middle moved", round((c1 - c0).length, 3))
json.dump(J, open(D + "pano.json", "w")); print("PANOFIX DONE")
