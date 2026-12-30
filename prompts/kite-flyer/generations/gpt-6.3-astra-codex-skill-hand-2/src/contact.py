from PIL import Image
import os
os.chdir('/path/to/kite/check')
def compose(name,images,n,dim=None):
 ims=[Image.open(f+'.png').convert('RGB') for f in images]
 w,h=ims[0].size if dim is None else dim
 result=Image.new('RGB',(n*w,h*((len(ims)+n-1)//n)),(222,220,220))
 for i,im in enumerate(ims):
  im.thumbnail((w,h),Image.Resampling.LANCZOS);result.paste(im,((i%n)*w+int((w-im.width)/2),(i//n)*h+int((h-im.height)/2)))
 result.save(name+'.png')
if __name__=='__main__':
 for n in ['side','front']:compose('steps'+n,[n+'%02d'%i for i in range(1,25,3)],4)
 compose('gestures',['fingers%d_1_%d'%(i,j) for i in [1,19,37,55] for j in [0,180,60,-75]],4)
 compose('opposite',['fingers%d_-1_%d'%(i,j) for i in [1,19,37,55] for j in [0,180]],4)
 compose('study',['stress%d_%d'%(i,j) for j in [0,60] for i in range(6)],6,(238,380))
 compose('turn',['pose%d'%a for a in [0,90,180,-90,38]],5,(350,577))
 compose('closeups',['hip0','hip-132','front','back','foot45','foot135'],2,(540,368))
