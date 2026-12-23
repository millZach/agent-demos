"""get.py : download the photo textures (all CC0, Poly Haven) into tex/. Files that are already there are kept."""
import json, subprocess, os, concurrent.futures as cf
W = {"brick_wall_02": "2k", "garage_floor": "4k", "concrete_floor_02": "2k", "granular_concrete": "2k", "old_planks_02": "2k", "rough_wood": "2k"}
UA = ["curl", "-s", "-L", "--retry", "3", "-m", "90", "-A", "Mozilla/5.0"]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(HERE + '/tex', exist_ok=True)
def one(n):
    d = json.loads(subprocess.run(UA + ["https://api.polyhaven.com/files/" + n], capture_output=True).stdout); r = W[n]; o = []
    for k, s in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough"), ("Displacement", "disp")):
        if k in d and r in d[k] and "jpg" in d[k][r]:
            j = d[k][r]["jpg"]; p = f"{HERE}/tex/{n}_{s}.jpg"
            if not os.path.exists(p) or os.path.getsize(p) != j["size"]: subprocess.run(UA + [j["url"], "-o", p])
            o.append((s, os.path.getsize(p), "ok" if os.path.getsize(p) == j["size"] else "WRONG SIZE"))
        else: o.append((s, "MISSING"))
    return n, o
if __name__ == '__main__':
    with cf.ThreadPoolExecutor(6) as ex:
        for x in ex.map(one, W): print(x)
