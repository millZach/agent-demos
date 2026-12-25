"""contact sheet: python sheet.py <folder> <out.jpg> <columns> <width of one> [first last step]"""
import sys, glob, os; from PIL import Image, ImageDraw
d, o, c, w = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); f = sorted(x for x in glob.glob(d + '/*.png') if 'part' not in x)
if len(sys.argv) > 5: a, b, s = map(int, sys.argv[5:8]); f = [x for x in f if a <= int(os.path.basename(x)[:-4]) <= b and (int(os.path.basename(x)[:-4]) - a) % s == 0]
h = w * 9 // 16; S = Image.new('RGB', (c * w, (len(f) + c - 1) // c * h))
for i, x in enumerate(f): im = Image.open(x).convert('RGB').resize((w, h), Image.LANCZOS); ImageDraw.Draw(im).text((6, 4), '%s  %.2f s' % (os.path.basename(x)[:-4], int(os.path.basename(x)[:-4]) / 24), fill=(255, 255, 255)); S.paste(im, (i % c * w, i // c * h))
S.save(o, quality=88); print(len(f), S.size)
