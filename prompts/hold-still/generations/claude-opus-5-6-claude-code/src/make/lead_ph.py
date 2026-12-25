"""ground surfaces and litter models from Poly Haven (CC0) -> /root/work/holdstill/tex and /root/work/holdstill/share/ph"""
import json, os, urllib.request, concurrent.futures as cf
H = {"User-Agent": "texture-fetch/1.0"}; T = "/root/work/holdstill/tex/"; M = "/root/work/holdstill/share/ph/"
def g(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60))
def save(u, p):
    if os.path.exists(p): return p
    os.makedirs(os.path.dirname(p), exist_ok=True); d = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=120).read(); open(p + ".part", "wb").write(d); os.replace(p + ".part", p); return p
J = []
for t in ("forest_ground_06", "forest_leaves_04", "wood_chip_path", "burned_ground_01", "forrest_ground_03"):
    f = g("https://api.polyhaven.com/files/" + t)
    for k, s, r in (("Diffuse", "diff", "4k"), ("Displacement", "disp", "4k"), ("Rough", "rough", "2k"), ("nor_gl", "nor", "4k")): J.append((f[k][r]["jpg"]["url"], f"{T}{t}_{s}_{r}.jpg"))
for m in ("bark_debris_01", "dry_branches_medium_01", "dead_tree_trunk", "dead_tree_trunk_02", "root_cluster_01", "stone_01", "namaqualand_stones_01"):
    b = g("https://api.polyhaven.com/files/" + m)["blend"]["2k"]["blend"]; J.append((b["url"], f"{M}{m}/{m}.blend")); J += [(v["url"], f"{M}{m}/{k}") for k, v in b["include"].items()]
with cf.ThreadPoolExecutor(12) as ex:
    for p in ex.map(lambda j: save(*j), J): print(p, os.path.getsize(p) // 1024, "kB")
