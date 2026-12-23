"""people/sheet.py out.jpg columns width frame frame ...   contact sheet of rendered frames (out/rough1/room, or ROOM=folder); frames that are not there are left out"""
import os, sys
from PIL import Image
out, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); d = os.environ.get("ROOM", "out/rough1/room")
P = [p for p in (f"{d}/{int(f):04d}.jpg" for f in sys.argv[4:]) if os.path.exists(p)]
I = [Image.open(p).convert("RGB") for p in P]; h = int(w * I[0].height / I[0].width)
S = Image.new("RGB", (c * w, -(-len(I) // c) * h))
for i, m in enumerate(I): S.paste(m.resize((w, h), Image.LANCZOS), (i % c * w, i // c * h))
S.save(out, quality=90); print([os.path.basename(p)[:4] for p in P])
