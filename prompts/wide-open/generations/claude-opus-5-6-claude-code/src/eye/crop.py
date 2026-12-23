"""laptop: cuts the parts of the cup picture that matter: python eye/crop.py in.jpg   -> look/eye/_s.jpg (eyes, two thumbs, collar)"""
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB"); k0 = im.width / 1280; s = Image.new("RGB", (1300, 860))
for b, k, at in (((540, 270, 790, 360), 2.6, (0, 0)), ((130, 440, 330, 690), 1.7, (660, 0)), ((500, 470, 800, 580), 2.1, (0, 430)), ((940, 440, 1180, 690), 1.7, (660, 430))):
    c = im.crop([int(v * k0) for v in b]); s.paste(c.resize((int((b[2] - b[0]) * k), int((b[3] - b[1]) * k)), Image.LANCZOS), at)
s.save("look/eye/_s.jpg", quality=92)
