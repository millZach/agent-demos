import sys
from PIL import Image, ImageDraw
H = "/root/work/wideopen"; t = sys.argv[1]; P = open(f"{H}/out/face/strip/{t}.txt").read().split(); n = 7; c = 330; S = Image.new("RGB", (n * c, (len(P) + n - 1) // n * c), (20, 20, 20)); d = ImageDraw.Draw(S)
for i, p in enumerate(P):
    q = Image.open(p); k = c / max(q.size); q = q.resize((max(1, int(q.width * k)), max(1, int(q.height * k))), 3); x, y = i % n * c, i // n * c; S.paste(q, (x, y)); d.text((x + 6, y + 6), f"{p.split('_')[-1][:-4]}  {int(p.split('_')[-1][:-4]) / 60:.2f}", fill=(255, 255, 255))
S.save(f"{H}/look/face/strip_{t}.jpg", quality=90)
