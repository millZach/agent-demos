"""Hold Still: from the linear pictures of roll.py to the finished film (rough version). Runs on the processor only, many pictures at a time. Changed only by the lead.
py/bin/python src/roll_finish.py meter in=out/roll            brightness of every picture -> in/meter.json
py/bin/python src/roll_finish.py draw  in=out/roll out=out/fin [procs=12] [year=1] [weather=1]
py/bin/python src/roll_finish.py sheet in=out/fin out=out/sheet.jpg cols=3 [t=5.5,10 | every=30]
py/bin/python src/roll_finish.py video in=out/fin sound=mix_C.wav out=out/film_C.mp4 fps=30 [crf=17] [fill=1: a picture that is not drawn yet is replaced by the last one before it, so sound and picture stay together]"""
import sys, os, json, glob, math, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ.setdefault("OMP_NUM_THREADS", "1"); import cv2; cv2.setNumThreads(1)
import film, light, finish, air
from PIL import Image, ImageDraw, ImageFont
HERE = "/root/work/holdstill"; K = dict(out="out/fin", procs=12, year=1, weather=1, fps=30., sound="", crf=17, cols=3, t="", every=0, sigma=.35, width=640, seed=0, fill=0); K["in"] = "out/roll"
lum = lambda a: a @ np.float32([.2126, .7152, .0722]); FONT = HERE + "/tex/EBGaramond.ttf"


def second(p): return int(os.path.basename(p).split(".")[0]) / 60.


def meter(p):
    try: a, m = finish.read(p)
    except Exception as e: return second(p), None
    l = np.maximum(lum(a), 1e-6); h, w = l.shape; y, x = np.mgrid[0:h, 0:w]; g = np.exp(-(((x / w - .5) / .42) ** 2 + ((y / h - .52) / .42) ** 2)); q = np.sort(l.ravel()); far = m > .93; s = np.median(a[far], 0) if far.mean() > .002 else None
    return second(p), dict(mean=float(np.exp((np.log(l) * g).sum() / g.sum())), p50=float(q[len(q) // 2]), p90=float(q[int(len(q) * .90)]), p97=float(q[int(len(q) * .97)]), sky=None if s is None else [float(v) for v in s])


def smooth(M, key, t, sigma):
    T = np.array([a for a, b in M]); v = np.log(np.maximum([b[key] for a, b in M], 1e-6)); w = np.exp(-((T - t) / sigma) ** 2 / 2) + 1e-12; return float(np.exp((v * w).sum() / w.sum()))


def exposure(t, mean): return .45 + .65 * (-3.35 - math.log2(max(mean, 1e-6))) + light.val(light.STOP, t)


def label(y, t):
    """the running year, lower left; every digit has its own place, so the number does not wobble while it runs"""
    s = film.label(t); h, w = y.shape[:2]; k = h * .075; f = ImageFont.truetype(FONT, int(round(k)))
    try: f.set_variation_by_axes([560])
    except Exception: pass
    ft = dict(features=["lnum", "tnum"])
    cell = max(f.getlength(c, **ft) for c in "0123456789"); im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); x, base = w * .042, h * .925
    for c in s:
        if c.isdigit(): d.text((x + cell / 2, base), c, 235, font=f, anchor="ms", **ft); x += cell
        else: d.text((x, base), c, 235, font=f, anchor="ls"); x += f.getlength(c)
    a = np.asarray(im, np.float32) / 255.; sh = cv2.GaussianBlur(a, (0, 0), k * .16) * .55 + cv2.GaussianBlur(a, (0, 0), k * .5) * .5; b = y.astype(np.float32) / 255.; b = b * (1 - np.clip(sh, 0, .62)[..., None]); b = b * (1 - a[..., None]) + a[..., None] * np.float32([.97, .955, .92]); return (b * 255 + .5).clip(0, 255).astype(np.uint8)


def mend(m):
    """behind see-through cards (dust of the herd) the distance pass is chance: zeros mixed with kilometres, and the haze turns that into specks. Such places take the distance of what stands around them"""
    z = (m <= 0).astype(np.float32)
    if z.sum() < 12: return m
    bad = cv2.dilate((cv2.blur(z, (15, 15)) > .03).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0; ok = (~bad).astype(np.float32); f = np.where(bad, 0, 1 / np.maximum(m, 5e-6)).astype(np.float32); out = m.copy(); todo = bad.copy()
    for n in (9, 25, 61, 151, 401):
        c = cv2.blur(ok, (n, n)); q = todo & (c > .05)
        out[q] = (np.maximum(c, 1e-6) / np.maximum(cv2.blur(f, (n, n)), 1e-3))[q]; todo &= ~q          # what is near counts, a bit of sky in the window does not
        if not todo.any(): break
    return out


def one(job):
    p, M, K = job; TT = second(p); t = film.now(TT)
    try:
        a, m = finish.read(p); m = mend(m); a = np.nan_to_num(np.maximum(a, 0), posinf=1e3); info = json.load(open(p[:-4] + ".json")); st, dep = info["mist"]; d = st + m * dep; E = exposure(t, smooth(M, "mean", TT, K["sigma"])); far = m > .93; h = light.val(light.HAZE, t)
        sky = [b["sky"] for q, b in M if b["sky"] and abs(q - TT) < 1.2]; tint = np.mean(sky, 0) if sky else np.array([.95, 1., 1.05]); tint = tint / max(float(lum(tint)), 1e-6); tint = tint ** .6 * np.array(light.haze_tint(t)); hz = smooth(M, "p90", TT, K["sigma"]) * light.val(light.GLOWAIR, t)
        if t < 2.5: k = float(1 - air.sm(1.7, 2.45, t)); fire_ = np.array([1., .34, .085]) / .465; hz = hz * (1 - k) + .15 * 2. ** -E * k; tint = tint * (1 - k) + fire_ * k      # smoke lit by the fire
        # s = share of sky in every pixel (soft and blurred edges of leaves against the sky), thing = distance of what stands there
        if t < 5.2 or t > 44.2: d = cv2.medianBlur(cv2.medianBlur(d.astype(np.float32), 5), 5); m = cv2.medianBlur(cv2.medianBlur(m.astype(np.float32), 5), 5)      # few rays in the soft background: noisy distances
        fs = min(h * 1.1, .85) * float(np.clip((h - .05) / .15, 0, 1))              # air in front of the sky, seen from the ground
        if 4.6 <= t < 16.4:                                                       # the whole country stands there (roll.py): points that are half leaf, half distance get the air of both parts; far slopes get theirs from finish.valley. The air in front of the sky changes gently between 16 and 34 m height
            up = float(air.sm(16., 34., info["cam"][2])); far_ = min(light.val(light.AIR, t) / .04, 1.); air_ = lambda q: (1 - (1 - h) ** (np.minimum(q, 1500.) / 100.)) * (1 - np.clip((q - 600.) / 800., 0, 1) * far_); f, s, g = finish.layers(m, st, dep, air_, L=lum(a), sky=float(air_(np.float32([9e3]))[0]) * up + fs * (1 - up), up=finish.rise(info, *m.shape) if "rot" in info else None, low=1 - up); thing = np.where(s > .5, 4000., np.minimum(d, 4000.))
        else:
            s = np.clip((m - .007) / .97, 0, 1); s = cv2.GaussianBlur(s, (0, 0), 3.) if t < 5.2 or t > 44.2 else s; ok = (s <= .004).astype(np.float32); lo = cv2.blur((np.minimum(d, 1500.) * ok).astype(np.float32), (15, 15)); cn = cv2.blur(ok, (15, 15)); lo = np.where(cn > .02, lo / np.maximum(cn, .02), 60.); thing = np.where(s > .004, lo, d); f = (1 - (1 - h) ** (np.maximum(np.minimum(thing, 4000.) - light.val(light.HAZE0, t), 0.) / 100.)) * (1 - s) + fs * s
        if not 4.6 <= t < 16.4: g = f
        if t < 2.5:                                                              # everything behind the seed lies far outside the sharp plane: the smoke has no edges there
            w = (d > .3).astype(np.float32); q = a.shape[1] / 40.; D = cv2.GaussianBlur(np.minimum(d, 90.) * w, (0, 0), q) / np.maximum(cv2.GaussianBlur(w, (0, 0), q), .03); f = g = (1 - (1 - h) ** (D / 100.)) * air.sm(.016, .06, d)
        if h > .001: f, g = f[..., None].astype(np.float32), g[..., None].astype(np.float32); a = a * (1 - g) + np.float32(tint * hz) * f
        if t > 44.2:                                                             # the last seconds of the day lean towards the firelight of the first picture
            k = float(air.sm(44.3, 45., t)); f = f * (1 - air.sm(44.2, 44.5, t)); seed_ = cv2.GaussianBlur(np.clip(1 - air.sm(.02, .2, d), 0, 1).astype(np.float32), (0, 0), a.shape[1] / 110.)[..., None]; a = a * (1 - k * (1 - seed_) * (1 - np.float32([.80, .36, .13])))
        o = dict(finish.O); o.update(air=light.val(light.AIR, t), air_h=800., air_tint=".97,1.0,1.02")
        if o["air"] > .001 and "rot" in info: a = finish.valley(a, m, info, o)
        if not info.get("blur", 1): a = air.smear(a.astype(np.float32), air.settle(np.where(m > .93, 6e4, d)), t, .5 / K["fps"])
        if K["weather"]: a = air.draw(a.astype(np.float32), np.where(s > .5, 1e6, thing).astype(np.float32), info, t, open=.5 / K["fps"], stop=E)
        y = finish.finish(a, None, info, exposure=E, warm=light.val(light.WARM, t), contrast=light.val(light.CONTRAST, t), seed=int(round(TT * 60)), grain=.8, leaf=light.val(light.LEAF, t), bark=light.val(light.BARK, t))
        if K["year"]: y = label(y, t)
        q = f"{K['out']}/{os.path.basename(p)[:-4]}.jpg"; cv2.imwrite(q + ".tmp.jpg", y[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 96]); os.replace(q + ".tmp.jpg", q); return TT, round(E, 2)
    except Exception as e:
        import traceback; return t, "FAILED " + traceback.format_exc()[-600:]


if __name__ == "__main__":
    for a in sys.argv[2:]: n, v = a.split("=", 1); K[n] = type(K[n])(v)
    W = sys.argv[1]; P = sorted(glob.glob(K["in"] + ("/*.exr" if W in ("meter", "draw") else "/[0-9]*.jpg")))
    if W in ("meter", "draw"): P = [p for p in P if os.path.exists(p[:-4] + ".json")]
    if K["t"]: want = {int(round(float(x) * 60)) for x in K["t"].split(",")}; P = [p for p in P if int(os.path.basename(p).split(".")[0]) in want]
    if K["every"]: P = P[::K["every"]]
    if W in ("meter", "draw"):
        from multiprocessing import Pool
        mj = K["in"] + "/meter.json"; old = dict((round(a, 4), b) for a, b in json.load(open(mj))) if os.path.exists(mj) else {}; A = sorted(glob.glob(K["in"] + "/*.exr")); A = [p for p in A if os.path.exists(p[:-4] + ".json")]; todo = [p for p in A if round(second(p), 4) not in old or os.path.getmtime(p) > os.path.getmtime(mj)]
        with Pool(K["procs"]) as pool:
            for t, r in pool.imap_unordered(meter, todo): 
                if r: old[round(t, 4)] = r
            M = sorted(old.items()); json.dump(M, open(mj, "w")); print("measured", len(todo), "of", len(A))
            if W == "draw":
                os.makedirs(K["out"], exist_ok=True); n = 0
                for t, r in pool.imap_unordered(one, [(p, M, K) for p in P], chunksize=1):
                    n += 1
                    if isinstance(r, str) or len(P) < 40 or n % 100 == 0: print(f"{t:.3f} s", r, flush=True)
                print("finished", n)
    elif W == "sheet":
        I = []
        for p in P: a = cv2.imread(p); s = K["width"] / a.shape[1]; a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); cv2.putText(a, f"{second(p):.2f}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(a, f"{second(p):.2f}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (255, 255, 255), 1, cv2.LINE_AA); I.append(a)
        while len(I) % K["cols"]: I.append(np.zeros_like(I[0]))
        cv2.imwrite(K["out"], np.concatenate([np.concatenate(I[i:i + K["cols"]], 1) for i in range(0, len(I), K["cols"])], 0), [cv2.IMWRITE_JPEG_QUALITY, 88]); print("sheet", len(P))
    elif W == "video":
        if K["fill"]:
            have = {int(os.path.basename(p).split(".")[0]): p for p in P}; last = P[0]; full = []
            for n in range(0, 2700, 2): last = have.get(n, last); full.append(last)
            print("filled", sum(n not in have for n in range(0, 2700, 2)), "of", len(full)); P = full
        lst = K["out"] + ".txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\nduration {1 / K['fps']:.8f}\n" for p in P)); snd = ["-i", K["sound"], "-c:a", "aac", "-b:a", "256k"] if K["sound"] else []
        c = ["ffmpeg", "-v", "error", "-y", "-r", str(K["fps"]), "-f", "concat", "-safe", "0", "-i", lst] + (snd[:2] if snd else []) + ["-vf", f"fps={K['fps']},format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(K["crf"]), "-threads", "12", "-movflags", "+faststart", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"] + snd[2:] + (["-shortest"] if snd else []) + [K["out"]]; r = subprocess.run(c); os.remove(lst); print("video", r.returncode, os.path.getsize(K["out"]) if r.returncode == 0 else "")
