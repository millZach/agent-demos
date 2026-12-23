"""mont.py out.jpg cols a.png b.png ...  tile pictures"""
import sys; from PIL import Image
o,c,*f=sys.argv[1:]; c=int(c); D='/root/work/alice/out/joinery/'; I=[Image.open(D+x).convert('RGB') for x in f]; w,h=I[0].size
im=Image.new('RGB',(c*w,(len(I)+c-1)//c*h))
for i,a in enumerate(I): im.paste(a.resize((w,h)),(i%c*w,i//c*h))
im.save(D+o,quality=88)
