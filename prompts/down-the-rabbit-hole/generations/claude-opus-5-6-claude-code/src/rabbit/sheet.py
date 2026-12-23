"""sheet.py <out.jpg> <columns> <cell width> <files...>: contact sheet"""
import sys, os
from PIL import Image, ImageDraw
o, n, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fs = sys.argv[4:]; ims = [Image.open(f).convert('RGB') for f in fs]; h = max(round(i.height * w / i.width) for i in ims); S = Image.new('RGB', (n * w, -(-len(ims) // n) * h)); d = ImageDraw.Draw(S)
for k, i in enumerate(ims): i = i.resize((w, round(i.height * w / i.width)), Image.LANCZOS); S.paste(i, (k % n * w, k // n * h)); d.text((k % n * w + 4, k // n * h + 2), os.path.basename(fs[k])[:-4], fill=(255, 220, 90))
S.save(o, quality=90)
