"""original and repaint side by side with the same grid: python pair.py <film> <i> <out.jpg>"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from films import FILMS
from engine import load_look, HERE
from PIL import Image, ImageDraw
n,i=sys.argv[1],int(sys.argv[2]); L=FILMS[n]['looks']; a=Image.open(f'{HERE}/looks/{L[0]["file"]}').convert('RGB'); asp=a.height/a.width
b=load_look(f'{HERE}/looks/{L[i]["file"]}',asp); raw=Image.open(f'{HERE}/looks/{L[i]["file"]}'); print(n,i,raw.size,round(raw.height/raw.width/asp,4))
w=900 if asp<1 else 720; h=round(w*asp); s=Image.new('RGB',(2*w,h))
for k,q in enumerate((a,b)):
    q=q.resize((w,h),Image.LANCZOS); d=ImageDraw.Draw(q)
    for j in range(1,10): d.line([(j*w/10,0),(j*w/10,h)],fill=(255,60,60) if j==5 else (255,255,255),width=1); d.line([(0,j*h/10),(w,j*h/10)],fill=(255,60,60) if j==5 else (255,255,255),width=1)
    s.paste(q,(k*w,0))
s.save(sys.argv[3],quality=90)
