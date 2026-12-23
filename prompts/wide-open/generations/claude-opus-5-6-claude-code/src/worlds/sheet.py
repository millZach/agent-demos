"""python worlds/sheet.py out.jpg a.jpg b.jpg ... [width]   puts pictures side by side (laptop, PIL)."""
import sys
from PIL import Image
a = sys.argv[2:]; w = int(a.pop()) if a[-1].isdigit() else 960; im = [Image.open(x).convert("RGB") for x in a]; h = round(w * im[0].height / im[0].width); c = 2 if len(im) > 1 else 1
S = Image.new("RGB", (c * w, -(-len(im) // c) * h))
for i, x in enumerate(im):
    S.paste(x.resize((w, h), Image.LANCZOS), ((i % c) * w, i // c * h))
S.save(sys.argv[1], quality=90)
