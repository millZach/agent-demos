"""Several pictures on one sheet:   python walk/sheet.py out.jpg columns a.jpg b.jpg ..."""
import sys
from PIL import Image, ImageDraw
o, c, f = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; I = [Image.open(q).convert("RGB") for q in f]; w = 1920 // c; h = w * I[0].height // I[0].width; r = -(-len(I) // c); S = Image.new("RGB", (w * c, h * r)); d = ImageDraw.Draw(S)
for k, (im, n) in enumerate(zip(I, f)): S.paste(im.resize((w, h), Image.LANCZOS), (k % c * w, k // c * h)); d.text((k % c * w + 8, k // c * h + 6), n.replace("\\", "/").rsplit("/", 1)[-1][:-4], fill=(255, 220, 120))
S.save(o, quality=88)
