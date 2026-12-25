"""download objects: folk_fetch.py <kind> uid8 uid8 ...   -> dl/obj/<kind>/<uid8>.glb"""
import json, gzip, subprocess, sys, os, concurrent.futures as cf
B = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/"; k = sys.argv[1]; os.makedirs(f"dl/obj/{k}", exist_ok=True)
paths = json.load(gzip.open("dl/paths.json.gz")); d = json.load(open("dl/found.json"))
def get(s):
    u = [x for x in paths if x.startswith(s)][0]; f = f"dl/obj/{k}/{s}.glb"
    if not os.path.exists(f): subprocess.run(["curl", "-sfL", "--retry", "5", "--retry-all-errors", B + paths[u], "-o", f])
    m = d.get(u, {}); return f"{s} | {m.get('name')} | {m.get('user')} | {m.get('lic')} | {m.get('url')} | {os.path.getsize(f) // 1000} kB"
with cf.ThreadPoolExecutor(16) as ex:
    for l in ex.map(get, sys.argv[2:]): print(l, flush=True); open("dl/credits.txt", "a").write(k + " | " + l + "\n")
