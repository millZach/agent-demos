import sys
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
O='/root/work/alice/tex/PRP_art/'; P='/root/work/alice/out/props/'
def sheet(items,name,h,w):
    S=Image.new('RGB',(w,10000)); x=y=0
    for n,box in items:
        im=Image.open(O+n+'.png').convert('RGB')
        if box: im=im.crop(box)
        im=im.resize((int(im.width*h/im.height),h),Image.LANCZOS)
        if x+im.width>w and x: x=0;y+=h+4
        S.paste(im,(x,y)); x+=im.width+4
    S.crop((0,0,w,y+h)).save(P+name,quality=88)
sheet([('marm_col',(1300,300,2800,1900)),('marm_col',None),('marm_nrm',(1300,300,2800,1900)),('glaze',None)],'proof1.jpg',760,1530)

