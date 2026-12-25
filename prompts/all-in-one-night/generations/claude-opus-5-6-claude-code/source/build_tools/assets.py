"""the free models and textures of the film, into pack/christmas at the places where the scripts look for them. Run again: fetches only what is missing"""
import json, os, sys, urllib.request, gzip, zipfile, io, time, concurrent.futures as cf
R = sys.argv[1].rstrip("/") + "/" if len(sys.argv) > 1 else "./"; P = R; H = {"User-Agent": "scene-builder"}; bad = []
def get(u, t=180):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=t).read()
        except Exception as e: err = e; time.sleep(2)
    raise err
def dl(u, p):
    if os.path.exists(p) and os.path.getsize(p): return
    d = get(u); os.makedirs(os.path.dirname(p), exist_ok=True); open(p + ".t", "wb").write(d); os.replace(p + ".t", p)
API = "https://api.polyhaven.com/files/"; J = lambda m: json.loads(get(API + m))
def tex(m, d, res="2k", names=(("Diffuse", "diffuse"), ("Rough", "rough"), ("nor_gl", "nor_gl"), ("Displacement", "displacement"))):
    f = J(m); [dl(f[k][res if res in f[k] else sorted(f[k])[0]]["jpg"]["url"], f"{P}{d}/{m}_{n}.jpg") for k, n in names if k in f]
def blend(m, d, res="2k"):
    f = J(m)["blend"]; b = f[res if res in f else sorted(f)[0]]["blend"]; dl(b["url"], f"{P}{d}/{m}/{m}.blend"); [dl(v["url"], f"{P}{d}/{m}/{k}") for k, v in b.get("include", {}).items() if ".." not in k]
def gltf(m, d):
    f = J(m)["gltf"]["1k"]["gltf"]; dl(f["url"], f"{P}{d}/{m}/{m}.gltf"); [dl(v["url"], f"{P}{d}/{m}/{k}") for k, v in f["include"].items() if ".." not in k]
S = open(R + "star/models.txt").read().split(), open(R + "star/textures.txt").read().split(); G = open(R + "w_desert/getprops.py").read().split('else "')[1].split('"')[0].split() + "brass_goblets ceramic_vase_03 wooden_lantern_01".split()
OB = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/"
def obja():
    q = json.loads(gzip.decompress(get(OB + "object-paths.json.gz", 400))); ids = "44ef2ea4b50a49e395e5e3ebbdc99f98 91e169740c91489bbd9cec755c4fdcca c2e5e7c13e3f453aac2519a652995e2d faa9f521b7eb4e02b2bd6701a42318d9 b85783fd65a14382a7ea8e7d2fc1cd77 bdc94417d9254b009b042f3e018448d4 3d9abca57fb8488cab31b1f9a7cd4301 684ce5f9994d429ca40b1f70fe553243".split()
    for u in ids: dl(OB + q[u], f"{P}w_desert/obj/{u}.glb")
    dl(OB + q["555cb2de36f54e80a588ddd461dab91b"], P + "ridge/dl/caribou/caribou.glb")
def hbm():
    p = P + "star/dl/hbm/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend"
    if not os.path.exists(p): zipfile.ZipFile(io.BytesIO(get("https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v1.4.1.zip", 400))).extractall(P + "star/dl/hbm")
    if not os.path.exists(p): raise RuntimeError(str([os.path.join(a, x) for a, _, f in os.walk(P + "star/dl/hbm") for x in f][:6]))
def lander(): dl("https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/3D%20Models/Apollo%20Lunar%20Module/Apollo%20Lunar%20Module.glb", P + "w_moon/dl/lm.glb")
D_ = (("Diffuse", "Diffuse"), ("nor_gl", "nor_gl"), ("Displacement", "Displacement"), ("Rough", "Rough"))
jobs = [(tex, m, "tex") for m in ("pine_bark", "rock_face", "snow_02")] + [(tex, m, "w_ice/tex") for m in ("coast_sand_rocks_02", "shell_floor_01", "sandy_gravel_02")] + [(tex, m, "w_moon/tex") for m in ("moon_01", "moon_dusted_02", "rock_face_03")] + [(blend, m, "star/ph") for m in S[0]] + [(tex, m, "star/tex") for m in S[1]] + [(gltf, m, "w_desert/props") for m in dict.fromkeys(G)] + [(tex, "coast_sand_01", "w_desert/props", "2k", D_), (obja,), (hbm,), (lander,)]
def run(j):
    try: j[0](*j[1:]); return None
    except Exception as e: return f"FAIL {j[0].__name__} {j[1:2]} {e!r}"[:200]
with cf.ThreadPoolExecutor(14) as ex:
    for r in ex.map(run, jobs):
        if r: print(r); bad.append(r)
print("done", sum(len(f) for _, _, f in os.walk(P)), "files", round(sum(os.path.getsize(os.path.join(a, x)) for a, _, f in os.walk(P) for x in f) / 1e6), "MB")
sys.exit(1 if bad else 0)
