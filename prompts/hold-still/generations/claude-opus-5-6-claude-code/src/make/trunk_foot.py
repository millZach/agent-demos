"""laptop: the foot of the tree beside the photograph of 2009 -> look/trunk/cmpfoot.jpg"""
from PIL import Image
D = "D:/agent-demos-private/drafts/hold-still/"
a = Image.open(D + "ref/base1.jpg").convert("RGB"); b = Image.open(D + "look/trunk/out/foot.jpg").convert("RGB"); h = 900
a = a.resize((int(a.width * h / a.height), h), 3); b = b.resize((int(b.width * h / b.height), h), 3); c = Image.new("RGB", (a.width + b.width, h)); c.paste(a, (0, 0)); c.paste(b, (a.width, 0)); c.save(D + "look/trunk/cmpfoot.jpg", quality=92); print(c.size)
