"""free models: beasts_fetch.py uid8 uid8 ...   -> trunk/dl/<uid8>.glb, prints name, author, licence, link"""
import json, gzip, subprocess, sys, os, concurrent.futures as cf
B = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/"; F = "/root/work/holdstill/folk/dl/"; os.makedirs("dl", exist_ok=True); paths = json.load(gzip.open(F + "paths.json.gz")); d = json.load(open(F + "found.json"))
def get(s):
    u = [x for x in paths if x.startswith(s)][0]; f = f"dl/{s}.glb"
    if not os.path.exists(f): subprocess.run(["curl", "-sfL", "--retry", "5", "--retry-all-errors", B + paths[u], "-o", f])
    m = d.get(u, {}); return f"{s} | {m.get('name')} | {m.get('user')} | {m.get('lic')} | {m.get('url')} | {os.path.getsize(f) // 1000 if os.path.exists(f) else 0} kB | anim {m.get('anim')} faces {m.get('faces')}"
with cf.ThreadPoolExecutor(8) as ex:
    for l in ex.map(get, sys.argv[1:]): print(l, flush=True)
