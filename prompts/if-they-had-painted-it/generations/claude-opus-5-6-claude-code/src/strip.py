"""close look at one stretch: python strip.py <film> <out.jpg> <t0> <t1> <n> [width]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Film
from PIL import Image
f=Film(sys.argv[1], int(sys.argv[6]) if len(sys.argv)>6 else 900); a,b,n=float(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5])
fr=[Image.fromarray(f.frame(a+(b-a)*i/max(n-1,1))) for i in range(n)]
c=2 if fr[0].width>fr[0].height*.9 else 3; import math
s=Image.new('RGB',(c*fr[0].width,math.ceil(n/c)*fr[0].height))
for i,x in enumerate(fr): s.paste(x,(i%c*x.width,i//c*x.height))
s.save(sys.argv[2],quality=88)
