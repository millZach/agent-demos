"""full-size crops in time: python crop.py <film> <out.jpg> x y w h t1 t2 ... (x..h as parts of the picture)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Film
from PIL import Image
f=Film(sys.argv[1],1440); x,y,w,h=map(float,sys.argv[3:7]); ts=list(map(float,sys.argv[7:]))
c=[Image.fromarray(f.frame(t)).crop((int(x*f.w),int(y*f.h),int((x+w)*f.w),int((y+h)*f.h))) for t in ts]
s=Image.new('RGB',(sum(i.width for i in c[:2]),c[0].height*((len(c)+1)//2)))
for i,q in enumerate(c): s.paste(q,(i%2*q.width,i//2*q.height))
s.save(sys.argv[2],quality=90)
