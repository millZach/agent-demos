"""sheet.py out.jpg columns width picture ...: several pictures on one sheet"""
import sys; from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); f = [Image.open(x).convert('RGB') for x in sys.argv[4:]]; h = round(w * f[0].height / f[0].width)
s = Image.new('RGB', (cols * w, -(-len(f) // cols) * h))
for i, x in enumerate(f): s.paste(x.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
s.save(out, quality=86)
