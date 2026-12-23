"""Checks mix.wav against the movement. python src/sound_check.py [folder]  -> look/mix.jpg (pictures) and numbers"""
import sys, json, glob
from sound_lib import *
from PIL import Image, ImageDraw
D = sys.argv[1] if len(sys.argv) > 1 else HOME; EV = json.load(open(CACHE + "events.json")); CU = json.load(open(D + "cues.json"))
ORD = ["wind", "grass_wind", "place", "robot_feet", "robot_grass", "robot_wood_cord", "fall", "robot_close", "friend_feet", "friend_cloth_hand"]
mix = read(D + "mix.wav", False); ST = {k: read(D + f"stems/{k}.wav", False) for k in ORD}; m = mix.mean(1); mono = {k: v.mean(1) for k, v in ST.items()}
print("length", len(mix) / SR, "stems add up to the mix within", round(float(db(np.abs(sum(ST.values()) - mix).max())), 1), "dB"); r = subprocess.run(["ffmpeg", "-nostats", "-i", D + "mix.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; print("ffmpeg meter:", re.findall(r"I:\s+(-?[\d.]+ LUFS)", r)[-1], "range", re.findall(r"LRA:\s+([\d.]+ LU)", r)[-1], "true peak", re.findall(r"Peak:\s+(-?[\d.]+ dBFS)", r)[-1])
mo = [float(x) for x in re.findall(r"\bS:\s*(-?[\d.]+)", r)]; print("short-term LUFS every 2 s:", [mo[min(i * 20 + 9, len(mo) - 1)] for i in range(0, 24)])
side = mix[:, 0] - mix[:, 1]; print("side against middle", round(float(db(np.sqrt((side ** 2).mean()) / np.sqrt(((mix.sum(1)) ** 2).mean()))), 1), "dB;  last 50 ms", round(float(db(np.sqrt((m[-2400:] ** 2).mean()))), 1), "dB;  first 50 ms", round(float(db(np.sqrt((m[:2400] ** 2).mean()))), 1))
# timing and audibility, in the band that matters (180-6000 Hz)
b = lambda x: rms(bp(x, 180, 6000), .008); mb = b(m)
def test(stem, cues, name):
    y = b(mono[stem]); er, sn = [], []
    for c in cues:
        t = c["arrives"]; a = int(t * SR); w = y[max(0, a - int(.06 * SR)):a + int(.09 * SR)]
        if len(w) < 4000: continue
        k = int(np.argmax(w > .5 * w.max())); er.append((k - min(a, int(.06 * SR))) / SR * 1000); rest = np.sqrt(np.maximum(mb[a:a + int(.08 * SR)].max() ** 2 - y[a:a + int(.08 * SR)].max() ** 2, 1e-12)); sn.append(db(y[a:a + int(.08 * SR)].max() / rest))
    er, sn = np.array(er), np.array(sn); print(f"{name:28s} n {len(er):3d}  late by {np.median(er):5.1f} ms (worst {er[np.abs(er).argmax()]:5.1f})  over the rest {np.median(sn):5.1f} dB (lowest {sn.min():5.1f} at {cues[int(sn.argmin())]['t']})"); return sn
A = lambda s, k, lo=0, hi=99: [c for c in CU if c["stem"] == s and k in c["cue"] and lo <= c["t"] < hi]
ff = [e for e in EV if e["kind"] == "footfall"]; got = A("robot_feet", "footfall"); print("footfalls in the movement", len(ff), "in the mix", len(got), "largest time difference", max(abs(a["t"] - b_["t"]) for a, b_ in zip(ff, got)))
for a, z in ((4, 9), (9, 14), (14, 19.1), (40, 43), (43, 48)): test("robot_feet", A("robot_feet", "footfall", a, z), f"robot's steps {a}-{z} s")
test("robot_wood_cord", A("robot_wood_cord", "takes", 4, 9), "wood under the step 4-9"); test("robot_wood_cord", A("robot_wood_cord", "rings", 9, 19.1), "cords 9-19 s"); test("fall", A("fall", "hit"), "hits of the fall"); test("friend_feet", A("friend_feet", "step", 9, 19), "friend's steps 9-19"); test("friend_feet", A("friend_feet", "step", 21, 31), "friend's steps 21-31"); test("friend_feet", A("friend_feet", "shifts"), "friend shifts a foot"); test("robot_close", A("robot_close", "ear", 0, 4.2), "ears 0-4 s"); test("robot_close", A("robot_close", "ear", 23, 38), "ears 23-38 s"); test("robot_close", A("robot_close", "touches"), "finger touches knee"); test("robot_close", A("robot_close", "stain"), "rubbing the stain"); test("robot_close", A("robot_close", "two fingers"), "rubbing fingers"); test("robot_close", A("robot_close", "blade", 30), "aperture ticks"); test("robot_close", A("robot_close", "spring"), "ears spring up"); test("robot_close", A("robot_close", "load", 38, 41), "cords take the load"); test("robot_close", A("robot_close", "brushes the phone"), "coat on the phone")
hit = A("fall", "hit"); lo = rms(bp(mono["fall"], 60, 500), .008); late = []
for c_ in hit:
    a = int(c_["arrives"] * SR); w = lo[a - 1440:a + 2880]; late.append((np.argmax(w > .5 * w.max()) - 1440) / 48)
print("body thumps in the fall, ms after the contact:", [round(x) for x in late])
WN = [(0, 2), (2.4, 4), (4.5, 8.8), (9, 14), (14, 19), (19, 21.6), (22.8, 26.5), (26.5, 31), (31, 36), (36, 38.9), (38.9, 40), (40, 43), (43, 46), (46, 48)]; print("level above 180 Hz, dB " + " " * 6 + " ".join(f"{a:>4g}-{z:<4g}" for a, z in WN))
for k in ["mix"] + ORD: y = hp(m if k == "mix" else mono[k], 180); print(f"{k:22s}" + " ".join(f"{db(np.sqrt((y[int(a*SR):int(z*SR)]**2).mean())):9.1f}".replace("-180.0", "     .") for a, z in WN))
# pictures: 24 s per row
def pic(x, w, h): return picture(x * .7, w, h)
PX = 78; W_ = 24 * PX; H = 210 + 11 * 24 + 26; im = Image.new("RGB", (W_ + 120, 2 * H), (18, 18, 18)); d = ImageDraw.Draw(im); cut = SR // PX; lev = {k: db(np.sqrt((hp(v, 120)[:len(v) // cut * cut].reshape(-1, cut) ** 2).mean(1))) for k, v in list(mono.items()) + [("mix", m)]}
import timeline
for row in range(2):
    y0 = row * H; s = m[row * 24 * SR:(row + 1) * 24 * SR]; im.paste(Image.fromarray(pic(s, W_, 208)), (120, y0))
    for j, k in enumerate(["mix"] + ORD):
        L = lev[k][row * 24 * PX:(row + 1) * 24 * PX]; y = y0 + 212 + j * 24; d.text((4, y + 6), k, fill=(255, 255, 255))
        for x in range(len(L)): v = np.clip((L[x] + 72) / 60, 0, 1); d.line([(120 + x, y + 22), (120 + x, y + 22 - int(21 * v))], fill=(255, int(210 * v + 40), 60) if k == "mix" else (90, int(140 + 100 * v), 230))
    for q in range(24): d.line([(120 + q * PX, y0), (120 + q * PX, y0 + H - 14)], fill=(70, 70, 70)); d.text((122 + q * PX, y0 + H - 22), str(q + row * 24), fill=(200, 200, 200))
    for n, t in timeline.T.items():
        if row * 24 <= t < (row + 1) * 24: x = 120 + int((t - row * 24) * PX); d.line([(x, y0), (x, y0 + 12)], fill=(255, 80, 80), width=2); d.text((x + 3, y0), n, fill=(255, 160, 160))
im.save(D + "look/mix.jpg", quality=84)
