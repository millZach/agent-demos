"""python src/sound_zoom.py a-b a-b ...   big pictures of parts of mix.wav with every cue written in -> look/zoom.jpg"""
import sys, json
from sound_lib import *
from PIL import Image, ImageDraw
m = read(HOME + "mix.wav"); C = json.load(open(HOME + "cues.json")); W_ = [tuple(map(float, a.split("-"))) for a in sys.argv[1:]]; w, h = 1900, 270; im = Image.new("RGB", (w, len(W_) * (h + 74)), (15, 15, 15)); d = ImageDraw.Draw(im); COL = dict(robot_feet=(255, 255, 90), robot_wood_cord=(255, 170, 60), robot_close=(120, 255, 160), fall=(255, 90, 90), friend_feet=(120, 190, 255), friend_cloth_hand=(190, 150, 255), robot_grass=(200, 255, 90))
for r, (a, b) in enumerate(W_):
    y = r * (h + 74); im.paste(Image.fromarray(picture(m[int(a * SR):int(b * SR)] * .9, w, h)), (0, y)); last = [0] * 6
    for c in C:
        t = c["arrives"]
        if not a <= t < b: continue
        x = int((t - a) / (b - a) * w); d.line([(x, y + h), (x, y + h + 5)], fill=COL.get(c["stem"], (255,) * 3)); s = c["cue"][:20]; row = next((i for i in range(6) if last[i] < x), None)
        if row is not None: d.text((x, y + h + 5 + row * 11), s, fill=COL.get(c["stem"], (255,) * 3)); last[row] = x + 6 * len(s) + 4
    for q in np.arange(np.ceil(a * 2) / 2, b, .5): d.text((int((q - a) / (b - a) * w), y + 1), f"{q:g}", fill=(255, 255, 255))
im.save(HOME + "look/zoom.jpg", quality=84)
