from PIL import Image
from pathlib import Path
import sys
def img(n,w,h):
    b=Image.new('RGB',(w,h),(215,214,216))
    r=Image.open('work/'+n+'.png').convert('RGBA').resize((w,h),Image.Resampling.LANCZOS)
    b.paste(r,mask=r.getchannel('A'))
    return b
art=Image.open('reference.png')
def compare(views,name):
    target=Image.new('RGB',(sum(s*2 for s,_,_ in views),846),(215,214,216))
    k=0
    for w,center,v in views:
        q=img(v,480,846)
        target.paste(art.crop((center-w//2,0,center+w//2,846)),(k,0))
        target.paste(q.crop((240-w//2,0,240+w//2,846)),(k+w,0))
        k+=w*2
    target.save('work/'+name+'.png')
compare([(458,232,'fa'),(262,565,'fb')],'forward')
compare([(458,910,'fc'),(284,565,'fe')],'reverse')
