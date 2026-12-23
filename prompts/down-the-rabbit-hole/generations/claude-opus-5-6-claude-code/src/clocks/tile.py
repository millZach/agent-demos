import sys,glob
from PIL import Image
fs=sorted(glob.glob(sys.argv[1]+'[0-9][0-9].jpg'));c=int(sys.argv[2])
im=[Image.open(f) for f in fs];w,h=im[0].size;s=Image.new('RGB',(c*w,-(-len(im)//c)*h))
for i,m in enumerate(im): s.paste(m,(i%c*w,i//c*h))
s.save(sys.argv[1]+'tile.jpg',quality=90)
