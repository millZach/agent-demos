"""gf30.py      the film's own noise filter, arithmetic only, no trained network.  Blender gives with every picture the colour of the surfaces (albedo), their direction (normal) and their distance.
1. light = picture / colour: what is left has almost no texture, so it can be averaged over many points;  2. every point becomes the average of points around it that lie on the same kind of surface and whose surroundings look the same within the noise (joint non-local means: Buades 2005, Rousselle 2013);
3. a second round measures the likeness in the result of the first;  4. light x gently calmed colour;  5. a share of the untouched picture goes back in, so that it keeps the grain of a real camera.
gf30.py IN OUT "0-2699" [watch]      raw/IN/NNNN.exr (rgb, alb, nor in one file) -> raw/OUT/NNNN.exr; the card is taken through its lock for a few pictures at a time; watch = goes on until all are there or raw/IN/STOP exists
settings: RS search radius, H strength, SA SN SD how different colour, direction and distance may be, BACK share of the untouched brightness"""
import os, sys, time
import numpy as np, torch, OpenEXR
import torch.nn.functional as F
P = dict(RS=7, RP=1, H=.9, H2=.6, SA=.15, SN=.22, SD=.05, HA=.3, BACK=.35, BACKC=.0, SPK=1.3, EA=.03, EN=16); DEV = "cuda"
num = lambda t: {q.split("=")[0]: float(q.split("=")[1]) for q in t.split(",") if "=" in q}
NR = [(*map(int, t.split(":")[0].split("-")), num(t.split(":")[1])) for t in os.environ.get("NR", "1034-1473:BACK=.5,H=.6,H2=.4;2415-2699:BACK=.4").split(";") if ":" in t]          # where more looks were drawn, more of the untouched picture stays: his coat in the jump, the ending; the grain is as strong as everywhere else
def near(n):
    """the settings for film picture n; GF from outside wins"""
    p = dict(P)
    for a, b, q in NR:
        if n is not None and a <= n <= b: p.update(q)
    p.update(num(os.environ.get("GF", ""))); return p
def parts(f):
    """all layers of a file: name -> array (height, width, channels)"""
    o = {}
    with OpenEXR.File(f) as e:
        for p in e.parts:
            for k, v in p.channels.items(): o[k] = np.asarray(v.pixels, np.float32)
    if "nor.X" in o: o["nor"] = np.stack([o.pop("nor." + q) for q in "XYZ"], -1)
    return {k.split(".")[0]: v for k, v in o.items()}
def rd(f):
    with OpenEXR.File(f) as e: c = e.channels(); k = "RGB" if "RGB" in c else ("RGBA" if "RGBA" in c else None); x = c[k].pixels[..., :3] if k else np.stack([c[q].pixels for q in "RGB"], -1)
    return np.ascontiguousarray(x.astype(np.float32).clip(0, 200))
def split(f): q = parts(f); return np.ascontiguousarray(q["rgb"][..., :3].clip(0, 200)), {k: np.nan_to_num(q[k][..., :3]) for k in ("alb", "nor") if k in q}
def T(x): x = x[..., None] if x.ndim == 2 else x; return torch.from_numpy(np.ascontiguousarray(x[..., :3] if x.shape[-1] > 3 else x)).to(DEV).permute(2, 0, 1)[None]
def box(x, r): return F.avg_pool2d(F.pad(x, (r,) * 4, mode="reflect"), 2 * r + 1, 1) if r else x
def sparks(x, lim=None):
    l = x.mean(1, keepdim=True); p = F.unfold(F.pad(l, (1,) * 4, mode="reflect"), 3).view(1, 9, *l.shape[2:]); p = torch.cat([p[:, :4], p[:, 5:]], 1); return x * ((p.topk(3, 1).values[:, 2:3] * P["SPK"] + 1e-3) / l.clamp(min=1e-6)).clamp(max=1)
def grain(y, r=5):
    """variance of the grain at every point and channel: the part of the picture that changes from point to point (Immerkaer 1996), averaged over the neighbourhood; the smaller of a near and a wide average, so that an edge does not count as grain"""
    d = y[..., 1:-1, 1:-1] * 4 - 2 * (y[..., :-2, 1:-1] + y[..., 2:, 1:-1] + y[..., 1:-1, :-2] + y[..., 1:-1, 2:]) + y[..., :-2, :-2] + y[..., :-2, 2:] + y[..., 2:, :-2] + y[..., 2:, 2:]; d = F.pad(d, (1,) * 4, mode="reflect") ** 2 / 36; return torch.minimum(box(d, r), 1.3 * box(d, 3 * r)) + 1e-7
def joint(X, G, V, Hs, FE, rp, rs):
    """X what is averaged, G list of the pictures in which likeness is measured with their grain V and strength, FE guides (picture, scale)"""
    n, c, h, w = X.shape; rs, rp = int(rs), int(rp); pd = lambda z: F.pad(z, (rs,) * 4, mode="reflect"); XP, GP, VP, FP = pd(X), pd(G), pd(V), [(pd(f), s) for f, s in FE]; acc = torch.zeros_like(X); sw = torch.zeros(1, 1, h, w, device=X.device); mw = sw.clone()
    for dy in range(-rs, rs + 1):
        for dx in range(-rs, rs + 1):
            if (dx == 0 and dy == 0) or dx * dx + dy * dy > (rs + .5) ** 2: continue
            a = (slice(None), slice(None), slice(rs + dy, rs + dy + h), slice(rs + dx, rs + dx + w)); g, v = GP[a], VP[a]; d = ((g - G) ** 2 - (V + torch.minimum(v, V))) / (Hs * Hs * (V + v)); d = box(d.mean(1, keepdim=True), rp).clamp(min=0)
            for (fp, s), (f, _) in zip(FP, FE): d = d + ((fp[a] - f) ** 2).sum(1, keepdim=True) / (s * s)
            k = torch.exp(-d); acc += k * XP[a]; sw += k; mw = torch.maximum(mw, k)
    mw = mw.clamp(min=.02); return (acc + mw * X) / (sw + mw)
def clean(x, aux, n=None):
    p = near(n); C = sparks(T(x)); q = aux; A = (T(q["alb"]).clamp(0, 2) + (T(q["spc"]).clamp(0, 2) if "spc" in q else 0)); N = T(q["nor"]).nan_to_num(0, 0, 0).clamp(-1, 1) if "nor" in q else None; D = None if "dep" not in q else torch.log(T(q["dep"]).nan_to_num(1e4, 1e4, 0).clamp(.02, 1e4))
    LA = torch.log(A + p["EA"]); vA = grain(LA); FE0 = [(box(z, 1), v) for z, v in ((N, p["SN"]), (D, p["SD"] * 4)) if z is not None]; A1 = torch.exp(joint(LA, LA, vA, p["HA"], FE0, 1, 3)) - p["EA"]          # the colour: only a little
    E = C / (A + p["EA"]); LE = torch.log(E + .002); m = LE.mean(1, keepdim=True); V = grain(m); gA = torch.log(A1 + p["EA"]); FE = [(gA, p["SA"])] + FE0
    E1 = joint(E, m, V, p["H"], FE, p["RP"] + 1, p["RS"]); m1 = torch.log(E1 + .002).mean(1, keepdim=True); V1 = V * .06 + 2e-5; E2 = joint(E, m1, V1, p["H2"] * 2, FE, p["RP"], p["RS"])
    o = E2 * (A1 + p["EA"])
    if p["EN"]: e = int(p["EN"]); o = o * (box(C, e) / box(o, e).clamp(min=1e-6)).clamp(.7, 1.4)          # averaging leaves the rare bright rays out and darkens a little: every neighbourhood gets its mean brightness back
    l0, l1 = C.mean(1, keepdim=True), o.mean(1, keepdim=True); k = ((l1 + (l0 - l1) * p["BACK"]) / l1.clamp(min=1e-6)).clamp(0, 4); o = o * k; o = o + (C - o) * p["BACKC"]
    return o.clamp(min=0)[0].permute(1, 2, 0).cpu().numpy(), float(torch.sqrt(V).mean())
def wr(f, x):
    h = {"compression": OpenEXR.DWAA_COMPRESSION, "type": OpenEXR.scanlineimage, "dwaCompressionLevel": float(os.environ.get("DWA", 10))} if os.environ.get("DWA") != "0" else {"compression": OpenEXR.ZIP_COMPRESSION, "type": OpenEXR.scanlineimage}
    OpenEXR.File(h, {"RGB": np.ascontiguousarray(x.astype(np.float16, order="C"))}).write(f)
def main(I, O, RG, watch):
    import fcntl, resource; from concurrent.futures import ThreadPoolExecutor as TP; R = "/root/collie/raw/"; os.makedirs(R + O, exist_ok=True); W_ = []
    for u in RG.split(","): a, _, b = u.partition("-"); W_ += range(int(a), int(b or a) + 1)
    LK = open("/root/shared/card.lock" if not os.path.exists("/root/5090.lock") else "/root/5090.lock", "a"); pool = TP(4); NB = int(os.environ.get("BATCH", 10)); t0 = time.time(); done = 0; miss = {}
    def get(n):
        try: return n, split(R + I + "/%04d.exr" % n)
        except Exception as e: miss[n] = miss.get(n, 0) + 1; print("cannot read", n, e, flush=True); return n, None
    def put(n, o): f = R + O + "/%04d" % n; wr(f + ".tmp.exr", o); os.replace(f + ".tmp.exr", f + ".exr")
    while True:
        have = {int(x[:4]) for x in os.listdir(R + O) if len(x) == 8 and x[:4].isdigit()}; src = {int(x[:4]) for x in os.listdir(R + I) if len(x) == 8 and x[:4].isdigit()}; left = [n for n in W_ if n not in have]; todo = [n for n in left if n in src and miss.get(n, 0) < 5][:NB]
        if not left: print("all %d filtered" % len(W_)); break
        if not todo or (watch and len(todo) < NB and len(left) > len(todo) and not os.path.exists(R + I + "/STOP")):
            if not watch or (os.path.exists(R + I + "/STOP") and not todo): print("left:", len(left), left[:5]); break
            time.sleep(10); continue
        L = [q for q in pool.map(get, todo) if q[1]]; fcntl.flock(LK, fcntl.LOCK_EX); t = time.time(); out = []
        with torch.no_grad():
            for n, (x, a) in L: out.append((n, clean(x, a, n)[0]))
        torch.cuda.empty_cache(); fcntl.flock(LK, fcntl.LOCK_UN); dt = time.time() - t; list(pool.map(lambda q: put(*q), out)); done += len(out); print("%s %d-%d, %.2f s each on the card, %d done, %.1f s each in all, at most %.1f GB of memory" % (time.strftime("%H:%M:%S"), todo[0], todo[-1], dt / max(len(out), 1), done, (time.time() - t0) / max(done, 1), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6), flush=True)
if __name__ == "__main__": main(sys.argv[1], sys.argv[2], sys.argv[3], len(sys.argv) > 4)
