import sys
from PIL import Image,ImageDraw
dest=sys.argv[1];w,h,col=map(int,sys.argv[2:5]);files=sys.argv[5:]
out=Image.new('RGB',(w*col,h*((len(files)+col-1)//col)),(229,227,226))
for k,src in enumerate(files):
 im=Image.open('check/'+src+'.png').convert('RGBA')
 im.thumbnail((w,h), Image.Resampling.LANCZOS)
 x=w*(k%col);y=h*(k//col)
 out.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2),im.getchannel('A'))
 ImageDraw.Draw(out).text((x+8,y+8),src,fill='#3e3427')
out.save('check/'+dest+'.jpg',quality=93)
