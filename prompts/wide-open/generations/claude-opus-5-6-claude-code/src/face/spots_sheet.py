import sys
from PIL import Image, ImageDraw
H = "/root/work/wideopen"; t = sys.argv[1]; P = open(f"{H}/out/face/strip/{t}.txt").read().split(); I = [Image.open(p).convert("RGB") for p in P]; c = 620; S = Image.new("RGB", (min(3, len(I)) * c, (len(I) + 2) // 3 * c), (20, 20, 20)); d = ImageDraw.Draw(S)
for i, (p, q) in enumerate(zip(P, I)):
    k = c / max(q.size); x, y = i % 3 * c, i // 3 * c; S.paste(q.resize((int(q.width * k), int(q.height * k)), 3), (x, y)); d.text((x + 6, y + 6), f"{p.split('_')[-1][:-4]}  as filmed {q.size}", fill=(255, 255, 255))
S.save(f"{H}/look/face/spots_{t}.jpg", quality=92)
