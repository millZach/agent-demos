import sys
from PIL import Image
def get(tag):
 a=Image.open('work/'+tag+'.png')
 b=Image.new('RGB',a.size,(229,228,228))
 b.paste(a,(0,0),a.getchannel('A'));return b
def combine(out,imgs,rows):
 x=0;y=0;w=sum(im.width for im in imgs)//rows;h=max(im.height for im in imgs)
 spread=Image.new('RGB',(w,h*rows),(229,228,228))
 for im in imgs:
  if x+im.width>w:x=0;y+=h
  spread.paste(im,(x,y));x+=im.width
 spread.save('work/'+out+'.png')
if __name__=='__main__':
 for arg in sys.argv[1:]:
  if arg=='sheet':
   combine('line',[get('render'+str(i)) for i in (0,1,2)],1)
   combine('angles',[get('render'+str(i)) for i in (3,4,5)],1)
  if arg=='face':combine('faces',[get('head0'),get('head1')],1)
  if arg=='steps':combine('steps',[get('pose'+str(i)) for i in range(1,33,4)],2)
  if arg=='check':combine('check',[get('gait'+str(i)) for i in range(1,33,8)],1)
  if arg=='hero':combine('cover',[get('hero')],1)
