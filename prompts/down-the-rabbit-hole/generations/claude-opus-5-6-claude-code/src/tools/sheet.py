"""sheet.py out.jpg cols width file file ...   labelled contact sheet"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fs = sys.argv[4:]
miss = [f for f in fs if not __import__('os').path.exists(f)]; fs = [f for f in fs if f not in miss]
if miss: print('MISSING', *miss)
ims = [Image.open(f).convert('RGB') for f in fs if __import__("os").path.exists(f)]; ims = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) for i in ims]; h = max(i.height for i in ims); rows = -(-len(ims) // cols)
S = Image.new('RGB', (cols * w + (cols - 1) * 6, rows * h + (rows - 1) * 6), (20, 20, 20)); d = ImageDraw.Draw(S)
for k, (i, f) in enumerate(zip(ims, fs)):
    x, y = (k % cols) * (w + 6), (k // cols) * (h + 6); S.paste(i, (x, y)); b = os.path.basename(f).split('.')[0]; t = f'{os.path.basename(os.path.dirname(f))}/{b}' + (f'  {int(b) / 60:.1f}s' if b.isdigit() else ''); d.rectangle((x, y, x + 8 * len(t) - 10, y + 15), fill=(0, 0, 0)); d.text((x + 4, y + 2), t, fill=(255, 255, 255))
S.save(out, quality=88)
