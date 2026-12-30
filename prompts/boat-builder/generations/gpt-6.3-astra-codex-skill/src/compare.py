from PIL import Image
import sys
ref=Image.open('reference.png').convert('RGB')
def open0(f):
    fg=Image.open('checks/'+f+'.png').convert('RGBA')
    im=Image.new('RGB',fg.size,(211,210,212));im.paste(fg,(0,0),fg);return im
def join(n,images):
    out=Image.new('RGB',(sum(img.width for img in images),max(img.height for img in images)),(211,210,212))
    x=0
    for img in images:out.paste(img,(x,0));x+=img.width
    out.save('checks/'+n+'.jpg',quality=95)
if __name__=='__main__':
    pairs=[]
    for f,x,w in [('body',254,229),('body_90',604,85),('body_180',940,230)]:
        a=ref.crop((x-w,0,x+w,809));b=open0(f).crop((253-w,0,253+w,809))
        join('cmp_'+f,[a,b]);pairs.extend([a,b])
    join('turn',pairs)
