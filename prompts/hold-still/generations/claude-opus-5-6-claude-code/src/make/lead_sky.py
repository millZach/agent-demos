"""real skies (Poly Haven, CC0): download, take the sun disc out (we use our own lamp), note where the sun stood.  -> share/sky/<name>.exr + .json"""
import urllib.request as u, os, sys, json, numpy as np, concurrent.futures as cf
os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"; import cv2, OpenEXR
D = "/root/work/holdstill/share/sky/"; os.makedirs(D, exist_ok=True); H = {"User-Agent": "photo-lookup/1.0"}
L = [("kloofendal_48d_partly_cloudy_puresky", "8k"), ("sunflowers_puresky", "4k"), ("kloofendal_43d_clear_puresky", "4k"), ("autumn_field_puresky", "4k"), ("mud_road_puresky", "4k"), ("qwantani_dusk_2_puresky", "4k"), ("syferfontein_0d_clear_puresky", "4k"), ("syferfontein_6d_clear_puresky", "4k"), ("kloofendal_misty_morning_puresky", "2k"), ("qwantani_night_puresky", "4k"), ("belfast_sunset_puresky", "4k")]
if len(sys.argv) > 1: L = [tuple(x.split(":")) for x in sys.argv[1:]]


def one(q):
    n, r = q; o = D + n + ".exr"
    if os.path.exists(o): return n + " there"
    t = D + n + ".hdr"; b = u.urlopen(u.Request(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/{r}/{n}_{r}.hdr", headers=H), timeout=90).read(); open(t, "wb").write(b); a = cv2.imread(t, cv2.IMREAD_UNCHANGED)[:, :, ::-1].astype(np.float32); os.remove(t); h, w = a.shape[:2]; l = a @ np.float32([.2126, .7152, .0722]); s = cv2.GaussianBlur(l, (0, 0), w / 700.); v, x = np.unravel_index(np.argmax(s[: h // 2 + h // 40]), s[: h // 2 + h // 40].shape)
    el = 90 - 180. * (v + .5) / h; yy = np.cos(np.linspace(np.pi / 2, -np.pi / 2, h))[:, None]; up = np.s_[: h // 2]; med = float(np.median(l[up])); top = med * 9.; k = np.minimum(1, top / np.maximum(l, 1e-6)); c = a * k[..., None]          # sun and its glare held at nine times the middle of the sky
    si = np.sin(np.linspace(np.pi / 2, 0, h // 2))[:, None]; irr = float((c[up] @ np.float32([.2126, .7152, .0722]) * si * yy[up]).sum() * (np.pi / h) * (2 * np.pi / w)); ring = [float(np.median(l[int(h * (90 - e - 1) / 180): int(h * (90 - e + 1) / 180)])) for e in (2, 5, 10, 20, 40, 70)]
    with OpenEXR.File({"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGB": c.astype(np.float16)}) as f: f.write(o)
    json.dump(dict(sun_u=(x + .5) / w, sun_el=el, irr=irr, peak=float(l.max()), ring=ring, size=[w, h]), open(D + n + ".json", "w")); return f"{n} {w}x{h} sun u {(x + .5) / w:.4f} el {el:.1f} sky light {irr:.2f} peak {l.max():.0f} ring {[round(z, 2) for z in ring]}"


with cf.ThreadPoolExecutor(5) as x:
    for r in x.map(one, L): print(r, flush=True)
