import sys
from PIL import Image, ImageDraw
# _eyecrop.py out file x,y,w ...
o = sys.argv[1]; R = []
for a in sys.argv[2:]:
    f, r = a.split("@"); x, y, w = [int(v) for v in r.split(",")]; im = Image.open(f).convert("RGB"); k = im.width / 1280; q = im.crop([int(v * k) for v in (x, y, x + w, y + w * .38)]).resize((1100, 418), 3); ImageDraw.Draw(q).text((6, 6), f.split("/")[-1], fill=(255, 255, 255)); R.append(q)
S = Image.new("RGB", (1100 * min(2, len(R)), 418 * ((len(R) + 1) // 2))); [S.paste(q, (i % 2 * 1100, i // 2 * 418)) for i, q in enumerate(R)]; S.save(o, quality=93)
