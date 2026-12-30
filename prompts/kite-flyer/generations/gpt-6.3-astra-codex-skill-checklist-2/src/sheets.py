from PIL import Image,ImageDraw
import numpy as np
from pathlib import Path
import os
im=Image.open('reference.png')
os.chdir('check')
def pic(name):return Image.open(name+'.png').convert('RGB')
def tile(label,rows,size=None):
 lines=[]
 for row in rows:
  row=[pic(it) if isinstance(it,str) else it for it in row]
  if size:
   for item in row:item.thumbnail(size,Image.Resampling.LANCZOS)
  lines.append(row)
 w=max(sum(p.width for p in row) for row in lines);h=sum(max(p.height for p in row) for row in lines)
 final=Image.new('RGB',(w,h),'#dcdbdb')
 y=0
 for row in lines:
  x=0
  for p in row:
   final.paste(p,(x,y));x+=p.width
  y+=max(p.height for p in row)
 final.save(label+'.png')
def crop(a,x0,y0,w,h,f):return a.crop((int(x0-w*.5),int(y0-h*.5),int(x0+w*.5),int(y0+h*.5))).resize((int(w*f),int(h*f)),Image.Resampling.LANCZOS)
def pair(label,angle,x0,y0,w,h,scale=1):
 orig=crop(im,x0,y0,w,h,scale)
 got=crop(pic('full'+str(angle)),430,790+(y0-384)*2,w*2,h*2,scale/2)
 return [orig,got]
tile('matched',[pair('F',0,245,384,428,786)+pair('S',90,606,384,206,786)+pair('B',180,999,384,451,786)])
face0=pic('face0')
tile('compareface',[[crop(im,1590,277,532,526,1.25),crop(face0,450,450+(73.7-93)*900/168,633,630,1.04)]])
tile('profile',[[pic('face-90'),pic('face42'),pic('face90')]],(499,499))
tile('angles',[['full-38','full35','full145','game6']],(514,851))
tile("finger",[['hands%d_%d'%(f,a) for f in (0,18,36,54)] for a in (0,75,180)],(345,345))
tile("palms",[['palm%d_%d'%(s,a) for s in (1,-1) for a in (0,180)]],(356,610))
tile("motion",[['walk%d_%d'%(f,a) for f in (0,3,6,9,12,15,18,21)] for a in (0,90)],(231,431))
tile("gear",[['belt%d'%a for a in (0,80)],['belt%d'%a for a in (180,-70)]],(552,552))
tile('shoe',[['shoe0','shoe90','shoe180','shoe-40']],(350,350))
tile('clothes',[['cloth0','cloth180'],['cloth60','cloth-50']],(590,416))
tile('matchdetails',[pair('F',0,245,320,233,144,2)+pair('S',90,606,320,203,144,2),pair('F',0,245,445,230,94,2)+pair('S',90,606,445,180,94,2),pair('F',0,245,685,313,140,2)+pair('S',90,606,685,134,140,2)])
tile('matchpalm',[pair('F',0,245,309,432,178,2),pair('B',180,999,309,450,178,2)])
tile('matchcloth',[pair('F',0,245,193,278,186,1.5)+pair('B',180,999,193,278,186,1.5)])
