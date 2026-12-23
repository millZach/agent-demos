"""Puts pictures side by side for a quick look.  python river/sheet.py out.jpg cols width a.jpg b.jpg ..."""
import sys
from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); im = [Image.open(f).convert("RGB") for f in sys.argv[4:]]; h = [round(i.height * w / i.width) for i in im]; H = max(h); rows = -(-len(im) // cols)
s = Image.new("RGB", (cols * w, rows * H))
for k, i in enumerate(im):
    s.paste(i.resize((w, h[k]), Image.LANCZOS), (k % cols * w, k // cols * H))
s.save(out, quality=92)
