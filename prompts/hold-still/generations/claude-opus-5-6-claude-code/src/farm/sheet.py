import sys
from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); P = sys.argv[4:]
I = [Image.open(p).convert('RGB') for p in P]; h = round(w * I[0].height / I[0].width); r = -(-len(I) // cols); S = Image.new('RGB', (cols * w + (cols - 1) * 4, r * h + (r - 1) * 4))
for k, i in enumerate(I): S.paste(i.resize((w, h), Image.LANCZOS), ((k % cols) * (w + 4), (k // cols) * (h + 4)))
S.save(out, quality=88)
