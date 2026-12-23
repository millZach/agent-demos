"""python worlds/strip.py out folder first last step [columns width]   all frames of a stretch on one sheet or more, with their numbers (laptop)."""
import os, sys
from PIL import Image, ImageDraw
o, d, a, b, s = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); c = int(sys.argv[6]) if len(sys.argv) > 6 else 4; w = int(sys.argv[7]) if len(sys.argv) > 7 else 480; h = w * 9 // 16; P = [f for f in range(a, b + 1, s) if os.path.exists(f"{d}/{f}.jpg")]; n = c * 5
for k in range(0, len(P), n):
    q = P[k:k + n]; S = Image.new("RGB", (c * w, -(-len(q) // c) * h)); D = ImageDraw.Draw(S)
    for i, f in enumerate(q):
        S.paste(Image.open(f"{d}/{f}.jpg").convert("RGB").resize((w, h), 1), (i % c * w, i // c * h)); D.text((i % c * w + 6, i // c * h + 4), str(f), fill=(255, 255, 0))
    S.save(f"{o}{k // n}.jpg", quality=90); print(f"{o}{k // n}.jpg", q[0], q[-1])
