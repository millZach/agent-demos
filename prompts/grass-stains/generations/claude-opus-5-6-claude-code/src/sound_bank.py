"""Grass Stains sound: cuts single real sounds out of the raw recordings and cleans them -> bank.npz   (python sound_bank.py [sheet])
Every slice is scaled so its loudest 10 ms has RMS 1. Names: <kind>/<number>; at/<kind>/<number> = where its attack is (samples)."""
import sys
from sound_lib import *
from multiprocessing import Pool
from sound_pitch import voiced, runs
# kind: [(file, how, options)]    how: auto = cut at the sudden rises (best k) | seg = given times | all = the whole file
A = lambda f, k, **o: (f, "auto", dict(k=k, **o)); G = lambda f, *s, **o: (f, "seg", dict(s=s, **o)); W = lambda f, **o: (f, "all", o)
KIND = dict(
 thump=[A("f386007", 2, len=.30, hp=45), A("f210866", 8, len=.24, hp=45), A("f319224", 14, len=.24, hp=45), A("f422854", 4, len=.24, hp=45)],
 swish=[A("m1921", 24, len=.42, hp=180), A("f48248", 9, len=.40, hp=180), A("f426315", 20, len=.26, hp=150), A("f362249", 12, len=.30, hp=180), W("m1920", hp=150), W("m1922", hp=150), A("m532", 16, len=.40, hp=200)],
 shoe=[A("f395564", 26, len=.34, hp=90, gap=.2), A("f395562", 18, len=.36, hp=90, gap=.2)],
 walk=[A("m1921", 20, len=.46, hp=100), A("f429802", 10, len=.5, hp=140, gap=.3)],
 knock=[W(f"f40627{i}", hp=90, max=.4) for i in range(9)] + [W(f, hp=90, max=.4) for f in ("f422325", "f422330", "f422332", "f422333")] + [A("f395282", 6, len=.3, hp=90), A("f144946", 3, len=.22, hp=90)],
 body_wood=[W("m2333", max=.4, hp=70), W("f422316", max=.4, hp=70), W("m2182", hp=70), W("f369710", max=.5, hp=70)],
 creak=[W("m176", hp=170), W("m177", hp=170), W("m178", hp=170), W("m179", hp=170), A("f159645", 9, len=.6, hp=200, gap=.3, over=8), G("f371023", (.6, 1.3), hp=200), A("f354104", 8, len=.5, hp=200, gap=.3), W("m3157", hp=200)],
 twang=[W("f340293", max=.7, hp=80), W("f383647", max=.6, hp=80), W("f383664", max=.6, hp=60), W("f383645", max=.6, hp=60), W("f372720", max=.6, hp=70), W("f383669", max=.6, hp=80), W("f383665", max=.6, hp=60)],
 rope=[A("f330247", 6, len=.8, hp=150, gap=.4, over=7), A("f349847", 14, len=.3, hp=200)],
 swoosh=[W(f, hp=70) for f in ("f78250", "f77936", "f77938", "f78248")],
 flap=[W("f240469", hp=90, max=.4), A("f409643", 3, len=.16, hp=70, gap=.08, over=5), A("f414671", 4, len=.25, hp=120, over=5), A("f244186", 2, len=.4, hp=120, over=6)],
 coat=[W("f409608", hp=120)] + [A("f389247", 14, len=.22, hp=120, gap=.12, over=5), A("f389270", 14, len=.2, hp=120, gap=.12, over=5), G("f14186", (.9, 1.6), (3.5, 4.3), hp=120)],
 cloth=[A("f60380", 18, len=.4, hp=120, gap=.22, over=5), W("f396429", hp=120), W("m1898", hp=150), G("f14186", (.0, .8), (1.9, 2.5), hp=120)],
 body=[W("f389665", hp=40, max=1.2), W("f346692", hp=40), W("f133282", hp=40), W("f13898", hp=45), W("f13900", hp=45), W("f264653", hp=60)],
 palm=[A("f382658", 9, len=.2, hp=250, gap=.1, over=5)], leather=[A("f127555", 14, len=.3, hp=120, gap=.2)],
 tick=[A("f412546", 8, len=.05, hp=700, gap=.1, end=3.4), A("f406662", 8, len=.06, hp=500, gap=.08)], blade=[G("f404845", (.42, .98), hp=800), G("f409093", (.46, .86), (1.1, 1.36), hp=1200), W("f176542", hp=900)],
 handle=[A("f337171", 40, len=.3, hp=100, gap=.2), A("f14226", 8, len=.3, hp=100)])

def clean(x, over=2.0, floor=.12, q=12):
    """takes the steady background out of a field recording (it would otherwise come and go with every slice)"""
    n = 1024; f, t, S = sg.stft(np.pad(x, n), SR, nperseg=n, noverlap=768); M = np.abs(S)
    if M.shape[1] < 60: return x
    nz = np.percentile(M, q, axis=1, keepdims=True); g = np.clip(1 - over * nz / np.maximum(M, 1e-12), floor, 1); g = sg.convolve2d(g, np.ones((3, 3)) / 9, "same", "symm"); y = sg.istft(S * g, SR, nperseg=n, noverlap=768)[1]; return y[n:n + len(x)]
def shape(y, a, tail=.05):
    y = y.copy(); i = min(int(.004 * SR), a if a > 8 else 8); y[:i] *= np.linspace(0, 1, i) ** 2; k = min(int(tail * SR) + len(y) // 5, len(y) // 2); y[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2; r = rms(y, .01).max(); return y / max(r, 1e-9)
def cut(job):
    kind, (f, how, o) = job; p = RAW + f + ".wav"; x = read(p); out = []
    if len(x) < 100: return kind, f, []
    if o.get("end"): x = x[:int(o["end"] * SR)]
    y = hp(clean(x) if how != "all" and len(x) > 2 * SR else x, o.get("hp", 60))
    def attack(z): e = rms(z, .004); m = e.max(); return int(np.argmax(e > .35 * m))
    if how == "all": z = y; a = attack(z); s = max(0, a - int(.02 * SR)) if o.get("max") else 0; z = z[s:s + int(o.get("max", 9) * SR)]; e = rms(z, .01); last = np.where(e > e.max() * .012)[0][-1]; z = z[:last + 1]; out.append((shape(z, attack(z)), attack(z)))
    elif how == "seg":
        for s, e in o["s"]: z = y[int(s * SR):int(e * SR)]; out.append((shape(z, attack(z)), attack(z)))
    else:
        O = onsets(y, o.get("gap", .14), o.get("over", 9), 120); T = [q[0] for q in O] + [len(y) / SR]; pick = sorted(range(len(O)), key=lambda i: -O[i][1])
        lv = np.median([q[1] for q in O]) if O else 0; pick = [i for i in pick if abs(O[i][1] - lv) < 12][:o["k"]]
        for i in sorted(pick):
            s = int(max(0, T[i] - .025) * SR); e = int(min(T[i] + o["len"], T[i + 1] - .01) * SR)
            if e - s < .035 * SR: continue
            z = y[s:e]; a = attack(z)
            if kind in ("cloth", "handle", "shoe", "walk", "swish", "coat", "palm", "leather") and runs(voiced(z))[0] >= 5: continue      # a hum, a voice or a squeak hides in it
            out.append((shape(z, a), a))
    return kind, f, out
if __name__ == "__main__":
    jobs = [(k, j) for k, v in KIND.items() for j in v]
    with Pool(8) as p: R = p.map(cut, jobs, chunksize=1)
    B = {}; cnt = {}; src = {}
    for k, f, o in R:
        if not o: print("nothing from", k, f)
        for z, a in o: i = cnt.get(k, 0); cnt[k] = i + 1; B[f"{k}/{i}"] = z.astype("f4"); B[f"at/{k}/{i}"] = np.int32(a); src.setdefault(k, []).append(f)
    B["src"] = np.array([f"{k}:{','.join(v)}" for k, v in src.items()]); np.savez(HOME + "bank.tmp.npz", **B); os.replace(HOME + "bank.tmp.npz", HOME + "bank.npz")
    for k, v in cnt.items(): L = [len(B[f"{k}/{i}"]) / SR for i in range(v)]; print(f"{k:10s} {v:3d}  {min(L):.2f}..{max(L):.2f} s")
    if len(sys.argv) > 1:
        from PIL import Image, ImageDraw
        ks = list(cnt); s = Image.new("RGB", (110 + 12 * 146, len(ks) * 84), (20, 20, 20)); d = ImageDraw.Draw(s)
        for r, k in enumerate(ks):
            d.text((4, r * 84 + 30), f"{k} ({cnt[k]})", fill=(255, 255, 255))
            for c in range(min(12, cnt[k])): i = int(c * cnt[k] / min(12, cnt[k])); z = B[f"{k}/{i}"] * .25; s.paste(Image.fromarray(picture(z, 142, 80)), (110 + c * 146, r * 84 + 2))
        s.save(HOME + "look/bank.jpg", quality=82)
