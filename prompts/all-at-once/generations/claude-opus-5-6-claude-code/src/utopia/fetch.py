import urllib.request, json, sys, os, time
from concurrent.futures import ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)) + "/ph"; H = {"User-Agent": "asset-fetch"}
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
def tex(a, res, maps=("Diffuse", "nor_gl", "Rough", "Displacement")):
    r = J(a)
    for m in maps:
        if m in r: q = r[m][res]; q = q.get("jpg") or q["png"]; jobs.append((q["url"], f"{D}/tex/{a}_{m.lower()}." + q["url"].rsplit(".", 1)[1]))
def tryit(f, *a):
    try: f(*a)
    except Exception as e: print("no", a, repr(e)[:90])
M = "fir_tree_01 pine_tree_01 island_tree_01 island_tree_02 island_tree_03 jacaranda_tree tree_small_02 fir_sapling_medium grass_medium_01 grass_medium_02 dandelion_01 flower_ursinia flower_heliophila shrub_03 mountainside namaqualand_cliff_02 coastal_cliff_01".split()
Hh = "kloofendal_48d_partly_cloudy_puresky kloofendal_misty_morning_puresky qwantani_sunrise_puresky kloppenheim_06_puresky belfast_sunset_puresky table_mountain_1_puresky qwantani_morning_puresky evening_road_01_puresky industrial_sunset_02_puresky syferfontein_18d_clear_puresky kloofendal_28d_misty_puresky qwantani_night_puresky qwantani_dusk_2_puresky spruit_sunrise wasteland_clouds_puresky mud_road_puresky".split()
T = "aerial_grass_rock aerial_rocks_02 aerial_rocks_04 rock_face_03 snow_field_aerial rocky_terrain_02 grass_ground sand_01 cliff_side rock_wall_10".split()
with ThreadPoolExecutor(12) as ex:
    [ex.submit(tryit, model, a, "1k") for a in M]; [ex.submit(tryit, hdri, a, "4k") for a in Hh]; [ex.submit(tryit, tex, a, "4k") for a in T]
print(len(jobs), "files", flush=True)
with ThreadPoolExecutor(16) as ex: S = list(ex.map(lambda j: save(*j), jobs))
print("MB", sum(S) // 1000000)
