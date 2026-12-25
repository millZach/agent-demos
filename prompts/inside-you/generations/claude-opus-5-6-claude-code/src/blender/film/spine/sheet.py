"""sheet.py <out.jpg> <columns> <width of one> <pictures...>: contact sheet"""
import sys; from PIL import Image, ImageDraw
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); L = sys.argv[4:]; A = [Image.open(f).convert('RGB') for f in L]; h = int(A[0].height * w / A[0].width); S = Image.new('RGB', (c * w, -(-len(A) // c) * h))
for i, (f, a) in enumerate(zip(L, A)): a = a.resize((w, h), 3); ImageDraw.Draw(a).text((4, 2), f.split('/')[-1][:5].lstrip('0') + f" {int(f.split('/')[-1][:5]) / 24:.2f}s", fill=(255, 255, 255)); S.paste(a, (i % c * w, i // c * h))
S.save(o, quality=88)
