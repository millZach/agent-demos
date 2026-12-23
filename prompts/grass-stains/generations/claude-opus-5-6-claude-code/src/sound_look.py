"""python sound_look.py <name filter regex> <sheet name>   prints numbers for raw recordings and draws spectrogram sheets in look/"""
import sys, glob, json, re, os
from multiprocessing import Pool
from sound_lib import *
from PIL import Image, ImageDraw
D = json.load(open(HOME + "meta/ok.json"))
def one(p):
    n = os.path.basename(p)[:-4]; x = read(p)
    if len(x) < 500: return n, None, None
    e = db(rms(x, .02))[::SR // 100]; f, P = sg.welch(x, SR, nperseg=4096); c = (f * P).sum() / P.sum(); T = P.sum(); b = [round(10 * np.log10(P[(f >= a) & (f < z)].sum() / T + 1e-9)) for a, z in ((0, 120), (120, 500), (500, 2000), (2000, 6000), (6000, 24000))]
    o = onsets(x); clip = int((np.abs(x) > .985).sum()); t = D[n[1:]][1] if n[0] == "f" and n[1:] in D else "mixkit"
    return n, f"{n:9s} {len(x)/SR:5.1f}s peak {db(np.abs(x).max()):5.1f} rms {db(np.sqrt((x*x).mean())):5.1f} floor {np.percentile(e, 5):6.1f} top {np.percentile(e, 99):6.1f} centre {c:5.0f} bands {b} clip {clip:4d} onsets {len(o):3d} | {t[:34]}", picture(x)
if __name__ == "__main__":
    P = [p for p in sorted(glob.glob(RAW + "*.wav")) if re.search(sys.argv[1], os.path.basename(p)[:-4])]
    with Pool(8) as pool: R = pool.map(one, P, chunksize=1)
    R = [r for r in R if r[1]]; [print(r[1]) for r in R]; os.makedirs("look", exist_ok=True)
    for k in range(0, len(R), 24):
        s = Image.new("RGB", (4 * 466, 6 * 170), (20, 20, 20)); d = ImageDraw.Draw(s)
        for i, r in enumerate(R[k:k + 24]): x, y = i % 4 * 466, i // 4 * 170; s.paste(Image.fromarray(r[2]), (x, y + 16)); d.text((x + 3, y + 2), r[1][:16] + " " + r[1].split("|")[1][:44], fill=(255, 255, 255))
        s.save(f"look/{sys.argv[2]}{k // 24}.jpg", quality=80)
