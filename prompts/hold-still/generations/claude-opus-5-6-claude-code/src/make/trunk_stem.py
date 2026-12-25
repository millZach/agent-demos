"""laptop: the whole stem beside the photograph from the south-west -> look/trunk/cmpstem.jpg"""
from PIL import Image
D = "D:/agent-demos-private/drafts/hold-still/"
a = Image.open(D + "ref/from-southwest-2013.jpg").convert("RGB"); w, h = a.size; a = a.crop((int(.40 * w), int(.17 * h), int(.60 * w), int(.85 * h)))
L = [a] + [Image.open(D + f"look/trunk/out/{n}.jpg").convert("RGB") for n in ("far", "crown", "mid")]
L = [i.resize((int(i.width * 1300 / i.height), 1300), 3) for i in L]; c = Image.new("RGB", (sum(i.width for i in L), 1300)); x = 0
for i in L: c.paste(i, (x, 0)); x += i.width
c.save(D + "look/trunk/cmpstem.jpg", quality=90); print(c.size)
