"""python time/sheet.py out.jpg cols width a.jpg b.jpg ...   puts pictures on one sheet (laptop)."""
import sys, glob
from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fs = [f for a in sys.argv[4:] for f in sorted(glob.glob(a))]
im = [Image.open(f).convert("RGB") for f in fs]; h = round(w * im[0].height / im[0].width); rows = -(-len(im) // cols); s = Image.new("RGB", (cols * w, rows * h))
for i, m in enumerate(im): s.paste(m.resize((w, h), Image.LANCZOS), (i % cols * w, i // cols * h))
s.save(out, quality=90)
