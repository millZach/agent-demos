"""Room frames without their black bars, two in a row, for looking. No Blender.   python river/rows.py look/river/_c5.jpg look/river/c5 1290,1440,1674
Stops with an error if a frame is missing, so an empty sheet is never mistaken for a picture."""
import os, sys
from PIL import Image
out, d, fr = sys.argv[1], sys.argv[2], sys.argv[3].split(","); P = [f"{d}/{int(f):04d}.jpg" for f in fr]; gone = [p for p in P if not os.path.exists(p)]
if gone:
    sys.exit(f"missing: {gone}")
o = Image.new("RGB", (1920, (len(P) + 1) // 2 * 416))
for i, p in enumerate(P):
    im = Image.open(p).convert("RGB"); im = im.resize((960, 540), Image.LANCZOS) if im.width != 960 else im; o.paste(im.crop((0, 62, 960, 478)), (i % 2 * 960, i // 2 * 416))
o.save(out, quality=92); print(out, len(P), "frames")
