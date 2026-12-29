from PIL import Image
from pathlib import Path
import numpy as np
ref=Image.open('reference.png').convert('RGB')
def get(tag):return Image.open('checks/glb'+tag+'.png').convert('RGB')
def stack(name,ims,rows=1):
 n=len(ims)//rows
 width=max(sum(a.width for a in ims[j:j+n]) for j in range(0,len(ims),n))
 height=sum(max(a.height for a in ims[j:j+n]) for j in range(0,len(ims),n))
 sheet=Image.new('RGB',(width,height),(215,215,217))
 y=0
 for j in range(0,len(ims),n):
  x=0
  for a in ims[j:j+n]:sheet.paste(a,(x,y));x+=a.width
  y+=max(a.height for a in ims[j:j+n])
 sheet.save('checks/'+name+'.png')
def r(box,scale):
 out=ref.crop(box);return out.resize((int(out.width*scale),int(out.height*scale)),Image.Resampling.LANCZOS)
stack('match',[ref.crop((0,0,462,846)),get('0'),ref.crop((452,0,705,846)),get('90').crop((110,0,363,846))])
stack('backmatch',[ref.crop((677,0,1139,846)),get('180'),get('-90').crop((90,0,354,846))])
stack('facepair',[ref.crop((1194,0,1778,720)),get('Face')])
stack('profilepair',[r((495,12,629,124),5.82),get('Profile')])
stack('gearset',[r((111,165,343,454),2.5),get('Gear')])
stack('fingers',[r((0,311,119,451),3.76),get('Hand-1.0'),get('Hand1.0'),r((676,311,795,451),3.76),get('Hand1.180'),get('Hand-1.180')],2)
stack('stitch',[r((480,606,658,834),2.42),get('Boot'),get('Hem')])
stack('collar',[r((98,92,365,304),2.63),get('Sleeve')])

def seq(key,idx):return [Image.open('checks/'+key+str(i)+'.png') for i in idx]
stack('gears',seq('testgear',[1,7,13,16,21,25]),2)
stack('vents',seq('testvent',[1,7,13,16,21,25]),2)
stack('strides',[Image.open("checks/strideCheck_%d_%d.png"%(f,a)) for a in [10,90,168] for f in [0,4,7,11,14,18,21,25]],3)
stack('shapeControls',seq('shape',[0,1]))
