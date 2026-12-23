import sys
from PIL import Image
pre, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); I = [Image.open('out/hands/%s_%s.png' % (pre, k)).convert('RGB') for k in sys.argv[4:]]
I = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) for i in I]; h = max(i.height for i in I); S = Image.new('RGB', (w * cols, h * -(-len(I) // cols)))
for i, k in enumerate(I): S.paste(k, (i % cols * w, i // cols * h))
S.save('out/hands/%s_all.png' % pre)
