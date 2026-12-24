"""What the film shows of the storm while the close-ups fade into the globe (16.4 to 18.6 s): the finished pictures, mixed by the size of the pixel exactly as skin/near.py does it, up = north, plain colours without light.   py/bin/python giant/fade.py [out/giant/try]      no card, 25 s -> look/giant/fade.jpg
The folder: close-ups that are not in place yet; the globe always comes from out/giant."""
import os, re, sys, cv2, numpy as np
ROOT = os.environ.get("PLANCK", "."); O = f"{ROOT}/out/giant"; exec(re.search(r"```python\n(.*?)```", open(f"{ROOT}/giant/FROM_SKIN.md", encoding="utf-8").read(), re.S)[1]); cv2.setNumThreads(6)
N_ = f"{ROOT}/{sys.argv[1]}" if len(sys.argv) > 1 else O; NEAR = [(k, w) for k, w in (("w0", 2.), ("w1", 1.), ("w2", .24)) if os.path.exists(f"{N_}/{k}.png")]; P = {k: cv2.imread(f"{O if k == 'all' else N_}/{k}.png").astype(np.float32) / 255 for k in ["all"] + [k for k, _ in NEAR]}; S = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1)); ALL = 2 * np.pi / 16384
def big(a, u, v): return cv2.remap(a, (u * a.shape[1] - .5).astype(np.float32), ((1 - v) * a.shape[0] - .5).astype(np.float32), cv2.INTER_AREA if False else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def soft(a, k): return a if k < 1.2 else cv2.GaussianBlur(a, (0, 0), .42 * k)          # one pixel of the screen covers k pixels of the picture
rows = []; rad = {16.4: 11660, 16.8: 6420, 17.0: 5340, 17.2: 4700, 17.4: 4150, 17.6: 3600, 17.8: 3150, 18.0: 2760, 18.3: 2150, 18.6: 1580}; rad.pop(17.2); rad.pop(17.6)
for t, r in rad.items():
    foot = 1 / r; W, H = 640, 400; a, b = np.meshgrid((np.arange(W) + .5 - W / 2) * foot * 1.0, -(np.arange(H) + .5 - H / 2) * foot * 1.0); L, B = pixel_to_globe(a + .5, b + .5, 1.); c = big(P["all"], L / (2 * np.pi) + .5, B / np.pi + .5); last = ALL; note = ""
    for k, wide in NEAR:
        px = wide / 8192; on = float(S(np.log10(foot), np.log10(last * 1.25), np.log10(max(px * 1.25, last * 1.25 / 3.2)))); m = np.maximum(abs(a), abs(b)); w = (on * S(m, .48 * wide, .40 * wide))[..., None]; c = c * (1 - w) + big(soft(P[k], foot / px) if on > 0 else P[k], a / wide + .5, b / wide + .5) * w; last = px
        note += f"  {k} {on:.2f}"
    c = (c * 255).clip(0, 255).astype(np.uint8); cv2.putText(c, f"{t} s {note}", (10, 24), 0, .7, (0, 0, 200), 2); rows.append(c)
cv2.imwrite(f"{ROOT}/look/giant/fade.jpg", np.concatenate([np.concatenate(rows[i:i + 4], 1) for i in (0, 4)]), [cv2.IMWRITE_JPEG_QUALITY, 93])
# along the rim of the widest close-up: is it as bright and of the same colour as the globe
k, wide = NEAR[0]; g = np.linspace(-.5, .5, 1601); a, b = np.meshgrid(g, g); L, B = pixel_to_globe(a + .5, b + .5, wide); x = big(P["all"], L / (2 * np.pi) + .5, B / np.pi + .5) - big(soft(P[k], 5), a + .5, b + .5); m = np.maximum(abs(a), abs(b)); m = (m > .40) & (m < .47); print(f"rim of {k} against the globe, of 255: mean difference blue green red", (255 * x[m].mean(0)).round(2), " typical", (255 * np.abs(x[m]).mean()).round(2))
for n, s in (("left", a < -.4), ("right", a > .4), ("top", b > .4), ("bottom", b < -.4)): print("  ", n, (255 * x[m & s].mean(0)).round(2))
