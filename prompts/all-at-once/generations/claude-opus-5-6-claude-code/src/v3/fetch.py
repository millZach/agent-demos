"""fetch CC0 models, panoramas and textures from Poly Haven. python3 -I v3/fetch.py DIR"""
import urllib.request, json, sys, os, time
from concurrent.futures import ThreadPoolExecutor
D = sys.argv[1]; H = {"User-Agent": "asset-fetch"}
def get(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=120).read()
        except Exception as e: err = e; time.sleep(1 + k)
    raise err
def save(u, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p): b = get(u); open(p + ".part", "wb").write(b); os.replace(p + ".part", p)
    return os.path.getsize(p)
J = lambda a: json.loads(get("https://api.polyhaven.com/files/" + a)); jobs = []
def model(a, res):
    q = J(a)["blend"]; q = q.get(res) or q[sorted(q)[0]]; q = q["blend"]; jobs.append((q["url"], f"{D}/{a}/{a}.blend"))
    for k, v in q["include"].items():
        assert ".." not in k and not k.startswith("/"); jobs.append((v["url"], f"{D}/{a}/{k}"))
def hdri(a, res): q = J(a)["hdri"]; q = q.get(res) or q["4k"]; q = q.get("hdr") or q["exr"]; jobs.append((q["url"], f"{D}/hdri/{a}." + q["url"].rsplit(".", 1)[1]))
def tex(a, res, maps=("Diffuse", "Displacement", "nor_gl", "Rough")):
    r = J(a)
    for m in maps:
        if m in r: q = r[m][res]; q = q.get("jpg") or q["png"]; jobs.append((q["url"], f"{D}/tex/{a}_{m.lower()}." + q["url"].rsplit(".", 1)[1]))
M = "moss_01 fern_02 tree_stump_01 tree_stump_02 pine_roots root_cluster_01 root_cluster_02 rock_moss_set_01 rock_moss_set_02 shrub_sorrel_01 bark_debris_01 dry_branches_medium_01 celandine_01 fir_sapling dead_tree_trunk_02".split()
P8 = "mossy_forest monks_forest forest_slope".split()
P2 = "snowy_forest_path_01 snowy_forest snowy_forest_path_02 autumn_forest_01 autumn_forest_04 dark_autumn_forest muddy_autumn_forest misty_pines sunset_forest rogland_clear_night satara_night_no_lamps moonlit_golf crystal_falls phalzer_forest_01 birchwood stierberg_sunrise forest_grove winter_river shudu_lake qwantani_moonrise".split()
T = "forest_ground_04 forest_floor pine_bark metasequoia_bark japanese_cedar_bark moss_wood mossy_rock roots forrest_ground_01".split()
def tryit(f, *a):
    try: f(*a)
    except Exception as e: print("no", a, repr(e)[:90])
with ThreadPoolExecutor(12) as ex:
    [ex.submit(tryit, model, a, "2k") for a in M]; [ex.submit(tryit, hdri, a, "8k") for a in P8]; [ex.submit(tryit, hdri, a, "2k") for a in P2]; [ex.submit(tryit, tex, a, "4k") for a in T]
print(len(jobs), "files", flush=True)
with ThreadPoolExecutor(16) as ex: S = list(ex.map(lambda j: save(*j), jobs))
print("MB", sum(S) // 1000000)
