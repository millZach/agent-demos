import json, os, sys, subprocess, zipfile
from concurrent.futures import ThreadPoolExecutor
D = "/root/collie/dl/tw30/"; UA = ["curl", "-sL", "-A", "asset-fetch/1.0"]; J = []
get = lambda u: json.loads(subprocess.run(UA + [u], capture_output=True).stdout)
for a in "tree_stump_02 dead_tree_trunk_02 pine_roots root_cluster_02 bark_debris_01".split():
    b = get("https://api.polyhaven.com/files/" + a)["blend"]["2k"]["blend"]; os.makedirs(D + a + "/textures", exist_ok=True); J.append((b["url"], D + a + "/" + a + ".blend"))
    for p, v in b.get("include", {}).items(): os.makedirs(os.path.dirname(D + a + "/" + p), exist_ok=True); J.append((v["url"], D + a + "/" + p))
os.makedirs(D + "tex", exist_ok=True)
for a in "japanese_cedar_bark tree_bark_03 moss_wood weathered_planks wood_planks_grey pine_bark bark_brown_02 bark_willow".split():
    f = get("https://api.polyhaven.com/files/" + a)
    for m, n in (("Diffuse", "diff"), ("Rough", "rough"), ("Displacement", "disp"), ("nor_gl", "nor_gl")):
        if m in f: J.append((f[m]["2k"]["jpg"]["url"], D + "tex/%s_%s.jpg" % (a, n)))
for a in "Moss001 Moss002 Moss003 Moss004 Ground037 TreeEnd001 TreeEnd002 TreeEnd003 TreeEnd004 TreeEnd005 Bark007 Bark012 Bark014 Wood049".split(): os.makedirs(D + "ac/" + a, exist_ok=True); J.append(("https://ambientcg.com/get?file=%s_2K-JPG.zip" % a, D + "ac/%s/%s.zip" % (a, a)))
def go(j):
    subprocess.run(UA + [j[0], "-o", j[1]])
    if j[1].endswith(".zip"):
        try: z = zipfile.ZipFile(j[1]); [z.extract(n, os.path.dirname(j[1])) for n in z.namelist() if n.endswith(".jpg") and "/" not in n and "NormalDX" not in n]; z.close(); os.remove(j[1])
        except Exception as e: print("BAD", j, e)
with ThreadPoolExecutor(12) as e: list(e.map(go, J))
print(len(J), "files")
